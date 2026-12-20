import copy
import json
import threading
import time
from collections import defaultdict, deque

import requests

from config import (
    AI_CACHE_TTL_QUIZ,
    AI_CACHE_TTL_WORD,
    AI_RATE_LIMIT,
    AI_RATE_WINDOW,
    BOT_IDS,
    COZE_BASE_URL,
    COZE_PAT,
)


NO_PROXY = {"http": None, "https": None}


CONNECT_TIMEOUT = 5
READ_TIMEOUT = 30


class RateLimitError(Exception):
    """AI 调用过于频繁时抛出，由接口层转成友好提示"""


class CozeService:
    def __init__(self):
        self.headers = {
            "Authorization": f"Bearer {COZE_PAT.strip()}",
            "Content-Type": "application/json"
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        # 内存缓存与限流状态（进程内共享，多 worker 部署时各自独立）
        self._lock = threading.Lock()
        self._cache = {}
        self._call_history = defaultdict(deque)
        self.cache_ttl = {"word": AI_CACHE_TTL_WORD, "quiz": AI_CACHE_TTL_QUIZ}

    # ---------- 缓存 / 限流 ----------
    def clear_cache(self):
        with self._lock:
            self._cache.clear()

    def reset_rate_limit(self):
        with self._lock:
            self._call_history.clear()

    def _cache_get(self, key):
        now = time.time()
        with self._lock:
            item = self._cache.get(key)
            if not item:
                return None
            expire_at, value = item
            if expire_at < now:
                self._cache.pop(key, None)
                return None
            return copy.deepcopy(value)

    def _cache_set(self, key, value, ttl):
        if not ttl or value is None:
            return
        with self._lock:
            self._cache[key] = (time.time() + ttl, copy.deepcopy(value))

    def _check_rate_limit(self, user_id):
        """滑动窗口限流：同一用户在 AI_RATE_WINDOW 秒内最多 AI_RATE_LIMIT 次"""
        now = time.time()
        with self._lock:
            history = self._call_history[user_id]
            while history and now - history[0] > AI_RATE_WINDOW:
                history.popleft()
            if len(history) >= AI_RATE_LIMIT:
                raise RateLimitError("AI 调用过于频繁，请稍后再试")
            history.append(now)

    def _create_chat(self, bot_id, user_input, user_id="cet_user"):
        url = f"{COZE_BASE_URL}/chat"
        payload = {
            "bot_id": bot_id,
            "user_id": user_id,
            "stream": False,
            "auto_save_history": True,
            "additional_messages": [
                {"role": "user", "content_type": "text", "content": user_input}
            ]
        }
        resp = self.session.post(
            url, json=payload, proxies=NO_PROXY,
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT)
        )
        res = resp.json()
        if res.get("code") != 0:
            raise Exception(f"智能体调用失败: {res.get('msg')}")
        return res["data"]["id"], res["data"]["conversation_id"]

    def _wait_complete(self, chat_id, conversation_id, max_wait=200):
        url = f"{COZE_BASE_URL}/chat/retrieve"
        params = {"chat_id": chat_id, "conversation_id": conversation_id}
        for _ in range(max_wait):
            resp = self.session.get(
                url, params=params, proxies=NO_PROXY,
                timeout=(CONNECT_TIMEOUT, READ_TIMEOUT)
            )
            res = resp.json()
            status = res["data"]["status"]
            if status == "completed":
                return
            if status == "failed":
                raise Exception(f"智能体处理失败: {res['data']['last_error']}")

            time.sleep(0.3)
        raise TimeoutError("智能体处理超时")

    def _get_reply(self, chat_id, conversation_id):
        url = f"{COZE_BASE_URL}/chat/message/list"
        params = {"chat_id": chat_id, "conversation_id": conversation_id}
        resp = self.session.get(
            url, params=params, proxies=NO_PROXY,
            timeout=(CONNECT_TIMEOUT, READ_TIMEOUT)
        )
        res = resp.json()
        messages = res.get("data", [])
        for msg in messages:
            if msg["role"] == "assistant" and msg["content_type"] == "text":
                try:
                    return json.loads(msg["content"])
                except:
                    return msg["content"]
        return None

    def call_bot(self, bot_key: str, user_input: str, user_id: str = "cet_user"):
        """
        对外统一调用入口
        bot_key 可选值: word / essay / analysis / plan / quiz
        规则：
        - 可缓存的智能体（word / quiz）相同输入在 TTL 内直接返回缓存，不再消耗调用次数；
        - 其余调用按用户维度做滑动窗口限流。
        """
        bot_id = BOT_IDS.get(bot_key)
        if not bot_id:
            raise Exception(f"未知的智能体标识: {bot_key}")

        ttl = self.cache_ttl.get(bot_key, 0)
        cache_key = f"{bot_key}:{user_input}" if ttl else None
        if cache_key:
            cached = self._cache_get(cache_key)
            if cached is not None:
                return cached

        self._check_rate_limit(user_id)

        chat_id, conv_id = self._create_chat(bot_id, user_input, user_id)
        self._wait_complete(chat_id, conv_id)
        result = self._get_reply(chat_id, conv_id)

        if cache_key and result is not None:
            self._cache_set(cache_key, result, ttl)
        return result


coze_service = CozeService()
import requests
import json
import time
from config import COZE_PAT, COZE_BASE_URL, BOT_IDS


NO_PROXY = {"http": None, "https": None}


CONNECT_TIMEOUT = 5
READ_TIMEOUT = 30


class CozeService:
    def __init__(self):
        self.headers = {
            "Authorization": f"Bearer {COZE_PAT.strip()}",
            "Content-Type": "application/json"
        }
       
        self.session = requests.Session()
        self.session.headers.update(self.headers)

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

    def _wait_complete(self, chat_id, conversation_id, max_wait=100):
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
        bot_key 可选值: word / essay / analysis / plan
        """
        bot_id = BOT_IDS.get(bot_key)
        if not bot_id:
            raise Exception(f"未知的智能体标识: {bot_key}")
        chat_id, conv_id = self._create_chat(bot_id, user_input, user_id)
        self._wait_complete(chat_id, conv_id)
        return self._get_reply(chat_id, conv_id)


coze_service = CozeService()

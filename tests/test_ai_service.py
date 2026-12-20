"""CozeService 缓存与限流测试（完全隔离网络）"""
import pytest

import services.coze_service as svc_mod
from services.coze_service import CozeService, RateLimitError


def _make_service(monkeypatch, reply=None):
    """构造一个不发网络请求的 CozeService，并返回调用计数"""
    svc = CozeService()
    counters = {"create": 0, "reply": 0}

    def fake_create(bot_id, user_input, user_id="cet_user"):
        counters["create"] += 1
        return ("chat-1", "conv-1")

    def fake_reply(chat_id, conv_id):
        counters["reply"] += 1
        if callable(reply):
            return reply(counters)
        return reply if reply is not None else {"ok": True}

    monkeypatch.setattr(svc, "_create_chat", fake_create)
    monkeypatch.setattr(svc, "_wait_complete", lambda *a, **k: None)
    monkeypatch.setattr(svc, "_get_reply", fake_reply)
    return svc, counters


def test_word_call_is_cached(monkeypatch):
    svc, counters = _make_service(monkeypatch, {"word": "abandon"})
    first = svc.call_bot("word", "单词：abandon\n等级：CET4", user_id="u1")
    second = svc.call_bot("word", "单词：abandon\n等级：CET4", user_id="u2")  # 不同用户命中同一缓存
    assert first == second == {"word": "abandon"}
    assert counters["create"] == 1

    # 不同输入不会命中缓存
    svc.call_bot("word", "单词：ability\n等级：CET4", user_id="u1")
    assert counters["create"] == 2


def test_non_cacheable_bot_always_calls(monkeypatch):
    svc, counters = _make_service(monkeypatch, {"score": 10})
    svc.call_bot("essay", "同一篇作文", user_id="u1")
    svc.call_bot("essay", "同一篇作文", user_id="u1")
    assert counters["create"] == 2


def test_rate_limit_per_user(monkeypatch):
    svc, counters = _make_service(monkeypatch)
    monkeypatch.setattr(svc_mod, "AI_RATE_LIMIT", 2)
    monkeypatch.setattr(svc_mod, "AI_RATE_WINDOW", 60)

    svc.call_bot("essay", "p1", user_id="u1")
    svc.call_bot("essay", "p2", user_id="u1")
    with pytest.raises(RateLimitError):
        svc.call_bot("essay", "p3", user_id="u1")

    # 其他用户不受影响
    svc.call_bot("essay", "p3", user_id="u2")

    # 重置后恢复
    svc.reset_rate_limit()
    svc.call_bot("essay", "p4", user_id="u1")


def test_cache_hit_does_not_consume_rate_limit(monkeypatch):
    svc, counters = _make_service(monkeypatch)
    monkeypatch.setattr(svc_mod, "AI_RATE_LIMIT", 1)
    monkeypatch.setattr(svc_mod, "AI_RATE_WINDOW", 60)

    svc.call_bot("word", "单词：test", user_id="u1")  # 消耗唯一一次配额并写入缓存
    for _ in range(5):
        assert svc.call_bot("word", "单词：test", user_id="u1") == {"ok": True}  # 全部命中缓存
    assert counters["create"] == 1


def test_cache_disabled_when_ttl_zero(monkeypatch):
    svc, counters = _make_service(monkeypatch)
    svc.cache_ttl["word"] = 0  # 关闭缓存 → 每次都重新调用

    svc.call_bot("word", "单词：x", user_id="u1")
    svc.call_bot("word", "单词：x", user_id="u1")
    assert counters["create"] == 2
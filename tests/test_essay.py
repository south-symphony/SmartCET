"""作文批改接口测试（mock 掉扣子智能体，避免真实网络调用）"""
import main


def _valid_ai_result():
    return {
        "score": 12.5,
        "item_score": {"content": 5, "accuracy": 3, "vocab": 2.5, "sentence": 2},
        "error_list": [{"sentence": "I very like it.", "error": "语序错误", "fix": "I like it very much."}],
        "rewrite": "A polished essay.",
        "suggest": "多用复合句。",
    }


def test_submit_essay_success_and_history(client, make_user, monkeypatch):
    user = make_user()
    called = {}

    def fake_call_bot(bot_key, prompt, user_id="cet_user"):
        called["bot_key"] = bot_key
        called["user_id"] = user_id
        called["prompt"] = prompt
        return _valid_ai_result()

    monkeypatch.setattr(main.coze_service, "call_bot", fake_call_bot)

    resp = client.post("/api/essay/submit", json={
        "target_level": "CET4", "essay_content": "My essay about teamwork."
    }, headers=user["headers"])
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["score"] == 12.5
    assert body["data"]["record_id"]
    assert called["bot_key"] == "essay"
    assert called["user_id"] == str(user["user_id"])

    # 历史列表与详情能查到
    lst = client.get("/api/essay/list", headers=user["headers"]).json()["data"]
    assert len(lst) == 1 and lst[0]["essay_content"] == "My essay about teamwork."
    detail = client.get(f"/api/essay/detail?record_id={body['data']['record_id']}", headers=user["headers"]).json()
    assert detail["code"] == 0
    assert detail["data"]["suggestion"] == "多用复合句。"


def test_submit_essay_ai_failures_are_friendly(client, make_user, monkeypatch):
    user = make_user()
    cases = [
        lambda *a, **k: (_ for _ in ()).throw(Exception("模拟网络超时")),
        lambda *a, **k: None,
        lambda *a, **k: "抱歉，我暂时无法处理",
        lambda *a, **k: {"item_score": {}, "error_list": []},  # 缺 score
    ]
    for fake in cases:
        monkeypatch.setattr(main.coze_service, "call_bot", fake)
        resp = client.post("/api/essay/submit", json={
            "target_level": "CET4", "essay_content": "test essay"
        }, headers=user["headers"])
        assert resp.status_code == 200
        body = resp.json()
        assert body["code"] == 1
        assert body["message"].startswith("作文批改失败")

    # 全程没有写入任何记录
    lst = client.get("/api/essay/list", headers=user["headers"]).json()["data"]
    assert lst == []


def test_submit_essay_requires_login(client):
    resp = client.post("/api/essay/submit", json={"target_level": "CET4", "essay_content": "abc"})
    assert resp.status_code == 401

def test_body_user_id_is_ignored_always_uses_token_user(client, make_user, monkeypatch):
    """请求体里伪造别人的 user_id 无效，记录只归属于 Token 对应用户"""
    user_a = make_user()
    user_b = make_user()
    monkeypatch.setattr(main.coze_service, "call_bot", lambda *a, **k: _valid_ai_result())

    resp = client.post("/api/essay/submit", json={
        "user_id": user_a["user_id"], "target_level": "CET4", "essay_content": "B 的作文"
    }, headers=user_b["headers"])
    assert resp.json()["code"] == 0

    assert client.get("/api/essay/list", headers=user_a["headers"]).json()["data"] == []
    assert len(client.get("/api/essay/list", headers=user_b["headers"]).json()["data"]) == 1

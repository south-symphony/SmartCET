"""入学测评：出题兜底、测评分析与计划生成测试（mock AI）"""
import main


def test_quiz_questions_fallback_to_local_word_bank(client, make_user, monkeypatch):
    """未配置独立 BOT_QUIZ 时，直接用本地词库生成 15 道题"""
    user = make_user()
    monkeypatch.setitem(main.BOT_IDS, "quiz", "")
    resp = client.get("/api/assessment/questions?level=CET6", headers=user["headers"])
    questions = resp.json()["data"]["questions"]
    assert len(questions) == 15
    for q in questions:
        assert q["question"] and len(q["options"]) == 4
        assert len(set(q["options"])) == 4
        assert 0 <= q["answer"] <= 3
        assert q["options"][q["answer"]] not in ("", None)


def test_quiz_questions_uses_independent_quiz_bot_when_configured(client, make_user, monkeypatch):
    user = make_user()
    monkeypatch.setitem(main.BOT_IDS, "quiz", "fake-quiz-bot")
    used = {}

    def fake_call_bot(bot_key, prompt, user_id="cet_user"):
        used["bot_key"] = bot_key
        return {"questions": [
            {"question": f"释义{i}", "options": ["a", "b", "c", "d"], "answer": i % 4} for i in range(15)
        ]}

    monkeypatch.setattr(main.coze_service, "call_bot", fake_call_bot)
    resp = client.get("/api/assessment/questions?level=CET4", headers=user["headers"])
    questions = resp.json()["data"]["questions"]
    assert used["bot_key"] == "quiz"
    assert len(questions) == 15
    assert questions[0]["question"] == "释义0"


def test_quiz_questions_fallback_when_quiz_bot_fails(client, make_user, monkeypatch):
    user = make_user()
    monkeypatch.setitem(main.BOT_IDS, "quiz", "fake-quiz-bot")
    monkeypatch.setattr(main.coze_service, "call_bot",
                        lambda *a, **k: (_ for _ in ()).throw(Exception("模拟故障")))
    resp = client.get("/api/assessment/questions?level=CET4", headers=user["headers"])
    assert len(resp.json()["data"]["questions"]) == 15


def _mock_assessment(monkeypatch, analysis=None, plan=None):
    calls = {"n": 0}
    analysis = analysis or {"weak_module": ["写作", "词汇"], "ability_level": "中等", "summary": "总体尚可"}
    plan = plan or {
        "daily_task": {"new_word_count": 25, "review_word_count": 15, "essay_frequency": "每周3篇"},
        "plan_description": "先背词再练写作",
    }

    def fake_call_bot(bot_key, prompt, user_id="cet_user"):
        calls["n"] += 1
        if bot_key == "essay":
            return {"score": 11}
        if bot_key == "analysis":
            return analysis
        if bot_key == "plan":
            return plan
        raise AssertionError("unexpected bot_key: " + bot_key)

    monkeypatch.setattr(main.coze_service, "call_bot", fake_call_bot)
    return calls


def test_assessment_submit_success_and_plan_upsert(client, make_user, monkeypatch):
    user = make_user()
    _mock_assessment(monkeypatch)
    payload = {
        "target_level": "CET4",
        "vocab_accuracy": 0.7,
        "writing_score": 9,
        "essay_content": "My essay.",
        "daily_minutes": 40,
    }
    resp = client.post("/api/assessment/submit", json=payload, headers=user["headers"])
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["assessment"]["ability_level"] == "中等"
    assert body["data"]["study_plan"]["daily_task"]["new_word_count"] == 25

    plan = client.get("/api/plan/current", headers=user["headers"]).json()["data"]
    assert plan["new_word_count"] == 25

    # 测评历史
    lst = client.get("/api/assessment/list", headers=user["headers"]).json()["data"]
    assert len(lst) == 1
    assert abs(lst[0]["writing_score"] - 11) < 1e-6  # 写作分使用作文智能体真实评分

    # 再次提交 → 更新原计划而不是新增
    _mock_assessment(monkeypatch, plan={
        "daily_task": {"new_word_count": 30, "review_word_count": 10, "essay_frequency": "每周2篇"},
        "plan_description": "加强版",
    })
    resp = client.post("/api/assessment/submit", json=payload, headers=user["headers"])
    assert resp.json()["code"] == 0
    plan = client.get("/api/plan/current", headers=user["headers"]).json()["data"]
    assert plan["new_word_count"] == 30
    lst = client.get("/api/assessment/list", headers=user["headers"]).json()["data"]
    assert len(lst) == 2


def test_assessment_ai_failures_return_friendly_message(client, make_user, monkeypatch):
    user = make_user()
    base = {"target_level": "CET4", "vocab_accuracy": 0.5, "writing_score": 8, "daily_minutes": 30}

    # 分析结果不合法
    monkeypatch.setattr(main.coze_service, "call_bot", lambda *a, **k: "not json")
    resp = client.post("/api/assessment/submit", json=base, headers=user["headers"])
    assert resp.json()["code"] == 1
    assert "测评分析失败" in resp.json()["message"]

    # 分析正常、计划 daily_task 类型错误
    calls = {"n": 0}

    def bad_plan(*a, **k):
        calls["n"] += 1
        if calls["n"] == 1:
            return {"weak_module": ["词汇"], "ability_level": "中等", "summary": "ok"}
        return {"daily_task": "不是对象", "plan_description": ""}

    monkeypatch.setattr(main.coze_service, "call_bot", bad_plan)
    resp = client.post("/api/assessment/submit", json=base, headers=user["headers"])
    assert resp.json()["code"] == 1
    assert "备考计划生成失败" in resp.json()["message"]

    # N1：分析失败、计划失败都不应留下孤立的测评记录
    lst = client.get("/api/assessment/list", headers=user["headers"]).json()["data"]
    assert lst == []


def test_plan_failure_keeps_existing_assessment_and_plan_unchanged(client, make_user, monkeypatch):
    """N1：已有测评与计划时，本次计划生成失败不能写入新测评，也不能改坏旧计划"""
    user = make_user()
    payload = {
        "target_level": "CET4",
        "vocab_accuracy": 0.7,
        "writing_score": 9,
        "essay_content": "",
        "daily_minutes": 40,
    }

    _mock_assessment(monkeypatch)
    assert client.post("/api/assessment/submit", json=payload, headers=user["headers"]).json()["code"] == 0
    assert len(client.get("/api/assessment/list", headers=user["headers"]).json()["data"]) == 1
    assert client.get("/api/plan/current", headers=user["headers"]).json()["data"]["new_word_count"] == 25

    # 分析成功、计划失败
    calls = {"n": 0}

    def bad_plan(*a, **k):
        calls["n"] += 1
        if calls["n"] == 1:
            return {"weak_module": ["阅读"], "ability_level": "良好", "summary": "ok"}
        return {"daily_task": "不是对象", "plan_description": ""}

    monkeypatch.setattr(main.coze_service, "call_bot", bad_plan)
    resp = client.post("/api/assessment/submit", json=payload, headers=user["headers"])
    assert resp.json()["code"] == 1
    assert "备考计划生成失败" in resp.json()["message"]

    # 测评记录数量与旧计划均保持不变
    assert len(client.get("/api/assessment/list", headers=user["headers"]).json()["data"]) == 1
    plan = client.get("/api/plan/current", headers=user["headers"]).json()["data"]
    assert plan["new_word_count"] == 25
    assert plan["plan_description"] == "先背词再练写作"
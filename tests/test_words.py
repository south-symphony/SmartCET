"""单词组卷、答题提交与词库统计测试"""


def test_quiz_new_questions_structure(client, make_user):
    user = make_user()
    resp = client.get("/api/word/quiz?level=CET4&mode=new", headers=user["headers"])
    data = resp.json()["data"]
    assert data["mode"] == "new"
    assert data["level"] == "CET4"
    questions = data["questions"]
    assert len(questions) == 15
    for q in questions:
        assert q["word"] and q["question"]
        assert len(q["options"]) == 4
        assert len(set(q["options"])) == 4
        assert q["options"][q["answer"]] == q["word"]


def test_submit_marks_mastered_and_shows_in_library(client, make_user):
    user = make_user()
    questions = client.get("/api/word/quiz?level=CET4&mode=new", headers=user["headers"]).json()["data"]["questions"]
    answers = [{"word": q["word"], "selected": q["word"]} for q in questions]

    resp = client.post("/api/word/submit", json={"level": "CET4", "mode": "new", "answers": answers}, headers=user["headers"])
    data = resp.json()["data"]
    assert data["correct"] == 15
    assert data["total"] == 15
    assert data["mastered_count"] == 15
    assert data["wrong_words"] == []

    library = client.get("/api/word/library?level=CET4", headers=user["headers"]).json()["data"]
    assert library["mastered"] == 15
    assert library["total"] == library["mastered"] + library["unmastered"]
    mastered_words = {w["word"] for w in library["words"] if w["mastered"]}
    assert mastered_words == {q["word"] for q in questions}

    # 新学组卷不再出现已掌握的单词
    new_questions = client.get("/api/word/quiz?level=CET4&mode=new", headers=user["headers"]).json()["data"]["questions"]
    assert all(q["word"] not in mastered_words for q in new_questions)


def test_review_mode_uses_mastered_words_and_wrong_resets(client, make_user):
    user = make_user()
    # 初始没有已掌握词，复习组卷为空
    resp = client.get("/api/word/quiz?level=CET4&mode=review", headers=user["headers"])
    assert resp.json()["data"]["questions"] == []

    questions = client.get("/api/word/quiz?level=CET4&mode=new", headers=user["headers"]).json()["data"]["questions"]
    answers = [{"word": q["word"], "selected": q["word"]} for q in questions]
    client.post("/api/word/submit", json={"level": "CET4", "mode": "new", "answers": answers}, headers=user["headers"])

    # 复习组卷的单词全部来自已掌握词
    review = client.get("/api/word/quiz?level=CET4&mode=review", headers=user["headers"]).json()["data"]["questions"]
    assert len(review) == 15
    mastered_words = {q["word"] for q in questions}
    assert {q["word"] for q in review} <= mastered_words

    # 复习答错 → 重置为未掌握
    first = review[0]
    wrong_answers = [{"word": first["word"], "selected": [o for o in first["options"] if o != first["word"]][0]}]
    resp = client.post("/api/word/submit", json={"level": "CET4", "mode": "review", "answers": wrong_answers}, headers=user["headers"])
    data = resp.json()["data"]
    assert data["correct"] == 0
    assert data["wrong_words"][0]["word"] == first["word"]
    assert data["mastered_count"] == 14

    library = client.get("/api/word/library?level=CET4", headers=user["headers"]).json()["data"]
    assert library["mastered"] == 14


def test_submit_validates_level(client, make_user):
    user = make_user()
    resp = client.post("/api/word/submit", json={"level": "BAD", "mode": "new", "answers": []}, headers=user["headers"])
    assert resp.status_code == 422

def test_word_query_input_validation(client, make_user):
    user = make_user()
    resp = client.get("/api/word/query?word=&level=CET4", headers=user["headers"])
    assert resp.json()["code"] == 1
    resp = client.get("/api/word/query?word=" + "a" * 60 + "&level=CET4", headers=user["headers"])
    assert resp.json()["code"] == 1


def test_word_stats_lightweight_endpoint(client, make_user):
    """N4：首页统计接口只返回数量，不返回单词列表"""
    user = make_user()
    resp = client.get("/api/word/stats?level=CET4", headers=user["headers"])
    body = resp.json()
    assert body["code"] == 0
    d = body["data"]
    assert d["level"] == "CET4"
    assert d["total"] > 1000
    assert d["mastered"] == 0
    assert d["unmastered"] == d["total"]
    assert "words" not in d

    # 无 token 不能访问
    assert client.get("/api/word/stats?level=CET4").status_code == 401


def test_word_library_pagination_search_and_filter(client, make_user):
    """N4：词库接口支持分页、关键词搜索、掌握状态筛选，默认不传 page 仍返回全量"""
    user = make_user()
    stats = client.get("/api/word/stats?level=CET4", headers=user["headers"]).json()["data"]
    total = stats["total"]

    # 默认不传 page：保持兼容返回全量
    full = client.get("/api/word/library?level=CET4", headers=user["headers"]).json()["data"]
    assert len(full["words"]) == total
    assert full["pages"] == 1

    # 分页：每页 50，页码、总数、页数正确，且相邻页不重复
    page_size = 50
    p1 = client.get(f"/api/word/library?level=CET4&page=1&page_size={page_size}", headers=user["headers"]).json()["data"]
    p2 = client.get(f"/api/word/library?level=CET4&page=2&page_size={page_size}", headers=user["headers"]).json()["data"]
    assert len(p1["words"]) == page_size
    assert p1["matched"] == total
    assert p1["pages"] == (total + page_size - 1) // page_size
    assert p1["page"] == 1 and p2["page"] == 2
    assert {w["word"] for w in p1["words"]}.isdisjoint({w["word"] for w in p2["words"]})

    last = client.get(
        f"/api/word/library?level=CET4&page={p1['pages']}&page_size={page_size}", headers=user["headers"]
    ).json()["data"]
    assert len(last["words"]) == total - page_size * (p1["pages"] - 1)

    # 关键词搜索（单词或释义）
    kw = client.get(
        "/api/word/library?level=CET4&page=1&page_size=20&keyword=abandon", headers=user["headers"]
    ).json()["data"]
    assert kw["matched"] >= 1
    assert all("abandon" in w["word"].lower() or "abandon" in (w["meaning"] or "").lower() for w in kw["words"])
    assert len(kw["words"]) <= 20

    # 学 15 个词后按掌握状态筛选
    questions = client.get("/api/word/quiz?level=CET4&mode=new", headers=user["headers"]).json()["data"]["questions"]
    answers = [{"word": q["word"], "selected": q["word"]} for q in questions]
    client.post("/api/word/submit", json={"level": "CET4", "mode": "new", "answers": answers}, headers=user["headers"])

    stats = client.get("/api/word/stats?level=CET4", headers=user["headers"]).json()["data"]
    assert stats["mastered"] == 15
    mastered = client.get(
        "/api/word/library?level=CET4&page=1&page_size=50&status=mastered", headers=user["headers"]
    ).json()["data"]
    assert mastered["matched"] == 15
    assert len(mastered["words"]) == 15
    assert all(w["mastered"] for w in mastered["words"])

    unmastered = client.get(
        "/api/word/library?level=CET4&page=1&page_size=50&status=unmastered", headers=user["headers"]
    ).json()["data"]
    assert unmastered["matched"] == total - 15
    assert len(unmastered["words"]) == 50
    assert all(not w["mastered"] for w in unmastered["words"])

    # 非法 page_size 被参数校验拦截
    assert client.get("/api/word/library?level=CET4&page=1&page_size=999", headers=user["headers"]).status_code == 422

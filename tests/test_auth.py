"""鉴权、越权防护与静态托管测试"""
import json
import uuid

from database import SessionLocal
from models import EssayRecord


def test_health_and_static_hosting(client):
    """健康检查 + 前端静态页面由后端托管"""
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["code"] == 0

    resp = client.get("/login.html")
    assert resp.status_code == 200
    assert "登录" in resp.text

    resp = client.get("/common.js")
    assert resp.status_code == 200

    resp = client.get("/", follow_redirects=False)
    assert resp.status_code in (302, 307)
    assert resp.headers["location"].endswith("/login.html")


def test_register_and_login_returns_token(client):
    username = "u_" + uuid.uuid4().hex[:12]
    resp = client.post("/api/user/register", json={"username": username, "password": "123456", "target_level": "CET6"})
    assert resp.json()["code"] == 0

    # 重复注册被拒绝
    resp = client.post("/api/user/register", json={"username": username, "password": "123456", "target_level": "CET6"})
    assert resp.json()["code"] == 1

    # 密码错误
    resp = client.post("/api/user/login", json={"username": username, "password": "wrong-pass"})
    assert resp.json()["code"] == 1

    # 正确登录返回 token
    resp = client.post("/api/user/login", json={"username": username, "password": "123456"})
    data = resp.json()["data"]
    assert data["token"]
    assert data["username"] == username
    assert data["target_level"] == "CET6"


def test_register_validation(client):
    # 密码太短、等级非法应被 Pydantic 拦截（422）
    resp = client.post("/api/user/register", json={"username": "ab", "password": "123", "target_level": "CET4"})
    assert resp.status_code == 422
    resp = client.post("/api/user/register", json={"username": "abcd", "password": "123456", "target_level": "BAD"})
    assert resp.status_code == 422


def test_protected_endpoints_require_token(client):
    endpoints = [
        ("GET", "/api/essay/list"),
        ("GET", "/api/assessment/list"),
        ("GET", "/api/plan/current"),
        ("GET", "/api/word/quiz?level=CET4&mode=new"),
        ("GET", "/api/word/library?level=CET4"),
        ("GET", "/api/assessment/questions?level=CET4"),
        ("GET", "/api/essay/detail?record_id=1"),
        ("GET", "/api/word/query?word=abandon&level=CET4"),
    ]
    for method, url in endpoints:
        resp = client.request(method, url)
        assert resp.status_code == 401, f"{url} 应该返回 401，实际 {resp.status_code}"
        assert resp.json()["code"] == 401
        assert resp.json()["message"]

    # 伪造 / 篡改的 token 同样被拒绝
    bad = client.get("/api/word/library?level=CET4", headers={"Authorization": "Bearer abc.def"})
    assert bad.status_code == 401


def test_token_tamper_rejected(make_user):
    user = make_user()
    tampered = user["token"][:-1] + ("0" if user["token"][-1] != "0" else "1")
    import main as main_module
    from fastapi.testclient import TestClient
    client = TestClient(main_module.app)
    resp = client.get("/api/word/library?level=CET4", headers={"Authorization": f"Bearer {tampered}"})
    assert resp.status_code == 401


def _create_essay_record(user_id: int, content: str) -> int:
    db = SessionLocal()
    try:
        rec = EssayRecord(
            user_id=user_id,
            target_level="CET4",
            essay_content=content,
            total_score=10,
            score_detail=json.dumps({"content": 5}),
            error_list=json.dumps([]),
            rewrite_content="rewrite",
            suggestion="keep going",
        )
        db.add(rec)
        db.commit()
        db.refresh(rec)
        return rec.id
    finally:
        db.close()


def test_idor_essay_detail_and_list_isolated(client, make_user):
    """A 用户的作文记录，B 用户不能查看，也不会出现在 B 的列表里"""
    user_a = make_user()
    user_b = make_user()
    record_id = _create_essay_record(user_a["user_id"], "A 的私有作文内容")

    # 本人可以查看
    resp = client.get(f"/api/essay/detail?record_id={record_id}", headers=user_a["headers"])
    assert resp.json()["code"] == 0
    assert resp.json()["data"]["essay_content"] == "A 的私有作文内容"

    # 他人不能查看详情
    resp = client.get(f"/api/essay/detail?record_id={record_id}", headers=user_b["headers"])
    assert resp.json()["code"] == 1
    assert "无权" in resp.json()["message"]

    # 他人列表中看不到 A 的记录
    resp = client.get("/api/essay/list", headers=user_b["headers"])
    assert resp.json()["code"] == 0
    assert all(item["id"] != record_id for item in resp.json()["data"])


def test_client_cannot_forge_user_id_in_body(client, make_user):
    """请求体里的 user_id 不再起作用，记录始终归属 token 对应用户"""
    user_a = make_user()
    user_b = make_user()

    created = _create_essay_record(user_a["user_id"], "内容")
    # B 试图冒充 A 的 user_id 查询历史，只会看到自己的（空）列表
    resp = client.get(f"/api/essay/list?user_id={user_a['user_id']}", headers=user_b["headers"])
    assert resp.json()["code"] == 0
    assert all(item["id"] != created for item in resp.json()["data"])


def test_register_and_login_strip_whitespace(client):
    """用户名/密码首尾空格会被去掉，注册与登录结果一致"""
    username = "u_" + uuid.uuid4().hex[:10]
    resp = client.post("/api/user/register", json={
        "username": f"  {username}  ", "password": "  123456  ", "target_level": "CET4"
    })
    assert resp.json()["code"] == 0
    assert resp.json()["data"]["username"] == username

    # 登录时带空格也能用同样密码登录成功
    resp = client.post("/api/user/login", json={"username": f" {username} ", "password": " 123456 "})
    assert resp.json()["code"] == 0
    assert resp.json()["data"]["token"]


def test_whitespace_only_and_overlong_credentials_rejected(client):
    """纯空格用户名/密码、超长密码统一被参数校验拦截（422）"""
    resp = client.post("/api/user/register", json={"username": "      ", "password": "123456", "target_level": "CET4"})
    assert resp.status_code == 422

    resp = client.post("/api/user/register", json={"username": "validname", "password": "      ", "target_level": "CET4"})
    assert resp.status_code == 422

    resp = client.post("/api/user/login", json={"username": "  ", "password": "123456"})
    assert resp.status_code == 422

    resp = client.post("/api/user/login", json={"username": "validname", "password": "a" * 101})
    assert resp.status_code == 422


def test_login_rate_limited_after_repeated_failures(client, make_user):
    """同一用户名连续登录失败达到上限后，即使密码正确也会被暂时拒绝"""
    import main as main_module
    user = make_user()

    for _ in range(main_module.LOGIN_FAIL_LIMIT):
        resp = client.post("/api/user/login", json={"username": user["username"], "password": "wrong-pass"})
        assert resp.json()["code"] == 1

    resp = client.post("/api/user/login", json={"username": user["username"], "password": "123456"})
    assert resp.json()["code"] == 1
    assert "次数过多" in resp.json()["message"]


def test_register_rate_limited_per_ip(client, monkeypatch):
    """同一 IP 注册次数超过上限后会被拒绝"""
    import main as main_module
    monkeypatch.setattr(main_module, "REGISTER_LIMIT", 3)

    for _ in range(3):
        resp = client.post("/api/user/register", json={
            "username": "rl_" + uuid.uuid4().hex[:10], "password": "123456", "target_level": "CET4"
        })
        assert resp.json()["code"] == 0

    resp = client.post("/api/user/register", json={
        "username": "rl_" + uuid.uuid4().hex[:10], "password": "123456", "target_level": "CET4"
    })
    assert resp.json()["code"] == 1
    assert "频繁" in resp.json()["message"]
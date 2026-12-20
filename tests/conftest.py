"""pytest 公共配置：使用独立的临时数据库，避免污染本地 smartcet.db"""
import os
import sys
import tempfile
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# 必须在导入 main 之前设置，database.py 会读取该环境变量
if not os.environ.get("SMARTCET_DB_PATH"):
    os.environ["SMARTCET_DB_PATH"] = str(Path(tempfile.mkdtemp(prefix="smartcet_test_")) / "test.db")

import pytest
from fastapi.testclient import TestClient

import main
from services.coze_service import coze_service


@pytest.fixture(scope="session")
def client():
    return TestClient(main.app)


@pytest.fixture
def make_user(client):
    """注册并登录一个全新用户，返回 token 与带鉴权头的 headers"""
    def _make(level="CET4"):
        username = "u_" + uuid.uuid4().hex[:12]
        resp = client.post("/api/user/register", json={
            "username": username, "password": "123456", "target_level": level
        })
        assert resp.json()["code"] == 0, resp.text
        resp = client.post("/api/user/login", json={"username": username, "password": "123456"})
        data = resp.json()["data"]
        return {
            "user_id": data["user_id"],
            "username": username,
            "token": data["token"],
            "headers": {"Authorization": f"Bearer {data['token']}"},
        }
    return _make


@pytest.fixture(autouse=True)
def _reset_ai_state():
    """每个用例前清空 AI 缓存、限流计数与登录/注册频率计数，保证互相隔离"""
    coze_service.clear_cache()
    coze_service.reset_rate_limit()
    main.reset_auth_guards()
    yield
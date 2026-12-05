import os
from pathlib import Path


def _load_dotenv(path=".env"):
    """轻量加载 .env 到环境变量，不依赖 python-dotenv"""
    env_path = Path(__file__).resolve().parent / path
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_load_dotenv()

# 敏感信息（PAT）从环境变量读取，禁止硬编码进代码
COZE_PAT = os.environ.get("COZE_PAT", "")
COZE_BASE_URL = os.environ.get("COZE_BASE_URL", "https://api.coze.cn/v3")

BOT_IDS = {
    "word": os.environ.get("BOT_WORD", "7705784003152412708"),
    "essay": os.environ.get("BOT_ESSAY", "7705782904206458899"),
    "analysis": os.environ.get("BOT_ANALYSIS", "7705784011784372274"),
    "plan": os.environ.get("BOT_PLAN", "7705783636880506918"),

    "quiz": os.environ.get("BOT_QUIZ", "7705784003152412708")
}

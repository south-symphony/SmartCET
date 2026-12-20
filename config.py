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

# 登录 Token 签名密钥（公网部署请在 .env 中设置自己的随机密钥）
SECRET_KEY = os.environ.get("SECRET_KEY", "smartcet-dev-secret-change-me")
# Token 有效期（秒），默认 7 天
TOKEN_EXPIRE_SECONDS = int(os.environ.get("TOKEN_EXPIRE_SECONDS", str(7 * 24 * 3600)))

# AI 调用限流：同一用户在 AI_RATE_WINDOW 秒内最多调用 AI_RATE_LIMIT 次
AI_RATE_LIMIT = int(os.environ.get("AI_RATE_LIMIT", "20"))
AI_RATE_WINDOW = int(os.environ.get("AI_RATE_WINDOW", "60"))
# AI 结果缓存时间（秒）
AI_CACHE_TTL_WORD = int(os.environ.get("AI_CACHE_TTL_WORD", str(24 * 3600)))
AI_CACHE_TTL_QUIZ = int(os.environ.get("AI_CACHE_TTL_QUIZ", "600"))

# 登录失败 / 注册频率限制（防暴力破解与批量注册）
LOGIN_FAIL_LIMIT = int(os.environ.get("LOGIN_FAIL_LIMIT", "5"))        # 同一用户名窗口内最多失败次数
LOGIN_IP_FAIL_LIMIT = int(os.environ.get("LOGIN_IP_FAIL_LIMIT", "20"))  # 同一 IP 窗口内最多失败次数
LOGIN_FAIL_WINDOW = int(os.environ.get("LOGIN_FAIL_WINDOW", "300"))     # 统计窗口（秒）
REGISTER_LIMIT = int(os.environ.get("REGISTER_LIMIT", "10"))            # 同一 IP 窗口内最多注册次数
REGISTER_WINDOW = int(os.environ.get("REGISTER_WINDOW", "600"))         # 注册统计窗口（秒）

BOT_IDS = {
    "word": os.environ.get("BOT_WORD", "7705784003152412708"),
    "essay": os.environ.get("BOT_ESSAY", "7705782904206458899"),
    "analysis": os.environ.get("BOT_ANALYSIS", "7705784011784372274"),
    "plan": os.environ.get("BOT_PLAN", "7705783636880506918"),
    # 测评出题使用独立智能体；未配置时自动回退本地词库组题
    "quiz": os.environ.get("BOT_QUIZ", ""),
}
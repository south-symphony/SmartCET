import os
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# 数据库文件固定放在项目目录下，避免受启动目录影响；
# 可通过环境变量 SMARTCET_DB_PATH 指定其它路径（自动化测试用临时库）
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = os.environ.get("SMARTCET_DB_PATH") or str(BASE_DIR / "smartcet.db")
SQLALCHEMY_DATABASE_URL = f"sqlite:///{Path(DB_PATH).as_posix()}"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
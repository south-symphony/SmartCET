from pydantic import BaseModel, Field, field_validator
from typing import List

VALID_LEVELS = {"CET4", "CET6"}


def _check_level(v: str) -> str:
    """校验备考等级，只允许 CET4 / CET6"""
    if v not in VALID_LEVELS:
        raise ValueError("等级必须是 CET4 或 CET6")
    return v


def _strip_str(v):
    """去掉首尾空白（字符串以外的类型原样返回，交给后续类型校验）"""
    return v.strip() if isinstance(v, str) else v


class EssaySubmitReq(BaseModel):
    # 不再接收客户端传入的 user_id，当前用户身份统一从登录 Token 中获取
    target_level: str
    essay_content: str = Field(min_length=1, max_length=5000)

    @field_validator("target_level")
    @classmethod
    def _v_level(cls, v):
        return _check_level(v)


class AssessmentSubmitReq(BaseModel):
    target_level: str
    vocab_accuracy: float = Field(ge=0, le=1)
    writing_score: float = Field(default=0, ge=0, le=15)
    essay_content: str = Field(default="", max_length=5000)
    daily_minutes: int = Field(default=40, ge=1, le=600)

    @field_validator("target_level")
    @classmethod
    def _v_level(cls, v):
        return _check_level(v)


class UserRegisterReq(BaseModel):
    username: str = Field(min_length=2, max_length=50)
    password: str = Field(min_length=6, max_length=100)
    target_level: str = "CET4"

    @field_validator("username", "password", mode="before")
    @classmethod
    def _v_strip(cls, v):
        # 先去掉首尾空白再校验长度，防止 "   " 这类纯空格用户名/密码通过
        return _strip_str(v)

    @field_validator("target_level")
    @classmethod
    def _v_level(cls, v):
        return _check_level(v)


class UserLoginReq(BaseModel):
    username: str = Field(min_length=2, max_length=50)
    password: str = Field(min_length=6, max_length=100)

    @field_validator("username", "password", mode="before")
    @classmethod
    def _v_strip(cls, v):
        return _strip_str(v)


class WordAnswer(BaseModel):
    word: str
    selected: str


class WordSubmitReq(BaseModel):
    level: str
    mode: str = "new"
    answers: List[WordAnswer]

    @field_validator("level")
    @classmethod
    def _v_level(cls, v):
        return _check_level(v)
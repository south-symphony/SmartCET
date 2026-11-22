from pydantic import BaseModel
from typing import List, Optional


class EssaySubmitReq(BaseModel):
    user_id: int
    target_level: str
    essay_content: str


class AssessmentSubmitReq(BaseModel):
    user_id: int
    target_level: str
    vocab_accuracy: float
    reading_accuracy: float
    writing_score: float
    daily_minutes: int = 40

class UserRegisterReq(BaseModel):
    username: str
    password: str
    target_level: str = "CET4"


class UserLoginReq(BaseModel):
    username: str
    password: str


class WordAnswer(BaseModel):
    word: str
    selected: str


class WordSubmitReq(BaseModel):
    user_id: int
    level: str
    mode: str = "new"  
    answers: List[WordAnswer]

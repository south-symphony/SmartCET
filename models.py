from sqlalchemy import Column, Integer, String, Float, Text, DateTime
from database import Base
from datetime import datetime


class User(Base):
    __tablename__ = "user"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    target_level = Column(String(10), default="CET4")
    create_time = Column(DateTime, default=datetime.now)
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    is_deleted = Column(Integer, default=0)


class Assessment(Base):
    __tablename__ = "assessment"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    vocab_accuracy = Column(Float, nullable=False)
    reading_accuracy = Column(Float, nullable=False)
    writing_score = Column(Float, nullable=False)
    weak_module = Column(Text, nullable=False)
    ability_level = Column(String(20), nullable=False)
    create_time = Column(DateTime, default=datetime.now)


class StudyPlan(Base):
    __tablename__ = "study_plan"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, unique=True, nullable=False)
    new_word_count = Column(Integer, nullable=False)
    review_word_count = Column(Integer, nullable=False)
    essay_frequency = Column(String(50), nullable=False)
    plan_description = Column(Text, nullable=False)
    create_time = Column(DateTime, default=datetime.now)
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class WordRecord(Base):
    __tablename__ = "word_record"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    word = Column(String(100), nullable=False)
    status = Column(Integer, nullable=False)
    review_count = Column(Integer, default=0)
    create_time = Column(DateTime, default=datetime.now)
    update_time = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class WordBank(Base):
    """内置四六级词库：单词、音标、中文释义、等级"""
    __tablename__ = "word_bank"
    id = Column(Integer, primary_key=True, index=True)
    word = Column(String(100), unique=True, nullable=False)
    phonetic = Column(String(100), default="")
    meaning = Column(Text, nullable=False)
    level = Column(String(10), default="CET4")


class EssayRecord(Base):
    __tablename__ = "essay_record"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, nullable=False)
    target_level = Column(String(10), nullable=False)
    essay_content = Column(Text, nullable=False)
    total_score = Column(Float, nullable=False)
    score_detail = Column(Text, nullable=False)
    error_list = Column(Text, nullable=False)
    rewrite_content = Column(Text, nullable=False)
    suggestion = Column(Text, nullable=False)
    create_time = Column(DateTime, default=datetime.now)


"""词库种子与规模测试"""
from database import SessionLocal
from models import WordBank
from seed import init_seed_words


def test_word_bank_is_complete_and_disjoint():
    db = SessionLocal()
    try:
        total = db.query(WordBank).count()
        cet4 = db.query(WordBank).filter_by(level="CET4").count()
        cet6 = db.query(WordBank).filter_by(level="CET6").count()
        assert total == cet4 + cet6
        assert cet4 >= 4000, f"CET4 词库偏少: {cet4}"
        assert cet6 >= 1900, f"CET6 词库偏少: {cet6}"

        # WordBank.word 有唯一约束：同一个单词不能同时出现在两个等级
        words = [w for (w,) in db.query(WordBank.word).all()]
        assert len(words) == len(set(words))

        # 属性完整性
        empty = db.query(WordBank).filter(
            (WordBank.phonetic == "") | (WordBank.meaning == "")
        ).count()
        assert empty == 0

        # 原有精选词条保持不变
        legacy = db.query(WordBank).filter_by(word="abandon", level="CET4").first()
        assert legacy is not None and legacy.meaning == "v. 放弃，抛弃"
    finally:
        db.close()


def test_seed_is_incremental_and_idempotent():
    db = SessionLocal()
    try:
        before = db.query(WordBank).count()
        init_seed_words(db)
        after = db.query(WordBank).count()
        assert before == after  # 再次同步不重复插入
    finally:
        db.close()
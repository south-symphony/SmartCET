"""测试后端对 AI 返回异常时的容错表现（可反复运行，不影响真实数据）

原理：直接调用接口函数，把 coze_service.call_bot 临时替换成返回各种坏数据的假函数，
观察接口是否返回友好提示而不是抛 500 / KeyError。
运行方式：python test_ai_fallback.py
"""
import json

import main
import schemas
from database import SessionLocal
from models import EssayRecord, Assessment, StudyPlan

TEST_USER = 987654321  # 专用测试用户，跑完自动清理


def show(label, resp):
    print(f"\n=== {label} ===")
    print(json.dumps(resp, ensure_ascii=False, indent=2))


def cleanup(db):
    db.query(EssayRecord).filter_by(user_id=TEST_USER).delete()
    db.query(Assessment).filter_by(user_id=TEST_USER).delete()
    db.query(StudyPlan).filter_by(user_id=TEST_USER).delete()
    db.commit()


def run():
    db = SessionLocal()
    try:
        # 1) 智能体调用直接抛异常（模拟网络/PAT/超时错误）
        main.coze_service.call_bot = lambda *a, **k: (_ for _ in ()).throw(Exception("模拟网络超时"))
        show("作文：call_bot 抛异常", main.submit_essay(
            schemas.EssaySubmitReq(user_id=TEST_USER, target_level="CET4", essay_content="test"), db))

        # 2) 返回 None（智能体没有任何有效回复）
        main.coze_service.call_bot = lambda *a, **k: None
        show("作文：返回 None", main.submit_essay(
            schemas.EssaySubmitReq(user_id=TEST_USER, target_level="CET4", essay_content="test"), db))

        # 3) 返回一段非 JSON 的文本
        main.coze_service.call_bot = lambda *a, **k: "抱歉，我暂时无法处理这个请求"
        show("作文：返回非 JSON 文本", main.submit_essay(
            schemas.EssaySubmitReq(user_id=TEST_USER, target_level="CET4", essay_content="test"), db))

        # 4) 返回 dict 但缺少 score 字段
        main.coze_service.call_bot = lambda *a, **k: {"item_score": {}, "error_list": [], "rewrite": "", "suggest": ""}
        show("作文：缺 score 字段", main.submit_essay(
            schemas.EssaySubmitReq(user_id=TEST_USER, target_level="CET4", essay_content="test"), db))

        # 5) 分析智能体缺 summary（旧版会 KeyError → 500，现在应降级成功）
        calls = {"n": 0}

        def analysis_ok_plan_ok(*a, **k):
            calls["n"] += 1
            if calls["n"] == 1:
                return {"weak_module": ["听力", "写作"], "ability_level": "中等"}  # 故意没有 summary
            return {"daily_task": {"new_word_count": 20, "review_word_count": 10, "essay_frequency": "每周2篇"},
                    "plan_description": "坚持每天背单词"}

        main.coze_service.call_bot = analysis_ok_plan_ok
        show("测评：分析缺 summary（应成功）", main.submit_assessment(
            schemas.AssessmentSubmitReq(user_id=TEST_USER, target_level="CET4", vocab_accuracy=0.6,
                                        writing_score=8, daily_minutes=40), db))

        # 6) 分析正常，但计划返回的 daily_task 不是对象（应报“备考计划生成失败”）
        calls2 = {"n": 0}

        def analysis_ok_plan_bad(*a, **k):
            calls2["n"] += 1
            if calls2["n"] == 1:
                return {"weak_module": ["听力"], "ability_level": "中等", "summary": "总体尚可"}
            return {"daily_task": "这不是对象", "plan_description": ""}

        main.coze_service.call_bot = analysis_ok_plan_bad
        show("测评：计划返回异常 daily_task（应报错）", main.submit_assessment(
            schemas.AssessmentSubmitReq(user_id=TEST_USER, target_level="CET4", vocab_accuracy=0.6,
                                        writing_score=8, daily_minutes=40), db))
    finally:
        cleanup(db)
        db.close()


if __name__ == "__main__":
    run()

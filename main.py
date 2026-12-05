import json
import re
import random

from passlib.context import CryptContext
from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from database import engine, Base, SessionLocal, get_db
import models
import schemas
from fastapi.middleware.cors import CORSMiddleware
from services.coze_service import coze_service



Base.metadata.create_all(bind=engine)


from seed import init_seed_words
_seed_db = SessionLocal()
init_seed_words(_seed_db)
_seed_db.close()

app = FastAPI(title="SmartCET 智能四六级备考系统")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/", summary="健康检查接口")
def health_check():
    return {
        "code": 0,
        "message": "SmartCET 后端服务运行正常",
        "status": "running"
    }

@app.get("/test/word", summary="测试：调用单词智能体")
def test_word_bot(word: str = "approach", level: str = "CET4"):
    prompt = f"单词：{word}\n等级：{level}"
    result = coze_service.call_bot("word", prompt)
    return {
        "code": 0,
        "message": "调用成功",
        "data": result
    }


FALLBACK_QUESTIONS = [
    {"question": "忽略；忽视", "options": ["ignore", "regard", "remark", "remind"], "answer": 0},
    {"question": "获得；取得", "options": ["require", "acquire", "inquire", "admire"], "answer": 1},
    {"question": "环境；周围状况", "options": ["equipment", "settlement", "environment", "statement"], "answer": 2},
    {"question": "充足的；足够的", "options": ["accurate", "adequate", "urgent", "delicate"], "answer": 1},
    {"question": "特征；特点", "options": ["future", "feature", "figure", "fracture"], "answer": 1},
    {"question": "建立；创立", "options": ["establish", "estimate", "evaluate", "escape"], "answer": 0},
    {"question": "明显的；显而易见的", "options": ["obscure", "obvious", "objective", "occasional"], "answer": 1},
    {"question": "贡献；捐献", "options": ["distribute", "construct", "contribute", "compare"], "answer": 2},
    {"question": "优先；优先权", "options": ["privacy", "priority", "property", "prosperity"], "answer": 1},
    {"question": "坚持；坚决主张", "options": ["consist", "persist", "assist", "insist"], "answer": 3},
    {"question": "探索；探究", "options": ["exploit", "explore", "explode", "export"], "answer": 1},
    {"question": "方便的；便利的", "options": ["confident", "consistent", "convenient", "conservative"], "answer": 2},
    {"question": "减少；降低", "options": ["produce", "reduce", "refuse", "reveal"], "answer": 1},
    {"question": "影响；作用", "options": ["influence", "invoice", "intelligence", "instrument"], "answer": 0},
    {"question": "必要的；必需的", "options": ["potential", "essential", "eventual", "influential"], "answer": 1}
]


def _parse_quiz_questions(raw):
    """把智能体返回结果解析成题目列表，兼容 dict / list / 字符串内嵌 JSON"""
    data = raw
    if isinstance(raw, str):
        try:
            data = json.loads(raw)
        except Exception:
            m = re.search(r'(\[[\s\S]*\]|\{[\s\S]*\})', raw)
            if m:
                try:
                    data = json.loads(m.group(1))
                except Exception:
                    return []
            else:
                return []
    if isinstance(data, dict):
        data = data.get("questions") or data.get("data") or []
    if not isinstance(data, list):
        return []

    questions = []
    for item in data:
        if not isinstance(item, dict):
            continue
        q = item.get("question") or item.get("q") or item.get("word_cn")
        opts = item.get("options") or item.get("choices")
        ans = item.get("answer")
        if not q or not isinstance(opts, list) or len(opts) < 4:
            continue
        opts = [str(o) for o in opts[:4]]
        try:
            ans = int(ans)
        except Exception:
            ans = 0
        if ans < 0 or ans > 3:
            ans = 0
        questions.append({"question": str(q), "options": opts, "answer": ans})
        if len(questions) >= 15:
            break
    return questions


@app.get("/api/assessment/questions", summary="获取智能体生成的测评题目")
def get_quiz_questions(level: str = "CET4"):
    prompt = f"""请为{level}四六级入学测评生成15道英语词汇选择题。
要求：每题给出一个中文释义，提供4个英文单词选项，其中1个为正确答案，其余3个为形近或近义干扰项，单词难度符合{level}水平。
严格只返回JSON，不要任何解释文字，格式如下：
{{"questions":[{{"question":"中文释义","options":["选项A","选项B","选项C","选项D"],"answer":0}}]}}
answer为正确选项下标，取值0到3。"""
    try:
        raw = coze_service.call_bot("quiz", prompt)
        questions = _parse_quiz_questions(raw)
    except Exception:
        questions = []


    if len(questions) < 15:
        exist = {q["question"] for q in questions}
        for fq in FALLBACK_QUESTIONS:
            if len(questions) >= 15:
                break
            if fq["question"] not in exist:
                questions.append(fq)

    return {
        "code": 0,
        "message": "获取成功",
        "data": {"questions": questions[:15]}
    }

@app.post("/api/essay/submit", summary="提交作文批改")
def submit_essay(req: schemas.EssaySubmitReq, db: Session = Depends(get_db)):
   
    try:
        prompt = f"目标:{req.target_level}\n作文:{req.essay_content}"
        ai_result = coze_service.call_bot("essay", prompt, user_id=str(req.user_id))
        if isinstance(ai_result, str):
            try:
                ai_result = json.loads(ai_result)
            except Exception:
                raise ValueError("智能体返回了无法解析的文本")
        if not isinstance(ai_result, dict):
            raise ValueError("智能体返回格式错误")
        try:
            score = float(ai_result.get("score"))
        except (TypeError, ValueError):
            raise ValueError("智能体返回缺少有效的 score 字段")
        item_score = ai_result.get("item_score") or {}
        error_list = ai_result.get("error_list") or []
        rewrite = ai_result.get("rewrite") or ""
        suggest = ai_result.get("suggest") or ""
    except Exception as e:
        return {"code": 1, "message": f"作文批改失败：{e}"}

    essay_record = models.EssayRecord(
        user_id = req.user_id,
        target_level = req.target_level,
        essay_content = req.essay_content,
        total_score = score,
        score_detail = json.dumps(item_score, ensure_ascii=False),
        error_list = json.dumps(error_list, ensure_ascii=False),
        rewrite_content = rewrite,
        suggestion = suggest
    )
    db.add(essay_record)
    db.commit()
    db.refresh(essay_record)

  
    return {
        "code": 0,
        "message": "批改成功",
        "data": {
            "record_id": essay_record.id,
            "score": score,
            "item_score": item_score,
            "error_list": error_list,
            "rewrite": rewrite,
            "suggest": suggest
        }
    }
@app.post("/api/assessment/submit", summary="提交测评并生成备考计划")
def submit_assessment(req: schemas.AssessmentSubmitReq, db: Session = Depends(get_db)):
    
    # 写作环节：有作文内容则用作文智能体真实评分；失败回退到前端估算值
    writing_score = req.writing_score
    if req.essay_content and req.essay_content.strip():
        try:
            essay_prompt = f"目标:{req.target_level}\n作文:{req.essay_content}"
            essay_result = coze_service.call_bot("essay", essay_prompt, user_id=str(req.user_id))
            if isinstance(essay_result, str):
                essay_result = json.loads(essay_result)
            if isinstance(essay_result, dict) and essay_result.get("score") is not None:
                writing_score = float(essay_result["score"])
        except Exception:
            pass

    analysis_prompt = f"""目标：{req.target_level}
测评结果：词汇正确率{req.vocab_accuracy*100}%，写作得分{writing_score}/15
请分析学情并严格只返回JSON，不要任何解释文字，格式如下：
{{"weak_module":["薄弱模块1","薄弱模块2"],"ability_level":"能力层级","summary":"学情总评一段话"}}"""
    try:
        analysis_result = coze_service.call_bot("analysis", analysis_prompt, user_id=str(req.user_id))
        if isinstance(analysis_result, str):
            try:
                analysis_result = json.loads(analysis_result)
            except Exception:
                raise ValueError("智能体返回了无法解析的文本")
        if not isinstance(analysis_result, dict):
            raise ValueError("分析智能体返回格式错误")
        weak_module = analysis_result.get("weak_module") or []
        if isinstance(weak_module, str):
            weak_module = [weak_module]
        ability_level = analysis_result.get("ability_level") or "待提升"
        summary = analysis_result.get("summary") or ""
    except Exception as e:
        return {"code": 1, "message": f"测评分析失败：{e}"}

  
    assessment = models.Assessment(
        user_id = req.user_id,
        vocab_accuracy = req.vocab_accuracy,
        reading_accuracy = req.vocab_accuracy,
        writing_score = writing_score,
        weak_module = json.dumps(weak_module, ensure_ascii=False),
        ability_level = ability_level
    )
    db.add(assessment)
    db.commit()

    
    plan_prompt = f"""目标：{req.target_level}
每日学习时长：{req.daily_minutes}分钟
测评结果：{summary}
薄弱模块：{','.join(weak_module)}
请生成备考计划并严格只返回JSON，不要任何解释文字，格式如下：
{{"daily_task":{{"new_word_count":20,"review_word_count":10,"essay_frequency":"每周2篇"}},"plan_description":"详细计划说明"}}"""
    try:
        plan_result = coze_service.call_bot("plan", plan_prompt, user_id=str(req.user_id))
        if isinstance(plan_result, str):
            try:
                plan_result = json.loads(plan_result)
            except Exception:
                raise ValueError("智能体返回了无法解析的文本")
        if not isinstance(plan_result, dict):
            raise ValueError("计划智能体返回格式错误")
        daily_task = plan_result.get("daily_task") or {}
        if not isinstance(daily_task, dict):
            raise ValueError("daily_task 字段格式错误")
        new_word_count = int(daily_task.get("new_word_count") or 20)
        review_word_count = int(daily_task.get("review_word_count") or 10)
        essay_frequency = str(daily_task.get("essay_frequency") or "每周2篇")
        plan_description = plan_result.get("plan_description") or ""
    except Exception as e:
        return {"code": 1, "message": f"备考计划生成失败：{e}"}

    
    exist_plan = db.query(models.StudyPlan).filter_by(user_id=req.user_id).first()
    if exist_plan:
        exist_plan.new_word_count = new_word_count
        exist_plan.review_word_count = review_word_count
        exist_plan.essay_frequency = essay_frequency
        exist_plan.plan_description = plan_description
        db.commit()
        db.refresh(exist_plan)
        plan_record = exist_plan
    else:
        plan_record = models.StudyPlan(
            user_id = req.user_id,
            new_word_count = new_word_count,
            review_word_count = review_word_count,
            essay_frequency = essay_frequency,
            plan_description = plan_description
        )
        db.add(plan_record)
        db.commit()
        db.refresh(plan_record)

  
    return {
        "code": 0,
        "message": "测评完成，备考计划已生成",
        "data": {
            "assessment": {
                "weak_module": weak_module,
                "ability_level": ability_level,
                "summary": summary
            },
            "study_plan": {
                "daily_task": {
                    "new_word_count": new_word_count,
                    "review_word_count": review_word_count,
                    "essay_frequency": essay_frequency
                },
                "plan_description": plan_description
            }
        }
    }

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


@app.post("/api/user/register", summary="用户注册")
def user_register(req: schemas.UserRegisterReq, db: Session = Depends(get_db)):
    
    exist_user = db.query(models.User).filter_by(username=req.username).first()
    if exist_user:
        return {"code": 1, "message": "用户名已被注册"}
    
  
    hashed_password = pwd_context.hash(req.password)
    new_user = models.User(
        username = req.username,
        password_hash = hashed_password,
        target_level = req.target_level
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "code": 0,
        "message": "注册成功",
        "data": {
            "user_id": new_user.id,
            "username": new_user.username,
            "target_level": new_user.target_level
        }
    }

@app.post("/api/user/login", summary="用户登录")
def user_login(req: schemas.UserLoginReq, db: Session = Depends(get_db)):
  
    user = db.query(models.User).filter_by(username=req.username).first()
    if not user:
        return {"code": 1, "message": "用户名或密码错误"}
    
   
    if not pwd_context.verify(req.password, user.password_hash):
        return {"code": 1, "message": "用户名或密码错误"}
    
    
    return {
        "code": 0,
        "message": "登录成功",
        "data": {
            "user_id": user.id,
            "username": user.username,
            "target_level": user.target_level
        }
    }


@app.get("/api/essay/list", summary="查询用户作文批改历史记录")
def get_essay_list(user_id: int, db: Session = Depends(get_db)):
    records = db.query(models.EssayRecord).filter_by(user_id=user_id).order_by(models.EssayRecord.id.desc()).all()
    result = []
    for item in records:
        result.append({
            "id": item.id,
            "target_level": item.target_level,
            "essay_content": item.essay_content,
            "total_score": item.total_score,
            "create_time": item.create_time.strftime("%Y-%m-%d %H:%M:%S") if item.create_time else ""
        })
    return {
        "code": 0,
        "message": "查询成功",
        "data": result
    }

@app.get("/api/essay/detail", summary="查询单条作文批改详情")
def get_essay_detail(record_id: int, db: Session = Depends(get_db)):
    record = db.query(models.EssayRecord).filter_by(id=record_id).first()
    if not record:
        return {"code": 1, "message": "记录不存在"}
    return {
        "code": 0,
        "message": "查询成功",
        "data": {
            "id": record.id,
            "target_level": record.target_level,
            "essay_content": record.essay_content,
            "total_score": record.total_score,
            "score_detail": json.loads(record.score_detail),
            "error_list": json.loads(record.error_list),
            "rewrite_content": record.rewrite_content,
            "suggestion": record.suggestion,
            "create_time": record.create_time.strftime("%Y-%m-%d %H:%M:%S") if record.create_time else ""
        }
    }

@app.get("/api/assessment/list", summary="查询用户测评历史记录")
def get_assessment_list(user_id: int, db: Session = Depends(get_db)):
    records = db.query(models.Assessment).filter_by(user_id=user_id).order_by(models.Assessment.id.desc()).all()
    result = []
    for item in records:
        result.append({
            "id": item.id,
            "vocab_accuracy": item.vocab_accuracy,
            "writing_score": item.writing_score,
            "ability_level": item.ability_level,
            "weak_module": json.loads(item.weak_module),
            "create_time": item.create_time.strftime("%Y-%m-%d %H:%M:%S") if item.create_time else ""
        })
    return {
        "code": 0,
        "message": "查询成功",
        "data": result
    }

@app.get("/api/plan/current", summary="查询用户当前备考计划")
def get_current_plan(user_id: int, db: Session = Depends(get_db)):
    plan = db.query(models.StudyPlan).filter_by(user_id=user_id).first()
    if not plan:
        return {"code": 1, "message": "暂无备考计划，请先完成测评"}
    return {
        "code": 0,
        "message": "查询成功",
        "data": {
            "id": plan.id,
            "new_word_count": plan.new_word_count,
            "review_word_count": plan.review_word_count,
            "essay_frequency": plan.essay_frequency,
            "plan_description": plan.plan_description,
            "create_time": plan.create_time.strftime("%Y-%m-%d %H:%M:%S") if plan.create_time else "",
            "update_time": plan.update_time.strftime("%Y-%m-%d %H:%M:%S") if plan.update_time else ""
        }
    }




def _valid_level(level: str) -> str:
    return level if level in ("CET4", "CET6") else "CET4"


@app.get("/api/word/quiz", summary="单词组卷：new 新学未掌握词 / review 复习已掌握词")
def word_quiz(user_id: int, level: str = "CET4", mode: str = "new", db: Session = Depends(get_db)):
    level = _valid_level(level)
    mode = "review" if mode == "review" else "new"

  
    mastered = {r.word for r in db.query(models.WordRecord).filter_by(user_id=user_id, status=1).all()}
    pool = db.query(models.WordBank).filter_by(level=level).all()

    if mode == "review":
        target = [w for w in pool if w.word in mastered]
    else:
        target = [w for w in pool if w.word not in mastered]

    random.shuffle(target)
    target = target[:15]

    questions = []
    for w in target:
        
        distractors = [x.word for x in pool if x.word != w.word]
        random.shuffle(distractors)
        options = distractors[:3] + [w.word]
        random.shuffle(options)
        questions.append({
            "word": w.word,
            "phonetic": w.phonetic,
            "question": w.meaning,
            "options": options,
            "answer": options.index(w.word)
        })

    return {
        "code": 0,
        "message": "获取成功",
        "data": {"questions": questions, "mode": mode, "level": level}
    }


@app.post("/api/word/submit", summary="提交单词答题结果，标记掌握状态")
def word_submit(req: schemas.WordSubmitReq, db: Session = Depends(get_db)):
    correct = 0
    wrong_words = []

    for ans in req.answers:
        word = (ans.word or "").strip()
        selected = (ans.selected or "").strip()
        if not word:
            continue

        record = db.query(models.WordRecord).filter_by(user_id=req.user_id, word=word).first()
        is_right = selected == word

        if is_right:
            correct += 1
            if record:
                record.status = 1
                if req.mode == "review":
                    record.review_count = (record.review_count or 0) + 1
            else:
                db.add(models.WordRecord(
                    user_id=req.user_id, word=word, status=1,
                    review_count=1 if req.mode == "review" else 0
                ))
        else:
            wrong_words.append({"word": word, "selected": selected})
            if record:
                record.status = 0
            else:
                db.add(models.WordRecord(
                    user_id=req.user_id, word=word, status=0, review_count=0
                ))

    db.commit()

    mastered_count = db.query(models.WordRecord).filter_by(user_id=req.user_id, status=1).count()
    return {
        "code": 0,
        "message": "提交成功",
        "data": {
            "correct": correct,
            "total": len(req.answers),
            "mastered_count": mastered_count,
            "wrong_words": wrong_words
        }
    }


@app.get("/api/word/library", summary="词库掌握情况：按等级列出每词掌握状态与统计")
def word_library(user_id: int, level: str = "CET4", db: Session = Depends(get_db)):
    level = _valid_level(level)
    pool = db.query(models.WordBank).filter_by(level=level).order_by(models.WordBank.word).all()
    mastered = {r.word for r in db.query(models.WordRecord).filter_by(user_id=user_id, status=1).all()}

    words = [{
        "word": w.word,
        "phonetic": w.phonetic,
        "meaning": w.meaning,
        "mastered": w.word in mastered
    } for w in pool]

    total = len(words)
    mastered_num = sum(1 for x in words if x["mastered"])
    return {
        "code": 0,
        "message": "查询成功",
        "data": {
            "level": level,
            "words": words,
            "total": total,
            "mastered": mastered_num,
            "unmastered": total - mastered_num
        }
    }


import json
import re
import threading
import time
import random
from collections import defaultdict, deque
from pathlib import Path

from passlib.context import CryptContext
from fastapi import FastAPI, Depends, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy.orm import Session
from database import engine, Base, SessionLocal, get_db
import models
import schemas
from fastapi.middleware.cors import CORSMiddleware
from services.coze_service import coze_service
from config import (
    BOT_IDS,
    LOGIN_FAIL_LIMIT,
    LOGIN_FAIL_WINDOW,
    LOGIN_IP_FAIL_LIMIT,
    REGISTER_LIMIT,
    REGISTER_WINDOW,
)
from auth import create_token, get_current_user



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


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request, exc):
    """统一鉴权等 HTTP 异常响应格式：{code, message}"""
    return JSONResponse(status_code=exc.status_code, content={"code": exc.status_code, "message": str(exc.detail)})


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    """请求参数校验失败时也返回统一格式，方便前端直接展示 message"""
    errors = exc.errors()
    first = errors[0] if errors else {}
    loc = ".".join(str(x) for x in first.get("loc", []) if x not in ("body", "query", "path"))
    msg = first.get("msg", "参数不合法")
    text = f"参数校验失败：{loc} {msg}".strip() if loc else f"参数校验失败：{msg}"
    return JSONResponse(status_code=422, content={"code": 422, "message": text})


# ---------- 登录失败 / 注册频率限制（进程内滑动窗口） ----------
_auth_guard_lock = threading.Lock()
_login_failures = defaultdict(deque)   # key -> 失败时间戳队列
_register_attempts = defaultdict(deque)  # ip -> 注册尝试时间戳队列


def _push_with_limit(store, key, limit, window):
    """往滑动窗口里记一次，超过上限返回 False（表示应拒绝）"""
    now = time.time()
    with _auth_guard_lock:
        q = store[key]
        while q and now - q[0] > window:
            q.popleft()
        if len(q) >= limit:
            return False
        q.append(now)
        return True


def _is_limited(store, key, limit, window):
    now = time.time()
    with _auth_guard_lock:
        q = store.get(key)
        if not q:
            return False
        while q and now - q[0] > window:
            q.popleft()
        return len(q) >= limit


def reset_auth_guards():
    """清空登录失败与注册频率计数（自动化测试用）"""
    with _auth_guard_lock:
        _login_failures.clear()
        _register_attempts.clear()


@app.get("/api/health", summary="健康检查接口")
def health_check():
    return {
        "code": 0,
        "message": "SmartCET 后端服务运行正常",
        "status": "running"
    }


@app.get("/", include_in_schema=False)
def index_redirect():
    """根路径统一跳转到登录页，前端页面由后端静态托管"""
    return RedirectResponse(url="/login.html")


@app.get("/api/word/query", summary="单词查询（调用单词智能体）")
def query_word(word: str = "approach", level: str = "CET4", user_id: int = Depends(get_current_user)):
    word = (word or "").strip()
    if not word or len(word) > 50:
        return {"code": 1, "message": "请输入 1-50 个字符的单词"}
    level = _valid_level(level)
    prompt = f"单词：{word}\n等级：{level}"
    try:
        result = coze_service.call_bot("word", prompt, user_id=str(user_id))
    except Exception as e:
        return {"code": 1, "message": f"单词查询失败：{e}"}
    return {
        "code": 0,
        "message": "调用成功",
        "data": result
    }


@app.get("/test/word", summary="测试：调用单词智能体（旧路径，保留兼容）", include_in_schema=False)
def test_word_bot(word: str = "approach", level: str = "CET4", user_id: int = Depends(get_current_user)):
    return query_word(word=word, level=level, user_id=user_id)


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


def _generate_local_questions(level: str, count: int, exclude_questions=None):
    """从本地词库随机组题（中文释义选英文单词），用于未配置出题智能体或智能体异常时的兜底"""
    exclude_questions = set(exclude_questions or [])
    if count <= 0:
        return []
    db = SessionLocal()
    try:
        pool = db.query(models.WordBank).filter_by(level=level).all()
    finally:
        db.close()
    pool = [w for w in pool if w.word and w.meaning]
    if len(pool) < 4:
        return []

    picked = random.sample(pool, min(count * 2, len(pool)))
    questions = []
    for w in picked:
        if len(questions) >= count:
            break
        if w.meaning in exclude_questions:
            continue
        distractors = [x.word for x in pool if x.word != w.word and x.meaning != w.meaning]
        if len(distractors) < 3:
            continue
        options = random.sample(distractors, 3) + [w.word]
        random.shuffle(options)
        questions.append({
            "question": str(w.meaning),
            "options": options,
            "answer": options.index(w.word)
        })
        exclude_questions.add(w.meaning)
    return questions


@app.get("/api/assessment/questions", summary="获取智能体生成的测评题目")
def get_quiz_questions(level: str = "CET4", user_id: int = Depends(get_current_user)):
    level = _valid_level(level)
    questions = []

    # 测评出题使用独立智能体 BOT_QUIZ；未配置或调用失败时使用本地词库组题
    if BOT_IDS.get("quiz"):
        prompt = f"""请为{level}四六级入学测评生成15道英语词汇选择题。
要求：每题给出一个中文释义，提供4个英文单词选项，其中1个为正确答案，其余3个为形近或近义干扰项，单词难度符合{level}水平。
严格只返回JSON，不要任何解释文字，格式如下：
{{"questions":[{{"question":"中文释义","options":["选项A","选项B","选项C","选项D"],"answer":0}}]}}
answer为正确选项下标，取值0到3。"""
        try:
            raw = coze_service.call_bot("quiz", prompt, user_id=str(user_id))
            questions = _parse_quiz_questions(raw)
        except Exception:
            questions = []

    if len(questions) < 15:
        questions.extend(_generate_local_questions(
            level, 15 - len(questions), {q["question"] for q in questions}
        ))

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
def submit_essay(req: schemas.EssaySubmitReq, user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):

    try:
        prompt = f"目标:{req.target_level}\n作文:{req.essay_content}"
        ai_result = coze_service.call_bot("essay", prompt, user_id=str(user_id))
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
        user_id=user_id,
        target_level=req.target_level,
        essay_content=req.essay_content,
        total_score=score,
        score_detail=json.dumps(item_score, ensure_ascii=False),
        error_list=json.dumps(error_list, ensure_ascii=False),
        rewrite_content=rewrite,
        suggestion=suggest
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
def submit_assessment(req: schemas.AssessmentSubmitReq, user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):

    # 写作环节：有作文内容则用作文智能体真实评分；失败回退到前端估算值
    writing_score = req.writing_score
    if req.essay_content and req.essay_content.strip():
        try:
            essay_prompt = f"目标:{req.target_level}\n作文:{req.essay_content}"
            essay_result = coze_service.call_bot("essay", essay_prompt, user_id=str(user_id))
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
        analysis_result = coze_service.call_bot("analysis", analysis_prompt, user_id=str(user_id))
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

    plan_prompt = f"""目标：{req.target_level}
每日学习时长：{req.daily_minutes}分钟
测评结果：{summary}
薄弱模块：{','.join(weak_module)}
请生成备考计划并严格只返回JSON，不要任何解释文字，格式如下：
{{"daily_task":{{"new_word_count":20,"review_word_count":10,"essay_frequency":"每周2篇"}},"plan_description":"详细计划说明"}}"""
    try:
        plan_result = coze_service.call_bot("plan", plan_prompt, user_id=str(user_id))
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

    # 测评记录与备考计划放在同一事务里写入：任一失败都不落库，避免留下孤立测评记录
    try:
        assessment = models.Assessment(
            user_id=user_id,
            vocab_accuracy=req.vocab_accuracy,
            reading_accuracy=req.vocab_accuracy,
            writing_score=writing_score,
            weak_module=json.dumps(weak_module, ensure_ascii=False),
            ability_level=ability_level
        )
        db.add(assessment)

        plan_record = db.query(models.StudyPlan).filter_by(user_id=user_id).first()
        if plan_record:
            plan_record.new_word_count = new_word_count
            plan_record.review_word_count = review_word_count
            plan_record.essay_frequency = essay_frequency
            plan_record.plan_description = plan_description
        else:
            plan_record = models.StudyPlan(
                user_id=user_id,
                new_word_count=new_word_count,
                review_word_count=review_word_count,
                essay_frequency=essay_frequency,
                plan_description=plan_description
            )
            db.add(plan_record)

        db.commit()
        db.refresh(assessment)
        db.refresh(plan_record)
    except Exception as e:
        db.rollback()
        return {"code": 1, "message": f"测评结果保存失败：{e}"}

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
def user_register(req: schemas.UserRegisterReq, request: Request, db: Session = Depends(get_db)):
    client_ip = request.client.host if request.client else "unknown"
    # 同一 IP 在统计窗口内注册次数过多则拒绝，防止批量注册
    if not _push_with_limit(_register_attempts, client_ip, REGISTER_LIMIT, REGISTER_WINDOW):
        return {"code": 1, "message": "注册过于频繁，请稍后再试"}

    exist_user = db.query(models.User).filter_by(username=req.username).first()
    if exist_user:
        return {"code": 1, "message": "用户名已被注册"}

    hashed_password = pwd_context.hash(req.password)
    new_user = models.User(
        username=req.username,
        password_hash=hashed_password,
        target_level=req.target_level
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
def user_login(req: schemas.UserLoginReq, request: Request, db: Session = Depends(get_db)):
    client_ip = request.client.host if request.client else "unknown"
    user_key = f"user:{req.username}"
    ip_key = f"ip:{client_ip}"

    # 同一用户名 / 同一 IP 连续失败次数过多时暂时锁定，防暴力破解
    if _is_limited(_login_failures, user_key, LOGIN_FAIL_LIMIT, LOGIN_FAIL_WINDOW) or \
            _is_limited(_login_failures, ip_key, LOGIN_IP_FAIL_LIMIT, LOGIN_FAIL_WINDOW):
        return {"code": 1, "message": "登录失败次数过多，请稍后再试"}

    def _login_failed():
        now = time.time()
        with _auth_guard_lock:
            for key in (user_key, ip_key):
                q = _login_failures[key]
                while q and now - q[0] > LOGIN_FAIL_WINDOW:
                    q.popleft()
                q.append(now)
        return {"code": 1, "message": "用户名或密码错误"}

    user = db.query(models.User).filter_by(username=req.username).first()
    if not user:
        return _login_failed()

    if not pwd_context.verify(req.password, user.password_hash):
        return _login_failed()

    # 登录成功：清空该用户名的失败记录（IP 维度的记录保留，仍受窗口限制）
    with _auth_guard_lock:
        _login_failures.pop(user_key, None)

    return {
        "code": 0,
        "message": "登录成功",
        "data": {
            "user_id": user.id,
            "username": user.username,
            "target_level": user.target_level,
            "token": create_token(user.id)
        }
    }


@app.get("/api/essay/list", summary="查询用户作文批改历史记录")
def get_essay_list(user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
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
def get_essay_detail(record_id: int, user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    record = db.query(models.EssayRecord).filter_by(id=record_id).first()
    # 只能查看自己的记录，防止越权读取他人作文
    if not record or record.user_id != user_id:
        return {"code": 1, "message": "记录不存在或无权访问"}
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
def get_assessment_list(user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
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
def get_current_plan(user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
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
def word_quiz(level: str = "CET4", mode: str = "new", user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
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
def word_submit(req: schemas.WordSubmitReq, user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    correct = 0
    wrong_words = []

    for ans in req.answers:
        word = (ans.word or "").strip()
        selected = (ans.selected or "").strip()
        if not word:
            continue

        record = db.query(models.WordRecord).filter_by(user_id=user_id, word=word).first()
        is_right = selected == word

        if is_right:
            correct += 1
            if record:
                record.status = 1
                if req.mode == "review":
                    record.review_count = (record.review_count or 0) + 1
            else:
                db.add(models.WordRecord(
                    user_id=user_id, word=word, status=1,
                    review_count=1 if req.mode == "review" else 0
                ))
        else:
            wrong_words.append({"word": word, "selected": selected})
            if record:
                record.status = 0
            else:
                db.add(models.WordRecord(
                    user_id=user_id, word=word, status=0, review_count=0
                ))

    db.commit()

    mastered_count = db.query(models.WordRecord).filter_by(user_id=user_id, status=1).count()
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


@app.get("/api/word/stats", summary="词库掌握统计（轻量接口，只返回数量不返回单词列表）")
def word_stats(level: str = "CET4", user_id: int = Depends(get_current_user), db: Session = Depends(get_db)):
    level = _valid_level(level)
    total = db.query(models.WordBank).filter_by(level=level).count()
    level_words = {w for (w,) in db.query(models.WordBank.word).filter_by(level=level).all()}
    mastered_words = {w for (w,) in db.query(models.WordRecord.word).filter_by(user_id=user_id, status=1).all()}
    mastered_num = sum(1 for w in level_words if w in mastered_words)
    return {
        "code": 0,
        "message": "查询成功",
        "data": {
            "level": level,
            "total": total,
            "mastered": mastered_num,
            "unmastered": total - mastered_num
        }
    }


@app.get("/api/word/library", summary="词库掌握情况：按等级列出每词掌握状态与统计（支持搜索、状态筛选、分页）")
def word_library(
    level: str = "CET4",
    page: int = Query(default=0, ge=0, description="页码，从 1 开始；不传(0)时保持兼容返回全量"),
    page_size: int = Query(default=50, ge=1, le=200, description="每页条数，仅在传 page 时生效"),
    keyword: str = Query(default="", max_length=50, description="按单词/释义模糊搜索"),
    status: str = Query(default="all", description="all / mastered / unmastered"),
    user_id: int = Depends(get_current_user),
    db: Session = Depends(get_db)
):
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

    # 搜索 + 状态筛选
    kw = (keyword or "").strip().lower()
    if status not in ("all", "mastered", "unmastered"):
        status = "all"
    filtered = words
    if kw:
        filtered = [x for x in filtered if kw in x["word"].lower() or kw in (x["meaning"] or "").lower()]
    if status == "mastered":
        filtered = [x for x in filtered if x["mastered"]]
    elif status == "unmastered":
        filtered = [x for x in filtered if not x["mastered"]]
    matched = len(filtered)

    if page >= 1:
        start = (page - 1) * page_size
        paged = filtered[start:start + page_size]
        pages = (matched + page_size - 1) // page_size if matched else 0
    else:
        # 兼容旧调用：未传 page 时返回筛选后的全量
        paged = filtered
        pages = 1 if matched else 0

    return {
        "code": 0,
        "message": "查询成功",
        "data": {
            "level": level,
            "words": paged,
            "total": total,
            "mastered": mastered_num,
            "unmastered": total - mastered_num,
            "matched": matched,
            "page": page if page >= 1 else 1,
            "page_size": page_size if page >= 1 else matched,
            "pages": pages,
            "keyword": keyword,
            "status": status
        }
    }


# 前端静态页面统一由后端托管：浏览器访问 http://127.0.0.1:8000/login.html 即可
FRONTEND_DIR = Path(__file__).resolve().parent / "frontend"
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
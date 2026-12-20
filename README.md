# SmartCET 智能四六级备考系统

一个基于 **FastAPI + 扣子(Coze) 智能体** 的英语四六级备考系统，涵盖入学测评、AI 作文批改、单词学习/复习、词库掌握统计与个性化备考计划。

## 功能特性

- **用户注册 / 登录**：密码使用 pbkdf2 加密存储；登录签发 HMAC 签名 Token，所有业务接口统一鉴权
- **入学测评**：AI 出题（未配置独立出题智能体时自动用本地词库组题）→ 自动分析薄弱项 → 生成个性化备考计划
- **作文智能批改**：AI 打分、逐句纠错、润色范文、提升建议
- **单词学习 / 复习**：内置四六级词库（共 6000+ 词，见下文），答对即标记掌握
- **词库掌握**：按等级统计掌握进度，支持关键词搜索、掌握状态筛选与分页浏览
- **单词查询**：AI 返回词义、例句、派生词
- **学习记录**：作文批改与测评历史
- **稳定与安全**：AI 调用 TTL 缓存 + 滑动窗口限流、异常友好降级、接口权限校验（防越权）、登录失败与注册频率限制、测评与计划同事务写入
- **一站式访问**：前端静态页面由 FastAPI 统一托管，浏览器直接访问后端地址即可

## 技术栈

| 层 | 技术 |
|----|------|
| 后端 | Python 3 · FastAPI · SQLAlchemy · SQLite |
| AI | 扣子(Coze) 开放平台（一中枢多专项智能体） |
| 前端 | 原生 HTML / CSS / JavaScript（静态页面，由后端托管） |

## 目录结构

```
SmartCET/
├── main.py              # FastAPI 入口，全部接口 + 前端静态托管
├── auth.py              # 登录 Token 签发与校验（解锁接口鉴权）
├── models.py            # SQLAlchemy 数据模型
├── schemas.py           # Pydantic 请求体校验
├── database.py          # 数据库连接与会话
├── config.py            # 配置（从 .env 读取）
├── seed.py              # 四六级词库种子（增量灌入）
├── data/
│   └── word_bank.json   # 扩展词库（CET4 3976 + CET6 1927 词，补充 seed.py 内置词条）
├── services/
│   └── coze_service.py  # 扣子智能体调用封装（含缓存与限流）
├── frontend/            # 静态前端页面
│   ├── login.html       # 登录 / 注册
│   ├── index.html       # 首页（备考计划 + 功能入口）
│   ├── assessment.html  # 入学测评
│   ├── essay.html       # 作文批改
│   ├── study.html       # 单词学习
│   ├── review.html      # 单词复习
│   ├── quiz.js          # 学习 / 复习共用答题逻辑
│   ├── library.html     # 词库掌握
│   ├── history.html     # 学习记录
│   ├── word.html        # 单词查询
│   ├── common.css       # 全局统一样式
│   └── common.js        # 公共脚本（同源地址、转义、authFetch 等）
├── tests/               # pytest 自动化单元测试
├── .env                 # 环境变量（密钥，勿提交）
├── .env.example         # 环境变量示例
├── requirements.txt     # Python 依赖
├── requirements-dev.txt # 测试依赖
└── start.bat            # Windows 一键启动脚本
```

## 快速开始

### 1. 环境准备

- 需要 **Python 3.9 及以上**（建议 3.11+；本项目在 3.13 验证通过）
- 可选：建议在虚拟环境里安装，避免污染全局环境

### 2. 安装依赖

在项目根目录执行：

```bash
pip install -r requirements.txt
```

如果提示 `pip` 不是命令，换下面任意一种：

```bash
python -m pip install -r requirements.txt
# 或（Windows 部分环境）
py -m pip install -r requirements.txt
```

依赖清单：`fastapi`、`uvicorn`、`sqlalchemy`、`pydantic`、`passlib`、`requests`。

### 3. 配置环境变量

在项目根目录**新建 `.env` 文件**（如果还没有），可参考 `.env.example`：

```bash
# 扣子开放平台 Personal Access Token（AI 功能需要）
COZE_PAT=pat_你的令牌

# 登录 Token 签名密钥（不填则使用默认开发密钥；公网部署请务必改成随机字符串）
SECRET_KEY=请改成你自己的随机密钥

# 可选：测评出题独立智能体的 Bot ID；不填则自动使用本地词库组题
BOT_QUIZ=
```

> 各智能体的 Bot ID 已写在 `config.py` 里，一般无需修改。
>
> 提示：登录/注册、单词学习、词库统计等**本地功能不依赖 AI**；没有 PAT 时，只有 AI 相关接口不可用（测评题目会自动回退到本地词库）。

### 4. 启动后端

```bash
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

> Windows 下也可以直接双击 `start.bat`，会自动启动后端并打开浏览器登录页。

### 5. 打开前端

前端页面已由后端统一托管，浏览器访问：

```
http://127.0.0.1:8000/
```

会自动跳转到登录页（`http://127.0.0.1:8000/login.html`）。首次启动会自动把内置词库（6000+ 词）增量灌入数据库。

## 词库说明

- `seed.py` 内置 100（CET4）+ 96（CET6）个精选词条；
- `data/word_bank.json` 收录扩展词库：**CET4 3976 词、CET6 1927 词**（两等级不重复，同一单词只归属一个等级，与 `WordBank.word` 唯一约束一致），合计 **6099 词**；
- 词条来源：开源词典 ECDICT 的 `cet4 / cet6` 考纲标签词 + qwerty-learner 四六级词表；音标统一为 `/.../` 格式，释义为中文并带词性；
- 采用**增量灌入**：已有数据库再次启动时只补新增词条，不会重复插入或覆盖已有数据。

## 鉴权说明

- 登录成功返回 `token`，前端保存在 `localStorage.userInfo.token` 中；
- 所有业务接口需在请求头携带：`Authorization: Bearer <token>`；
- 当前用户身份统一由 Token 解析得到，接口不再接收客户端传入的 `user_id`，作文详情等接口会校验记录归属，防止越权访问他人数据；
- 未携带 Token 或 Token 过期时返回 HTTP 401：`{"code": 401, "message": "..."}`。

## 主要接口

| 方法 | 路径 | 鉴权 | 说明 |
|------|------|------|------|
| GET  | `/api/health` | 否 | 健康检查 |
| GET  | `/` | 否 | 跳转到 `/login.html` |
| POST | `/api/user/register` | 否 | 用户注册 |
| POST | `/api/user/login` | 否 | 用户登录（返回 token） |
| GET  | `/api/assessment/questions` | 是 | 获取测评题目（独立 quiz 智能体，未配置时本地组题） |
| POST | `/api/assessment/submit` | 是 | 提交测评并生成计划 |
| POST | `/api/essay/submit` | 是 | 提交作文批改 |
| GET  | `/api/essay/list` | 是 | 作文历史（当前用户） |
| GET  | `/api/essay/detail` | 是 | 作文详情（仅本人） |
| GET  | `/api/assessment/list` | 是 | 测评历史（当前用户） |
| GET  | `/api/plan/current` | 是 | 当前备考计划（当前用户） |
| GET  | `/api/word/quiz` | 是 | 单词组卷 |
| POST | `/api/word/submit` | 是 | 提交单词结果 |
| GET  | `/api/word/library` | 是 | 词库掌握情况（支持 `page`、`page_size`、`keyword`、`status`，不传 `page` 返回全量） |
| GET  | `/api/word/stats` | 是 | 词库掌握统计（轻量接口，首页用） |
| GET  | `/api/word/query` | 是 | 单词查询（AI；旧路径 `/test/word` 保留兼容） |

## 自动化测试

```bash
pip install -r requirements-dev.txt
pytest -v
```

测试使用独立的临时 SQLite 数据库（通过环境变量 `SMARTCET_DB_PATH` 指定），不会影响本地 `smartcet.db`；所有 AI 调用均通过 mock 隔离，无需真实 PAT 即可运行。

## 注意事项

- `.env` 中的 `COZE_PAT`、`SECRET_KEY` 是敏感信息，**切勿提交到公开仓库**（`.gitignore` 已忽略）。
- 前端页面需通过后端地址访问（`http://127.0.0.1:8000/login.html`），不要直接双击 HTML 文件打开（`file://` 方式）。
- AI 相关接口有进程内限流（默认同一用户每分钟 20 次）与结果缓存（单词查询 24 小时、出题 10 分钟），可通过环境变量调整。
- 登录 / 注册保护（进程内滑动窗口）：同一用户名 5 分钟内失败 5 次、同一 IP 5 分钟内失败 20 次将暂时拒绝登录；同一 IP 10 分钟内最多注册 10 次。均可通过 `.env` 中的 `LOGIN_FAIL_LIMIT`、`LOGIN_IP_FAIL_LIMIT`、`LOGIN_FAIL_WINDOW`、`REGISTER_LIMIT`、`REGISTER_WINDOW` 调整。
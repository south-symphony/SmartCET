# SmartCET 智能四六级备考系统

一个基于 **FastAPI + 扣子(Coze) 智能体** 的英语四六级备考系统，涵盖入学测评、AI 作文批改、单词学习/复习、词库掌握统计与个性化备考计划。

## 功能特性

- **用户注册 / 登录**：密码使用 pbkdf2 加密存储
- **入学测评**：AI 生成词汇题 → 自动分析薄弱项 → 生成个性化备考计划
- **作文智能批改**：AI 打分、逐句纠错、润色范文、提升建议
- **单词学习 / 复习**：内置四六级词库，答对即标记掌握
- **词库掌握**：按等级统计掌握进度
- **单词查询**：AI 返回词义、例句、派生词
- **学习记录**：作文批改与测评历史

## 技术栈

| 层 | 技术 |
|----|------|
| 后端 | Python 3 · FastAPI · SQLAlchemy · SQLite |
| AI | 扣子(Coze) 开放平台（一中枢多专项智能体） |
| 前端 | 原生 HTML / CSS / JavaScript（静态页面） |

## 目录结构

```
SmartCET/
├── main.py              # FastAPI 入口，全部接口
├── models.py            # SQLAlchemy 数据模型
├── schemas.py           # Pydantic 请求体校验
├── database.py          # 数据库连接与会话
├── config.py            # 配置（从 .env 读取）
├── seed.py              # 四六级词库种子
├── services/
│   └── coze_service.py  # 扣子智能体调用封装
├── frontend/            # 静态前端页面
│   ├── login.html       # 登录 / 注册
│   ├── index.html       # 首页（备考计划 + 功能入口）
│   ├── assessment.html  # 入学测评
│   ├── essay.html       # 作文批改
│   ├── study.html       # 单词学习
│   ├── review.html      # 单词复习
│   ├── library.html     # 词库掌握
│   ├── history.html     # 学习记录
│   ├── word.html        # 单词查询
│   └── common.css       # 全局统一样式
├── .env                 # 环境变量（密钥，勿提交）
├── requirements.txt     # Python 依赖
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

### 3. 配置密钥（Coze PAT）

AI 功能（作文批改、测评分析、备考计划、单词查询等）需要调用扣子智能体，因此要配置一个 Personal Access Token：

1. 登录 **扣子开放平台**（coze.cn）；
2. 在「Personal Access Token / API 密钥」里**新建一个令牌**，复制 `pat_` 开头的那串字符；
3. 在项目根目录**新建 `.env` 文件**（如果还没有），写入：

```bash
COZE_PAT=pat_你的令牌
```

> 各智能体的 Bot ID 已写在 `config.py` 里，一般无需修改。
>
> 提示：登录/注册、单词学习、词库统计等**本地功能不依赖 AI**；没有 PAT 时，只有 AI 相关接口不可用（测评题目会自动回退到本地题库）。

### 4. 启动后端

```bash
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

> Windows 下也可以直接双击 `start.bat`，会自动启动后端并打开前端登录页。

### 5. 打开前端

浏览器打开 `frontend/login.html`，注册账号后登录即可使用。

## 主要接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET  | `/` | 健康检查 |
| POST | `/api/user/register` | 用户注册 |
| POST | `/api/user/login` | 用户登录 |
| GET  | `/api/assessment/questions` | 获取测评题目 |
| POST | `/api/assessment/submit` | 提交测评并生成计划 |
| POST | `/api/essay/submit` | 提交作文批改 |
| GET  | `/api/essay/list` | 作文历史 |
| GET  | `/api/essay/detail` | 作文详情 |
| GET  | `/api/assessment/list` | 测评历史 |
| GET  | `/api/plan/current` | 当前备考计划 |
| GET  | `/api/word/quiz` | 单词组卷 |
| POST | `/api/word/submit` | 提交单词结果 |
| GET  | `/api/word/library` | 词库掌握情况 |

## 注意事项

- `.env` 中的 `COZE_PAT` 是敏感信息，**切勿提交到公开仓库**（`.gitignore` 已忽略）。
- 前端为静态页面，需保持后端（端口 8000）运行，否则会提示「网络错误」。

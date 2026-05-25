# Unified Test Platform — CLAUDE.md

## Project Overview
企业级接口 & UI 自动化测试平台，支持 YAML 驱动用例、数据驱动、混合编排（API + UI 步骤）、多项目隔离、CI/CD 预留。

## Quick Start (after P0)
```bash
# Start MySQL
docker compose up -d mysql

# Backend
cd backend && poetry install && poetry run alembic upgrade head
poetry run uvicorn app.main:app --reload          # :8000

# Frontend
cd frontend && npm install && npm run dev         # :5173

# CLI
cd backend && poetry run pscli run case samples/health_check.yaml
```

## Tech Stack
- **Backend:** Python 3.12, FastAPI 0.128.5, SQLAlchemy 2.0.49 (async), MySQL 8.0 (aiomysql), Alembic 1.18.4
- **Frontend:** React 18.3.1, Vite 6.1, Ant Design 5.22, Zustand 4.5, react-intl 6.8
- **Testing:** pytest + pytest-asyncio (SQLite in-memory for tests)
- **CLI:** Typer 0.15.0
- **Package:** Poetry (backend), npm (frontend)

## Architecture (Key Decisions)
1. **Modular Monolith** — 初期单进程，后期 executor 可拆为 Celery Worker
2. **Executor 三层隔离** — `executor/common/` (共用) + `executor/api/` (HTTP) + `executor/ui/` (Playwright)
3. **纯 API 计划不加载 Playwright，纯 UI 计划不加载 httpx**
4. **Namespace isolation** — `/{project_id}/api/v1/*` + `get_project_member` 依赖注入
5. **统一响应** — `{"code": 0, "data": T, "message": "success"}`
6. **前端主题** — 石墨黑 #1A1A2E 侧边栏 + 紫蓝 #6C5CE7 主色调
7. **PO 管理** — 纯 Git + IDE 编辑，importlib 动态加载，不存 DB
8. **MySQL 一步到位** — 不用 SQLite 过渡
9. **TDD 全流程** — 先写测试 → 确认失败 → 实现 → 确认通过
10 **平台语言默认中文**
11 **积极调用superpowers skill（开发流程）和front design skill（页面UI设计）进行开发**

# 编码强制红线（违反必须重构）
1. 禁止写一次性、不可复用的零散测试代码
2. 所有接口请求统一继承BaseAPI，UI操作统一继承BasePage
3. 绝对禁止硬编码域名、账号、密钥、接口路径
4. 测试用例必须独立，不能依赖上一条用例执行结果
5. 新增功能先设计结构，再写代码，不边写边凑逻辑
6. 代码必须兼容后续安全测试模块扩展，不写死架构
7. 方法长度控制在50行内，类职责单一

## Key Files
| File | Purpose |
|------|---------|
| `docs/superpowers/specs/2026-05-22-unified-test-platform-design.md` | 概要设计文档 |
| `docs/superpowers/plans/2026-05-22-p0-implementation-plan.md` | P0 详细实施计划 |
| `backend/pyproject.toml` | Python 依赖 |
| `backend/app/core/config.py` | 全局配置 (pydantic-settings, UTP_ env prefix) |
| `backend/app/core/db.py` | async engine + session factory |
| `backend/app/core/security.py` | bcrypt + JWT |
| `backend/app/core/permissions.py` | get_project_member / require_editor / require_owner |
| `backend/app/executor/common/` | 执行引擎共用层 |
| `docker-compose.yml` | MySQL 8.0 服务 |

## Development Workflow
1. Each Task = TDD: write test → run (fail) → implement → run (pass) → commit
2. Tests use SQLite in-memory (aiosqlite), production uses MySQL 8.0
3. Ruff for linting, Mypy for type checking (strict mode)
4. `ruff check . && mypy app/ && pytest tests/ -v` before each commit

## Quality Gate (Commit Pipeline)

编码前 → 编码中 → 提交前 → Code Review → 合并前，六阶段质量门禁。

### 阶段 1: 需求设计
| 工具 | 目的 |
|------|------|
| `superpowers:brainstorming` | 方案对比、需求澄清 |
| `mattpocock:to-prd` | 生成结构化 PRD |
| `mattpocock:to-issues` | 拆分为独立 Issue |

### 阶段 2: 编码前
| 工具 | 目的 |
|------|------|
| `mattpocock:tdd` | 先写测试再实现 |
| `python-best-practices` | FastAPI/SQLAlchemy 编码规范 |
| `karpathy-guidelines` | 避免过度设计 |

### 阶段 3: 编码中 (VS Code 实时)
- **Ruff**: 保存时自动格式化和修复 (`.vscode/settings.json`)
- **SonarLint**: 代码异味、安全热点实时提示
- **Mypy**: 类型错误实时显示

### 阶段 4: 提交前（强制通过，有一条失败不得提交）
```bash
cd backend
poetry run ruff check .            # 0 errors (enhanced rules: E/F/I/N/W/UP/B/C4/SIM/S/C90/PERF/PL/TRY)
poetry run mypy app/ tests/        # 0 errors (strict mode)
poetry run pytest tests/ -v        # all pass

cd frontend
npx tsc --noEmit                   # 0 errors
npx vitest run                     # all pass
```

### 阶段 5: Code Review
| 工具 | 目的 |
|------|------|
| `mattpocock:grill-me` | 设计决策审查 |
| `mattpocock:improve-codebase-architecture` | 架构一致性 |
| `mattpocock:diagnose` | Bug 根因分析 |
| `superpowers:requesting-code-review` | 正式 Code Review |

### 阶段 6: 合并前
| 工具 | 目的 |
|------|------|
| `superpowers:verification-before-completion` | 确认所有验证通过 |
| `browser-qa` | Playwright E2E 浏览器验证 |
| `simplify` | 代码复用和质量复查 |

### Ruff 规则说明 (pyproject.toml)
- **E/F/I**: 基础格式 + pyflakes + isort
- **N**: PEP8 命名规范
- **UP**: 现代 Python 语法
- **B**: flake8-bugbear 常见 bug
- **C4**: 列表推导优化
- **SIM**: 代码简化
- **S**: 安全检查 (bandit)
- **C90**: 圈复杂度 (max=10)
- **PERF**: 性能优化
- **PL/TRY/RET/RSE**: Pylint + 异常 + 返回语句

## Context Window Management
- Full design doc: `docs/superpowers/specs/2026-05-22-unified-test-platform-design.md`
- Full P0 plan: `docs/superpowers/plans/2026-05-22-p0-implementation-plan.md`
- When context is tight, reference these files instead of keeping all details in conversation
- Every Task in the plan is self-contained — a subagent can execute it with just the task description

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

## Context Window Management
- Full design doc: `docs/superpowers/specs/2026-05-22-unified-test-platform-design.md`
- Full P0 plan: `docs/superpowers/plans/2026-05-22-p0-implementation-plan.md`
- When context is tight, reference these files instead of keeping all details in conversation
- Every Task in the plan is self-contained — a subagent can execute it with just the task description

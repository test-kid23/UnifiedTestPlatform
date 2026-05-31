# Unified Test Platform — CLAUDE.md

## Project Overview
企业级接口 & UI 自动化测试平台，支持 YAML 驱动用例、数据驱动、混合编排（API + UI 步骤）、多项目隔离、CI/CD 预留。

## Quick Start
```bash
docker compose up -d mysql                              # Start MySQL
cd backend && poetry install && poetry run playwright install chromium && poetry run alembic upgrade head
# Windows UI execution: omit --reload (event loop incompatibility with Playwright subprocess)
poetry run uvicorn app.main:app --reload                # :8000
cd frontend && npm install && npm run dev               # :5173
cd backend && poetry run pscli run case samples/health_check.yaml
```

## Tech Stack
- **Backend:** Python 3.12, FastAPI 0.128.5, SQLAlchemy 2.0.49 (async), MySQL 8.0 (aiomysql), Alembic 1.18.4
- **Frontend:** React 18.3.1, Vite 6.1, Ant Design 5.22, Zustand 4.5, react-intl 6.8
- **Testing:** pytest + pytest-asyncio (SQLite in-memory), vitest
- **CLI:** Typer 0.15.0 | **Package:** Poetry (backend), npm (frontend)

## Architecture (Key Decisions)
1. **Modular Monolith** — 初期单进程，后期 executor 可拆为 Celery Worker
2. **Executor 三层隔离** — `executor/common/` (共用) + `executor/api/` (HTTP) + `executor/ui/` (Playwright)
3. **纯 API 计划不加载 Playwright，纯 UI 计划不加载 httpx**
4. **Namespace isolation** — `/{project_id}/api/v1/*` + `get_project_member` 依赖注入
5. **统一响应** — `{"code": 0, "data": T, "message": "success"}`
6. **前端主题** — 石墨黑 #1A1A2E 侧边栏 + 紫蓝 #6C5CE7 主色调
7. **PO 管理** — 纯 Git + IDE 编辑，importlib 动态加载，不存 DB
8. **TDD 全流程** — 先写测试 → 确认失败 → 实现 → 确认通过
9. **平台语言默认中文**
10. **积极调用 superpowers skill 和 front-design skill 进行开发**

## 编码强制红线（违反必须重构）
1. 禁止写一次性、不可复用的零散测试代码
2. 所有接口请求统一继承 BaseAPI，UI 操作统一继承 BasePage
3. 绝对禁止硬编码域名、账号、密钥、接口路径
4. 测试用例必须独立，不能依赖上一条用例执行结果
5. 新增功能先设计结构，再写代码，不边写边凑逻辑
6. 代码必须兼容后续安全测试模块扩展，不写死架构
7. 方法长度控制在 50 行内，类职责单一

## Key Files
| File | Purpose |
|------|---------|
| `docs/superpowers/specs/2026-05-22-unified-test-platform-design.md` | 概要设计文档 |
| `docs/superpowers/plans/2026-05-22-p0-implementation-plan.md` | P0 详细实施计划 |
| `docs/superpowers/quality-gate.md` | 七阶段质量门禁详细清单、Bug 修复流程、Subagent 协作规范 |
| `backend/app/core/config.py` | 全局配置 (pydantic-settings, UTP_ env prefix) |
| `backend/app/core/db.py` | async engine + session factory |
| `backend/app/core/security.py` | bcrypt + JWT |
| `backend/app/core/permissions.py` | get_project_member / require_editor / require_owner |
| `backend/app/executor/common/` | 执行引擎共用层 |

## Development Workflow

### 核心原则
1. **TDD 铁律**: 先写测试 → 确认失败 → 最小实现 → 确认通过 → 重构
2. **验证铁律**: 声称完成前必须运行验证命令并看到通过输出
3. **Subagent 双审铁律**: 规格审查 + 代码质量审查，全部通过才能标记完成
4. **前端验证铁律**: 任何前端改动必须在浏览器中实际验证
5. **Bug 修复铁律**: 先复现 → 写失败测试 → 修代码 → 测试通过 → 验证原始场景

### 七阶段质量门禁 → 详见 `@docs/superpowers/quality-gate.md`

| 阶段 | 摘要 |
|------|------|
| 0: 需求设计 | Plan Mode → brainstorm → to-prd → to-issues |
| 1: 编码前 | 设计审查清单（模块关系、多用户安全、鉴权、迁移核对） |
| 2: 编码中 | Ruff + SonarLint + Mypy 实时检查 |
| 3: 提交前 | `ruff check` + `mypy` + `pytest` / `tsc --noEmit` + `vitest run` 全部通过 |
| 4: 集成测试 | 跨模块改动必须实际运行验证（executor/API/前端/DB） |
| 5: Code Review | Subagent 双审：规格审查 → 代码质量审查 |
| 6: 合并前 | 浏览器验证 + Swagger 冒烟 + 权限控制验证 |
| 7: 合并后 | 全量回归测试 |

### 提交前强制命令
```bash
# 后端: ruff check . && mypy app/ tests/ && pytest tests/ -v
# 前端: tsc --noEmit && vitest run
```

### 用户首选流程
需求 → brainstorm/to-prd → TDD 编码 → ruff+mypy+pytest 门禁 → grill-me Code Review → verify 浏览器验证

## Ruff 规则 (pyproject.toml)
E/F/I/N/UP/B/C4/SIM/S/C90/PERF/PL/TRY/RET/RSE — 基础格式 + 安全检查 + 圈复杂度(max=10) + 性能

## Context Window Management
- 详细文档: `docs/superpowers/specs/` (设计) + `docs/superpowers/plans/` (计划) + `docs/superpowers/quality-gate.md` (门禁)
- Context 紧张时引用文件而非保留全部细节
- 每个 Task 自包含 — subagent 只需 Task 描述即可执行

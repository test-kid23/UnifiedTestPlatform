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

## Development Workflow (强制执行)

### 核心原则

1. **TDD 铁律**: 无失败测试 → 不写生产代码。先写测试 → 确认失败 → 最小实现 → 确认通过 → 重构
2. **验证铁律** (来自 `superpowers:verification-before-completion`): 声称完成前必须运行验证命令并看到通过输出。禁止"应该可以了"、"看起来没问题"
3. **Subagent 双审铁律** (来自 `superpowers:subagent-driven-development`): 每个 subagent 产出的代码必须经过 **规格审查** (spec review) + **代码质量审查** (code quality review) 两阶段，全部通过才能标记完成
4. **前端验证铁律**: 任何前端改动必须在浏览器中实际验证，禁止仅凭 `tsc --noEmit` / `npm run build` 通过就声称完成
5. **Bug 修复铁律**: 禁止无根因分析的修复。修 Bug → 先复现 → 写失败测试 → 修代码 → 测试通过 → 验证原始场景

---

## Quality Gate (七阶段强制门禁)

### 阶段 0: 需求设计 (Plan Mode)

涉及多文件/新功能/架构决策时，**必须先进入 Plan Mode** 获得用户批准再写代码。

| 步骤 | 工具 | 产出 |
|------|------|------|
| 方案对比 | `superpowers:brainstorming` | 设计决策记录 |
| PRD 生成 | `mattpocock:to-prd` | 结构化需求文档 |
| 任务拆分 | `mattpocock:to-issues` | 独立可执行的任务列表 |

**禁止行为**: 无计划直接开始编码、边写边设计

### 阶段 1: 编码前 — 设计审查清单

在写第一行代码前，必须能回答以下问题：
- [ ] 这个改动涉及哪些模块？它们之间的调用关系是什么？
- [ ] 如果是多用户场景，是否存在共享状态风险？（检查模块级变量、全局单例）
- [ ] 新增的 API 端点是否需要鉴权？WebSocket 端点是否验证了 token？
- [ ] 是否会影响数据库 schema？迁移脚本是 autogenerate 还是手写？**autogenerate 输出必须人工核对**
- [ ] 是否涉及跨 subagent 的模块边界？（engine ↔ step_runner ↔ browser_pool 等）

### 阶段 2: 编码中 (VS Code 实时)

- **Ruff**: 保存时自动格式化和修复 (`.vscode/settings.json`)
- **SonarLint**: 代码异味、安全热点实时提示
- **Mypy**: 类型错误实时显示

### 阶段 3: 提交前 — 强制通过（有一条失败 = 不得提交）

```bash
# 后端
cd backend
poetry run ruff check .            # 0 errors
poetry run mypy app/ tests/        # 0 errors (strict mode)
poetry run pytest tests/ -v        # all pass

# 前端
cd frontend
npx tsc --noEmit                   # 0 errors
npx vitest run                     # all pass
```

**额外检查清单（提交前逐项确认）：**

- [ ] **安全自查**:
  - 每个新 API 端点都有对应的权限依赖注入（`get_project_member` / `require_editor` / `require_owner`）
  - WebSocket 端点是否有鉴权？
  - 是否有硬编码的密钥/密码/域名？（grep `password\|secret\|localhost`）
  - JWT secret key 是否使用了默认占位符？
- [ ] **数据库自查**:
  - 迁移脚本是否经过人工核对？（`git diff --cached` 查看 alembic versions）
  - 是否有 `drop_index` / `drop_table` 等损害性操作？
  - 新增字段是否有对应的索引？
- [ ] **API 一致性自查**:
  - 前端是否使用统一的 axios client（`@/api/client`）而非原生 `fetch()`？
  - 响应格式是否统一 `{code: 0, data: T, message: "success"}`？
- [ ] **测试覆盖自查**:
  - 新增代码是否至少有一个集成/单元测试？
  - 是否覆盖了边界条件（空值、超时、并发）？
  - Bug 修复是否有回归测试？

### 阶段 4: 集成测试 (新增 — 针对 P0/P1 级别跨模块改动)

当改动涉及以下情况时，**必须**运行集成验证：

| 改动类型 | 验证方式 |
|----------|---------|
| 新增/修改 executor 模块 | `poetry run pscli run case samples/health_check.yaml` 实际 HTTP 请求通过 |
| 新增/修改 recording 模块 | 浏览器打开录制页 → 启动录制 → 操作网页 → 验证步骤推送 |
| 新增/修改 API 路由 | `curl` 或 Swagger UI 实际调用验证 |
| 新增/修改前端页面 | 浏览器实际操作验证（见阶段 6） |
| 修改数据库模型 | `alembic upgrade head` 成功 + 新字段可读写 |

### 阶段 5: Code Review (Subagent 双阶段审查)

每个 subagent 产出的代码必须经过：

**第一轮 — 规格审查 (Spec Review):**
- 代码是否实现了任务描述的所有要求？
- 是否有超出规格的多余实现？
- 是否有遗漏的边界条件？

**第二轮 — 代码质量审查 (Code Quality Review):**
- 是否存在 `superpowers:systematic-debugging` 中的反模式？（全局状态、未启动的资源、循环依赖）
- 是否存在安全漏洞？（未鉴权的端点、硬编码密钥、SQL 注入）
- 是否与现有架构一致？（服务层不抛 HTTPException、前端统一使用 axios client）
- 方法长度是否在 50 行内？类职责是否单一？

**两轮审查必须全部通过才能标记任务完成。**

### 阶段 6: 合并前 — 浏览器验证 + 手动冒烟

**前端变更强制浏览器验证（来自 memory: `feedback_frontend_verification.md`）：**

```
1. 启动后端: cd backend && poetry run uvicorn app.main:app --reload
2. 启动前端: cd frontend && npm run dev
3. 浏览器打开 http://localhost:5173
4. 逐页验证修改的功能：
   - 正常流程（happy path）
   - 错误状态（空数据、网络错误）
   - 边界情况（空输入、超长输入、分页边界）
5. 打开浏览器 DevTools Console，确认无红色报错
```

**后端变更手动冒烟：**
- Swagger UI (`/api/docs`) 中验证新增/修改的端点
- 验证不同角色的权限控制（非成员 403、Viewer 不可编辑）

### 阶段 7: 合并后 — 全量回归

```bash
cd backend && poetry run pytest tests/ -v    # 确认 0 failures
cd frontend && npx vitest run                # 确认 0 failures
```

---

## Bug 修复流程 (Systematic Debugging)

使用 `diagnose` 或 `superpowers:systematic-debugging` 技能，6 个阶段强制执行：

| 阶段 | 行动 | 禁止 |
|------|------|------|
| **1. 构建反馈循环** | 创建可复现的测试用例（curl/浏览器/CLI） | 跳过往复现直接改代码 |
| **2. 复现** | 运行反馈循环，亲眼看到 Bug | 凭猜测修 Bug |
| **3. 假设** | 列出 3-5 个可证伪的假设，按可能性排序 | 只有一个假设就动手 |
| **4. 探针** | 每次只改变一个变量，验证/排除假设 | 一次改多处 |
| **5. 修复** | 先写回归测试 → 确认失败 → 最小修复 → 确认通过 | 修复同时重构 |
| **6. 清理** | 移除调试代码、确认原始复现不再出现 | 留下调试日志 |

**3 次修复失败 = 质疑架构，不算继续改。**

---

## Subagent 协作规范

### Subagent Prompt 必须包含的上下文：

1. **相关模块的调用链**（例如："engine.py 创建 BrowserPool → step_runner.py 通过 ui_executor 使用"）
2. **安全要求**（是否需要鉴权、权限级别）
3. **需要修改的测试文件**（不只是源代码）
4. **集成验证步骤**（完成任务后如何验证）

### Subagent 完成后的验收：

1. 检查 git diff 确认改动范围
2. 检查迁移脚本内容（如有）
3. 运行 `ruff check` + `mypy` + `pytest`
4. 如果有前端改动，在浏览器中验证
5. **绝不信任 subagent 的"已完成"报告，必须独立验证**

---

## Ruff 规则说明 (pyproject.toml)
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

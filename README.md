# 统一测试平台 (Unified Test Platform)

企业级接口 & UI 自动化测试平台。YAML 驱动用例、API + UI 混合编排、四层变量作用域、计划级 Token 共享、多项目隔离、Allure 报告、中英双语。

> 🎨 **交互式文档**: [README.html](README.html) — 完整功能展示 + 快速上手 + 代码示例

## 快速开始

### 前置条件

- Python 3.12+ · Poetry 1.8+ · Node.js 20+ · Docker

### 一键启动（Docker）

```bash
docker compose up -d
```

### 开发模式

```bash
# 1. 启动 MySQL
docker compose up -d mysql

# 2. 安装后端依赖
cd backend
cp .env.example .env        # 首次需要创建 .env（已内置开发环境默认值）
poetry install

# 3. 安装 Playwright 浏览器（录制/UI 执行依赖）
poetry run playwright install chromium

# 4. 数据库迁移
poetry run alembic upgrade head

# 5. 启动后端
poetry run uvicorn app.main:app --reload --port 8000

# 6. 启动前端（另一个终端）
cd frontend && npm install && npm run dev
```

访问 http://localhost:5173 即可使用。

> **注意**：`.env` 中的 `UTP_JWT_SECRET_KEY` 必须设置且不能使用默认值 `change-me-in-production`，否则后端启动会报错。开发环境可使用任意字符串，生产环境请生成随机密钥。

> **Windows 用户注意**：如果执行 UI 用例时报 `NotImplementedError`（Playwright 子进程创建失败），请去掉 `--reload` 参数启动：
> ```bash
> poetry run uvicorn app.main:app --port 8000
> ```
> 这是因为 uvicorn 的 reloader 在 Windows 上可能使用不支持子进程的事件循环，与 Playwright 冲突。

### CLI

```bash
cd backend && poetry run pscli run case samples/health_check.yaml
```

## 技术栈

Python 3.12 · FastAPI · MySQL 8.0 · SQLAlchemy 2.0 (async) · Alembic · httpx · Playwright · React 18 · TypeScript · Vite 6 · Ant Design 5 · Zustand · react-intl · structlog · Typer · Allure · Docker

## 核心功能

| 模块 | 关键特性 |
|------|----------|
| **变量系统** | 四层作用域 (step > case > plan > env)、AES-256 加密、计划级 Token 共享 |
| **用例管理** | API/UI/混合类型、YAML 在线编辑器、版本历史、数据驱动 |
| **计划执行** | Cron 定时、前置用例、失败重试、实时事件流 |
| **报告** | Allure 报告 + 在线预览、仪表盘、截图自动附加 |
| **安全** | JWT httpOnly Cookie、项目级 RBAC、SQL 注入防护、审计日志 |
| **CLI** | pscli run case/suite/plan + OpenAPI 生成 |
| **录制** | Playwright 在线录制 + WebSocket 实时推送 |

## 项目结构

```
UnifiedTestPlatform/
├── backend/app/
│   ├── api/          # 14 个路由模块 (认证/用例/计划/执行/报告/录制...)
│   ├── executor/     # 核心执行引擎 (common/api/ui/db)
│   ├── models/       # 13 个 ORM 模型
│   ├── services/     # 10 个业务服务
│   └── tests/        # 168 tests
├── frontend/src/
│   ├── pages/        # 13 个页面组件
│   └── components/   # AppLayout / YamlEditor / StepList
└── docs/             # 设计文档 / 审查报告
```

## 开发

```bash
# 测试
cd backend && poetry run pytest tests/ -v
cd frontend && npx vitest run

# 代码质量
cd backend && poetry run ruff check . && poetry run mypy app/ tests/
cd frontend && npx tsc --noEmit

# 数据库迁移
cd backend && poetry run alembic revision --autogenerate -m "描述"
poetry run alembic upgrade head
```

## 文档

- [README.html](README.html) — 交互式项目文档
- [环境变量 & Token 共享指南](docs/env_variables_guide.md)
- [DB 步骤使用文档](docs/db_step_usage.md)
- [架构审查报告](docs/UTP_审查报告.md)
- [分步优化实施方案](docs/UTP_优化实施方案.md)

---

> 项目进度: ~80% | 分支: `dev`

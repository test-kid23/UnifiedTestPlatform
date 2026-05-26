# 统一测试平台 (Unified Test Platform)

企业级接口 & UI 自动化测试平台。支持 YAML 驱动用例、混合编排（API + UI 步骤）、多项目隔离、Cron 定时执行、Allure 报告、操作审计、中英双语。

## 技术栈

| 层次 | 选型 |
|------|------|
| 后端框架 | Python 3.12 + FastAPI 0.128 |
| 数据库 | MySQL 8.0 (开发/生产) + SQLite (测试) |
| ORM | SQLAlchemy 2.0 (async) + Alembic |
| 接口执行 | httpx 0.28 (AsyncClient, HTTP/2) |
| UI 执行 | Playwright 1.59 (Python async API) |
| 前端 | React 18 + TypeScript + Vite 6 + Ant Design 5 |
| 状态管理 | Zustand 4 |
| 国际化 | react-intl 6 (中/英) |
| 结构化日志 | structlog 24 |
| CLI | Typer 0.15 |
| 报告 | Allure 2 (自定义写入器 + HTML 生成) |
| 依赖管理 | Poetry + npm |

## 快速开始

### 环境要求

- Python 3.12+
- Node.js 18+
- Docker Desktop
- Poetry (`pip install poetry`)

### 1. 一键启动 (Docker)

```bash
docker compose up -d
```

访问 http://localhost 打开平台，http://localhost:8000/api/docs 查看 API 文档。

### 2. 开发模式

```bash
# MySQL
docker compose up -d mysql

# 后端
cd backend
poetry install
poetry run alembic upgrade head
poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 前端
cd frontend
npm install
npm run dev
```

### 3. CLI

```bash
cd backend
poetry run pscli run case samples/health_check.yaml          # 执行单个用例
poetry run pscli run suite cases/api/smoke/ --env staging    # 执行用例目录
poetry run pscli run plan plans/nightly.yaml -e prod -v      # 执行计划文件
poetry run pscli generate openapi https://example.com/openapi.json  # 从 OpenAPI 生成用例
```

## 项目结构

```
UnifiedTestPlatform/
├── backend/
│   ├── app/
│   │   ├── api/              # 14 个路由模块
│   │   │   ├── auth.py          # 登录/注册 (httpOnly Cookie)
│   │   │   ├── audit_logs.py    # 操作审计日志
│   │   │   ├── cases.py         # 用例 CRUD + 版本历史
│   │   │   ├── dashboard.py     # 仪表盘统计
│   │   │   ├── data_files.py    # 数据文件管理
│   │   │   ├── deps.py          # 认证/授权依赖注入
│   │   │   ├── env_vars.py      # 环境变量 CRUD
│   │   │   ├── exception_handlers.py  # 领域异常 → HTTP 响应 (i18n)
│   │   │   ├── executions.py    # 执行历史查询
│   │   │   ├── plans.py         # 测试计划 CRUD + 执行触发
│   │   │   ├── projects.py      # 项目 + 成员管理
│   │   │   ├── recorder.py      # 录制控制 + WebSocket (SessionManager)
│   │   │   └── reports.py       # Allure 报告预览
│   │   ├── core/             # 配置/数据库/安全/权限/日志/调度
│   │   ├── executor/         # 核心执行引擎
│   │   │   ├── common/       # engine / step_runner / validators / loader /
│   │   │   │                   allure_writer / event_sink / events / openapi_parser
│   │   │   ├── api/          # http_executor / request_builder / extractors
│   │   │   └── ui/           # action_registry / browser_pool / ui_executor
│   │   ├── i18n/             # 后端错误消息中英文
│   │   ├── models/           # 13 个 ORM 模型
│   │   ├── recorder/         # Playwright 录制 (session / proxy_server / ws_manager)
│   │   ├── schemas/          # Pydantic 请求/响应
│   │   ├── services/         # 10 个业务服务
│   │   └── utils/            # crypto (Fernet 加密)
│   ├── alembic/              # 7 个数据库迁移
│   ├── cli/                  # pscli (run / generate)
│   ├── samples/              # YAML 用例示例
│   └── tests/                # 168 tests (31 个测试文件)
├── frontend/
│   └── src/
│       ├── api/              # 10 个 API 客户端
│       ├── components/       # AppLayout / YamlEditor / StepList
│       ├── i18n/             # zh-CN / en-US 语言包 + LocaleProvider
│       ├── pages/            # 13 个页面组件
│       ├── router/           # 路由表 + ProtectedRoute
│       ├── stores/           # useAuthStore / useCaseStore / useRecordingStore
│       └── styles/           # 主题配置 (石墨黑 + 紫蓝)
├── docker-compose.yml        # MySQL + Backend + Frontend 完整编排
└── docs/                     # 设计文档 / 审查报告 / Sprint 计划
```

## 功能状态

### 用户与权限

| 功能 | 状态 | 说明 |
|------|------|------|
| 本地账号注册/登录 (JWT) | ✅ | bcrypt + JWT, httpOnly Cookie, 8h 过期 |
| 平台级角色 (admin/user) | ✅ | User 模型 role 字段 |
| 项目级角色 (Owner/Editor/Viewer) | ✅ | project_members 表 + get_project_member/require_editor/require_owner |
| 多项目归属 | ✅ | 用户可属于多个项目 |

### 测试用例管理

| 功能 | 状态 | 说明 |
|------|------|------|
| 接口用例 (api) | ✅ | YAML 驱动, HTTP 方法全覆盖 |
| UI 用例 (ui) | ✅ | 20 个内置动作 + 4 种选择器 |
| 混合场景 (mixed) | ✅ | API + UI 步骤有序编排 |
| 用例 CRUD | ✅ | 创建/列表/详情/更新/删除 |
| YAML 在线编辑器 | ✅ | CodeMirror 6 + 语法高亮 + ${} 补全 |
| 标签管理 (M2M) | ✅ | Tag 关联表 + JOIN 过滤 |
| 版本历史 | ✅ | 编辑时自动快照 + 版本时间线 + 内容恢复 |
| 分页与搜索 | ✅ | 服务端分页 + 关键词/类型/标签筛选 |
| 数据驱动 (CSV/YAML) | ✅ | data_driver.py 参数化迭代 |

### 测试计划与执行

| 功能 | 状态 | 说明 |
|------|------|------|
| 测试计划 CRUD | ✅ | 计划名/描述/用例列表/Cron/重试次数 |
| 手动触发执行 | ✅ | 前端按钮 + 后端 BackgroundTask |
| 定时触发 (Cron) | ✅ | CronScheduler (asyncio), */N 和固定时间 |
| 执行历史 | ✅ | executions 表 + 前端列表/状态/耗时 |
| API 执行 (httpx) | ✅ | HTTP/2, 连接池, 30s 超时 |
| UI 执行 (Playwright) | ✅ | headless, BrowserContext 隔离 |
| 失败重试 | ✅ | retry_count 配置, 仅重试失败用例 |
| 实时事件流 | ✅ | AsyncIterator + EventSink 协议 |
| 变量提取 (jsonpath/header/regex) | ✅ | @register 装饰器注册表 |
| 断言引擎 | ✅ | eq/contains/regex/jsonpath_eq/status_code |
| 邮件通知 | ✅ | SMTP 可配, 执行完成后自动发送 |
| Webhook 触发 | 🔲 | 架构预留 |

### 报告与结果

| 功能 | 状态 | 说明 |
|------|------|------|
| Allure JSON 写入 | ✅ | AllureWriter 类 |
| Allure HTML 生成 + 在线预览 | ✅ | ReportService + iframe 嵌入 |
| 仪表盘 | ✅ | 用例/计划/执行总数 + 通过率 + 最近执行 |
| 报告摘要 | ✅ | 通过/失败/异常明细 |
| 截图自动附加 | ✅ | UI 步骤失败自动截图 |

### 测试数据与环境

| 功能 | 状态 | 说明 |
|------|------|------|
| 环境变量 CRUD | ✅ | 全栈 CRUD + 加密存储 |
| 数据文件管理 (CSV/YAML) | ✅ | 全栈 CRUD |
| 敏感值加密 | ✅ | Fernet 对称加密 |
| 运行时变量注入 | ✅ | ExecutionContext 作用域栈 |

### CLI 命令行工具 (pscli)

| 命令 | 状态 | 说明 |
|------|------|------|
| `pscli run case <path>` | ✅ | 本地 YAML → HTTP 执行 → 断言 |
| `pscli run suite <dir>` | ✅ | `--env`/`-e` + `--verbose`/`-v` |
| `pscli run plan <file>` | ✅ | `--env`/`-e` + `--verbose`/`-v` |
| `pscli generate openapi <url>` | ✅ | OpenAPI 3.x → YAML 测试用例 |

### 在线录制

| 功能 | 状态 | 说明 |
|------|------|------|
| Playwright 录制 | ✅ | RecorderBrowser |
| WebSocket 实时推送 (鉴权) | ✅ | JWT token 验证 |
| SessionManager 多项目隔离 | ✅ | 依赖注入, 无全局状态 |
| 步骤列表 + YAML 生成 | ✅ | 批量编码 (100ms 缓冲) |
| 保存为用例 | ✅ | 录制 → YAML → 创建用例 |

### 安全与审计

| 功能 | 状态 | 说明 |
|------|------|------|
| Token httpOnly Cookie | ✅ | XSS 防护, SameSite=Lax |
| JWT 密钥默认值拒绝 | ✅ | 生产环境强制配置 |
| 操作审计日志 | ✅ | 用例/计划的 CRUD + 执行全记录 |
| 审计日志查看页面 | ✅ | 按类型/操作筛选 + 分页 |

### 国际化

| 功能 | 状态 | 说明 |
|------|------|------|
| 前端中英切换 | ✅ | react-intl + LocaleProvider + 12 页面覆盖 |
| Ant Design 组件联动 | ✅ | ConfigProvider locale 自动切换 |
| 后端错误消息双语 | ✅ | Accept-Language 检测 + message_key 映射 |

### 运营与质量

| 功能 | 状态 | 说明 |
|------|------|------|
| API 文档 (Swagger + ReDoc) | ✅ | /api/docs + /api/redoc |
| 结构化日志 (structlog) | ✅ | JSON(生产) / Console(开发) + 请求 ID |
| Docker Compose 完整部署 | ✅ | MySQL + Backend + Frontend |
| 单元测试 | ✅ | 168 backend + 31 frontend |
| 前后端全链路异步 | ✅ | FastAPI + httpx + Playwright |
| 代码质量门禁 | ✅ | ruff + mypy + tsc + 7 阶段强制流程 |

### 前端页面 (13 个)

| 页面 | 路由 | 状态 |
|------|------|------|
| 登录/注册 | /login | ✅ |
| 项目列表 | /projects | ✅ |
| 仪表盘 | /:ns/dashboard | ✅ |
| 用例列表 | /:ns/cases | ✅ |
| 用例编辑器 | /:ns/cases/new, /:ns/cases/:id | ✅ |
| 录制页 | /:ns/record | ✅ |
| 环境变量 | /:ns/env-vars | ✅ |
| 测试计划 | /:ns/plans | ✅ |
| 执行历史 | /:ns/executions | ✅ |
| 报告预览 | /:ns/reports/:id | ✅ |
| 数据文件 | /:ns/data-files | ✅ |
| 审计日志 | /:ns/audit-logs | ✅ |

## API 接口

统一响应格式: `{"code": 0, "data": T, "message": "success"}`

### 认证 (公开)

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/v1/auth/register | 注册 |
| POST | /api/v1/auth/login | 登录 (Set-Cookie: access_token) |
| POST | /api/v1/auth/logout | 登出 (清除 Cookie) |
| GET | /api/v1/auth/me | 当前用户信息 |

### 项目 (需认证)

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/v1/projects | 我的项目列表 |
| POST | /api/v1/projects | 创建项目 |
| GET | /api/v1/projects/{id} | 项目详情 |
| PUT | /api/v1/projects/{id} | 更新 (Owner) |
| DELETE | /api/v1/projects/{id} | 删除 (Owner) |
| GET | /api/v1/projects/{id}/members | 成员列表 |
| POST | /api/v1/projects/{id}/members | 添加成员 (Owner) |
| DELETE | /api/v1/projects/{id}/members/{uid} | 移除成员 (Owner) |

### 用例 (需项目成员)

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/v1/projects/{id}/cases | 列表 (分页/类型/标签/搜索) |
| POST | /api/v1/projects/{id}/cases | 创建 (Editor+) |
| GET | /api/v1/projects/{id}/cases/{cid} | 详情 |
| PUT | /api/v1/projects/{id}/cases/{cid} | 更新 (Editor+, 自动版本快照) |
| DELETE | /api/v1/projects/{id}/cases/{cid} | 删除 (Owner) |
| GET | /api/v1/projects/{id}/cases/{cid}/versions | 版本历史列表 |
| GET | /api/v1/projects/{id}/cases/{cid}/versions/{v} | 指定版本内容 |

### 测试计划 (需项目成员)

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/v1/projects/{id}/plans | 计划列表 |
| POST | /api/v1/projects/{id}/plans | 创建 |
| GET | /api/v1/projects/{id}/plans/{pid} | 详情 |
| PUT | /api/v1/projects/{id}/plans/{pid} | 更新 |
| DELETE | /api/v1/projects/{id}/plans/{pid} | 删除 |
| POST | /api/v1/projects/{id}/plans/{pid}/execute | 手动触发执行 |

### 其他 API

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/v1/projects/{id}/executions | 执行历史 |
| GET | /api/v1/projects/{id}/dashboard | 仪表盘数据 |
| GET/POST/PUT/DELETE | /api/v1/projects/{id}/env-vars | 环境变量 CRUD |
| GET/POST/PUT/DELETE | /api/v1/projects/{id}/data-files | 数据文件 CRUD |
| GET | /api/v1/projects/{id}/reports/{eid}/status | 报告状态 |
| GET | /api/v1/projects/{id}/reports/{eid}/view | 报告 HTML |
| GET | /api/v1/projects/{id}/audit-logs | 审计日志 |
| POST | /api/v1/projects/{id}/recorder/start | 启动录制 |
| POST | /api/v1/projects/{id}/recorder/stop | 停止录制 |
| WS | /api/v1/projects/{id}/recorder/ws | WebSocket (JWT 鉴权) |

## YAML 用例规范

### API 用例

```yaml
name: 用户登录
type: api
variables:
  base_url: ${env.BASE_URL}
steps:
  - step: 登录接口
    request:
      method: POST
      url: ${base_url}/api/login
      headers:
        Content-Type: application/json
      json:
        username: admin
        password: "123456"
    extract:
      token: ${RESPONSE.token}
    assert:
      - path: ${STATUS}
        operator: eq
        expect: 200
      - path: ${RESPONSE.code}
        operator: jsonpath_eq
        expect: 0
```

### UI 用例

```yaml
name: 搜索商品
type: ui
variables:
  base_url: ${env.TAOBAO_URL}
steps:
  - step: 打开首页
    action: navigate
    url: ${base_url}/
  - step: 输入搜索词
    action: fill
    selector: "#q"
    value: ${keyword}
  - step: 点击搜索
    action: click
    selector: button:has-text("搜索")
  - step: 等待结果
    action: wait_for_selector
    selector: ".item-list"
  - step: 验证可见
    action: assert
    selector: ".item"
```

### 混合场景

```yaml
name: 下单全流程
type: mixed
steps:
  - type: api
    step: 创建订单
    request:
      method: POST
      url: ${env.API}/orders
      json: {product_id: 123}
    extract:
      order_id: ${RESPONSE.order_id}
  - type: ui
    step: 查看订单
    action: navigate
    url: /orders/${order_id}
  - type: ui
    step: 验证状态
    action: assert
    selector: ".status"
    text: "已支付"
```

## 开发

### 测试

```bash
# 后端 (168 tests)
cd backend
poetry run pytest tests/ -v
poetry run pytest tests/test_auth.py -v       # 认证
poetry run pytest tests/test_cases.py -v      # 用例
poetry run pytest tests/executor/ -v          # 执行引擎

# 前端 (31 tests)
cd frontend
npx vitest run

# 代码质量
cd backend
poetry run ruff check .
poetry run mypy app/ tests/
cd frontend
npx tsc --noEmit
```

### 数据库迁移

```bash
cd backend
poetry run alembic revision --autogenerate -m "描述"
poetry run alembic upgrade head
```

### 开发工作流

1. **Plan Mode** — 多文件/新功能先出方案
2. **TDD** — 先写测试 → 确认失败 → 实现 → 确认通过
3. **七阶段质量门禁** — 设计审查 → 编码中 → 提交前 → 集成测试 → Code Review → 浏览器验证 → 全量回归
4. **Subagent 双审** — 规格审查 + 代码质量审查

---

> 项目进度: ~97% | 审查报告: [docs/2026-05-25-taptest-review-report.md](docs/2026-05-25-taptest-review-report.md)

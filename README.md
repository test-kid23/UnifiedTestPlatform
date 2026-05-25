# 统一测试平台 (Unified Test Platform)

企业级接口 & UI 自动化测试平台。支持 YAML 驱动用例、数据驱动、混合编排（API + UI 步骤）、多项目隔离、Allure 报告。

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
| CLI | Typer 0.15 |
| 报告 | Allure 2 (自定义写入器) |
| 依赖管理 | Poetry + npm |

## 快速开始

### 环境要求

- Python 3.12+
- Node.js 18+
- Docker Desktop (用于 MySQL)
- Poetry (`pip install poetry`)

### 1. 启动 MySQL

```bash
docker compose up -d mysql
```

### 2. 后端

```bash
cd backend
poetry install                    # 安装依赖 (首次)
poetry run alembic upgrade head   # 数据库迁移
poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

访问 http://localhost:8000/api/docs 查看 Swagger 文档。

### 3. 前端

```bash
cd frontend
npm install                       # 安装依赖 (首次)
npm run dev
```

访问 http://localhost:5173 打开平台。

### 4. CLI (可选)

```bash
cd backend
poetry run pscli run case samples/health_check.yaml
```

## 项目结构

```
UnifiedTestPlatform/
├── backend/
│   ├── app/
│   │   ├── api/             # FastAPI 路由 (auth/projects/cases/recorder)
│   │   ├── models/          # SQLAlchemy ORM 模型
│   │   ├── schemas/         # Pydantic 请求/响应
│   │   ├── services/        # 业务逻辑层
│   │   ├── core/            # 配置/数据库/安全/权限
│   │   ├── executor/        # 核心执行引擎
│   │   │   ├── common/      # 共用层 (loader/context/validators/step_runner/allure_writer/engine)
│   │   │   ├── api/         # API 执行器 (http_executor/request_builder/extractors)
│   │   │   └── ui/          # UI 执行器 (action_registry/browser_pool/ui_executor)
│   │   ├── recorder/        # 在线录制 (proxy_server/ws_manager/translator)
│   │   └── utils/           # 工具函数 (crypto)
│   ├── cli/                 # pscli 命令行工具
│   ├── tests/               # 测试 (155 tests)
│   ├── samples/             # YAML 用例示例
│   └── alembic/             # 数据库迁移
├── frontend/
│   └── src/
│       ├── pages/           # Login / Projects / CaseList / CaseEditor / RecordPage
│       ├── components/      # AppLayout / YamlEditor / StepList
│       ├── stores/          # Zustand (useAuthStore / useCaseStore)
│       ├── api/             # Axios 客户端 (auth/projects/cases)
│       └── router/          # 路由表 + ProtectedRoute
├── docker-compose.yml       # MySQL 8.0 服务
└── story.md                 # 原始需求文档
```

## 功能实现状态

### 用户与权限

| 功能 | 状态 | 说明 |
|------|------|------|
| 本地账号注册/登录 (JWT) | ✅ 已实现 | bcrypt + JWT, 8h 过期 |
| 平台级角色 (admin/user) | ✅ 已实现 | User 模型 role 字段 |
| 项目级角色 (Owner/Editor/Viewer) | ✅ 已实现 | project_members 表 |
| 多项目归属 | ✅ 已实现 | 用户可属于多个项目 |
| LDAP/SSO 扩展点 | 🔲 预留 | 架构预留接口 |

### 命名空间（项目隔离）

| 功能 | 状态 | 说明 |
|------|------|------|
| 项目 CRUD | ✅ 已实现 | 创建/列表/详情/更新/删除 |
| 成员管理 | ✅ 已实现 | 添加/移除/角色变更 |
| API 路径前缀 /{project_id} | ✅ 已实现 | 所有业务路由隔离 |
| 权限依赖注入 | ✅ 已实现 | get_project_member / require_editor / require_owner |
| 项目级 DB 过滤 | ✅ 已实现 | Service 层自动过滤 project_id |
| 前端项目切换 | ✅ 已实现 | 项目列表 → 点击进入命名空间 |

### 测试用例管理

| 功能 | 状态 | 说明 |
|------|------|------|
| 接口用例 (api) | ✅ 已实现 | YAML 驱动, HTTP 方法全覆盖 |
| UI 用例 (ui) | ✅ 已实现 | 20 个内置动作 + 4 种选择器 |
| 混合场景 (mixed) | ✅ 已实现 | API + UI 步骤有序编排 |
| 用例 CRUD | ✅ 已实现 | 创建/列表/详情/更新/删除 |
| YAML 在线编辑器 | ✅ 已实现 | CodeMirror 6 + 语法高亮 + ${} 补全 |
| 标签管理 | ✅ 已实现 | 逗号分隔标签 + 筛选 |
| 版本管理 | ✅ 已实现 | version 字段 + is_latest 标记 |
| 分页与搜索 | ✅ 已实现 | 关键词搜索 + 类型/标签筛选 |
| 数据驱动 (CSV/YAML) | ✅ 已实现 | data_driver.py 参数化迭代 |
| 用例打标签 (smoke/regression/p0) | ✅ 已实现 | tags 字段 + 筛选 API |
| Git 仓库关联 | 🔲 预留 | test_cases 表 git_repo_id 字段 |
| 用例版本历史 | 🔲 未实现 | P2 计划 |

### 测试数据与环境变量

| 功能 | 状态 | 说明 |
|------|------|------|
| 数据文件管理 (CSV/YAML) | 🔲 未实现 | P2 计划, 模型已预留 |
| 环境变量 CRUD | 🔲 未实现 | P2 计划, 模型已预留 |
| 敏感值加密存储 | ✅ 已实现 | Fernet 对称加密 |
| 运行时变量注入 | ✅ 已实现 | ExecutionContext 作用域栈 |

### 测试计划与执行

| 功能 | 状态 | 说明 |
|------|------|------|
| 测试计划 CRUD | 🔲 未实现 | P2 计划, 模型已预留 |
| 手动触发执行 | 🔲 未实现 | P2 计划 |
| 定时触发 (Cron) | 🔲 未实现 | P2 计划 |
| 事件触发 (Webhook) | 🔲 预留 | 架构预留 |
| 并发执行 (asyncio.gather + Semaphore) | ✅ 已实现 | plan_runner 并发调度 |
| API 执行 (httpx.AsyncClient) | ✅ 已实现 | HTTP/2, 连接池, 30s 超时 |
| UI 执行 (Playwright async) | ✅ 已实现 | headless Chromium, BrowserContext 隔离 |
| 步骤编排器 (step_runner) | ✅ 已实现 | API/UI 步骤混合编排 |
| 变量提取 (jsonpath/header/regex) | ✅ 已实现 | 步骤间变量传递 |
| 断言引擎 | ✅ 已实现 | eq/contains/regex/jsonpath_eq/status_code |
| 失败重试 | 🔲 未实现 | P2 计划 |
| 实时日志 | ✅ 已实现 | AsyncIterator 事件流 |

### 报告与结果

| 功能 | 状态 | 说明 |
|------|------|------|
| Allure 结果 JSON 写入 | ✅ 已实现 | AllureWriter 类 |
| Allure HTML 生成与预览 | 🔲 未实现 | P2 计划 |
| 报告摘要 (通过率/失败明细) | 🔲 未实现 | P2 计划 |
| 截图自动附加 | ✅ 已实现 | UI 步骤失败自动截图 |
| 通知 (邮件/企业微信/钉钉) | 🔲 预留 | 架构预留 |

### CI/CD 集成

| 功能 | 状态 | 说明 |
|------|------|------|
| Git 仓库管理 | 🔲 预留 | Mock 接口 |
| Jenkins 集成 | 🔲 预留 | Mock 接口 |
| 触发来源标注 | 🔲 预留 | execution 表 trigger_type 字段 |

### 系统管理

| 功能 | 状态 | 说明 |
|------|------|------|
| 全局配置 | 🔲 未实现 | P3 计划 |
| 用户管理 (管理员) | 🔲 未实现 | P3 计划 |

### CLI 命令行工具

| 功能 | 状态 | 说明 |
|------|------|------|
| pscli run case (Standalone) | ✅ 已实现 | 本地 YAML → HTTP 执行 → 断言 |
| pscli run suite | 🔲 未实现 | P2 计划 |
| pscli run plan | 🔲 未实现 | P2 计划 |
| pscli generate ui-record | 🔲 未实现 | P2 计划 |
| pscli Client 模式 (--server) | 🔲 未实现 | P3 计划 |

### 非功能性需求

| 功能 | 状态 | 说明 |
|------|------|------|
| API 文档 (Swagger) | ✅ 已实现 | /api/docs + /api/redoc |
| 国际化 (中/英) | 🟡 部分 | 前端中文已实现, 英文切换未实现 |
| 单元测试 (pytest) | ✅ 已实现 | 155 backend + 31 frontend |
| 异步全链路 | ✅ 已实现 | FastAPI + httpx + Playwright |
| 错误处理 | ✅ 已实现 | 全局异常处理器 + 统一响应格式 |
| Docker Compose 部署 | 🟡 部分 | MySQL 服务, Web/Worker 未配置 |

### 在线录制

| 功能 | 状态 | 说明 |
|------|------|------|
| 代理拦截 (mitmproxy) | ✅ 已实现 | RecordingProxy 类 |
| WebSocket 实时推送 | ✅ 已实现 | ws_manager.py |
| Python → YAML 转换 | ✅ 已实现 | 9 个动作映射 |
| 录制引导页 (RecordPage) | ✅ 已实现 | WebSocket 连接 + 步骤列表 |
| 保存为用例 | 🔲 未实现 | 后端 API 已就绪, 前端保存按钮待联调 |

### 前端页面

| 页面 | 路由 | 状态 |
|------|------|------|
| 登录/注册 | /login | ✅ 已实现 |
| 项目列表 | /projects | ✅ 已实现 |
| 仪表盘 | /dashboard | 🔲 占位 |
| 用例列表 | /:ns/cases | ✅ 已实现 |
| 用例编辑器 | /:ns/cases/new, /:ns/cases/:id | ✅ 已实现 |
| 录制页 | /:ns/record | ✅ 已实现 |
| 数据文件 | /:ns/data-files | 🔲 未实现 |
| 环境变量 | /:ns/env-vars | 🔲 未实现 |
| 测试计划 | /:ns/plans | 🔲 未实现 |
| 执行历史 | /:ns/executions | 🔲 未实现 |
| 报告预览 | /:ns/reports/:id | 🔲 未实现 |
| CI 集成 | /:ns/ci | 🔲 预留 |
| 系统管理 | /admin | 🔲 未实现 |

## API 接口

所有接口遵循 RESTful 风格，统一响应格式 `{"code": 0, "data": {}, "message": "success"}`。

### 认证 (公开)

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/v1/auth/register | 注册 |
| POST | /api/v1/auth/login | 登录 |
| GET | /api/v1/auth/me | 当前用户信息 |

### 项目 (需认证)

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/v1/projects | 我的项目列表 |
| POST | /api/v1/projects | 创建项目 |
| GET | /api/v1/projects/{id} | 项目详情 |
| PUT | /api/v1/projects/{id} | 更新项目 (Owner) |
| DELETE | /api/v1/projects/{id} | 删除项目 (Owner) |
| GET | /api/v1/projects/{id}/members | 成员列表 |
| POST | /api/v1/projects/{id}/members | 添加成员 (Owner) |
| DELETE | /api/v1/projects/{id}/members/{uid} | 移除成员 (Owner) |

### 用例 (需项目成员)

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/v1/projects/{id}/cases | 用例列表 (分页/筛选) |
| POST | /api/v1/projects/{id}/cases | 创建用例 (Editor+) |
| GET | /api/v1/projects/{id}/cases/{cid} | 用例详情 |
| PUT | /api/v1/projects/{id}/cases/{cid} | 更新用例 (Editor+) |
| DELETE | /api/v1/projects/{id}/cases/{cid} | 删除用例 (Owner) |

### 录制 (需项目成员)

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/v1/projects/{id}/recorder/start | 启动录制 |
| POST | /api/v1/projects/{id}/recorder/stop | 停止录制 |
| GET | /api/v1/projects/{id}/recorder/status | 录制状态 |
| WS | /api/v1/projects/{id}/recorder/ws | WebSocket 实时推送 |

## YAML 用例规范

### API 用例

```yaml
name: 用户登录
type: api
variables:
  base_url: ${env.BASE_URL}
request:
  method: POST
  url: ${base_url}/api/login
  headers:
    Content-Type: application/json
  json:
    username: admin
    password: "123456"
extract:
  - name: token
    jsonpath: $.data.token
validators:
  - eq: [status_code, 200]
  - jsonpath_eq: [$.code, 0]
```

### UI 用例

```yaml
name: 搜索商品
type: ui
browser: chromium
base_url: ${env.TAOBAO_URL}
steps:
  - action: navigate
    url: /
  - action: fill
    selector: "#q"
    value: ${keyword}
  - action: click
    selector: button:has-text("搜索")
  - action: wait_for_selector
    selector: ".item-list"
  - action: assert_visible
    selector: ".item"
```

### 混合场景

```yaml
name: 下单全流程
type: mixed
steps:
  - type: api
    request:
      method: POST
      url: ${env.API}/orders
      json: {product_id: 123}
    extract:
      - name: order_id
        jsonpath: $.data.order_id
  - type: ui
    action: navigate
    url: /orders/${order_id}
  - type: ui
    action: assert_text
    selector: ".status"
    expected: "已支付"
```

## 开发

### 执行示例用例

```bash
# CLI 直接执行 (不需要启动平台)
cd backend
poetry run pscli run case samples/health_check.yaml

# 输出:
#   GET https://httpbin.org/get
#   Status: 200
#   Time: 1075ms
#   PASS eq: Values are equal: 200
#   All assertions passed!
```

| 示例文件 | 说明 | 能否执行 |
|----------|------|----------|
| [samples/health_check.yaml](backend/samples/health_check.yaml) | GET httpbin → 断言 200 | ✅ 可直接运行 |
| [samples/login_case.yaml](backend/samples/login_case.yaml) | POST example.com → 提取 token → 断言 | ❌ example.com 无法访问 |
| [samples/mixed_order_flow.yaml](backend/samples/mixed_order_flow.yaml) | API + UI 混合下单流程 | ❌ 需要真实环境 |

### 运行测试套件

```bash
# 后端单元测试 (155 tests)
cd backend
poetry run pytest tests/ -v

# 运行特定模块测试
poetry run pytest tests/executor/api/ -v      # API 执行器
poetry run pytest tests/executor/ui/ -v       # UI 执行器
poetry run pytest tests/executor/common/ -v   # 共用层
poetry run pytest tests/test_auth.py -v       # 认证
poetry run pytest tests/test_projects.py -v   # 项目
poetry run pytest tests/test_cases.py -v      # 用例

# 代码检查
poetry run ruff check .
poetry run mypy app/ tests/

# 前端测试 (31 tests)
cd frontend
npx vitest run
npx tsc --noEmit
```

### 数据库迁移

```bash
cd backend
poetry run alembic revision --autogenerate -m "描述"
poetry run alembic upgrade head
```

### 开发工作流

1. TDD: 先写测试 → 确认失败 → 实现 → 确认通过 → 提交
2. ruff + mypy 检查通过才能提交
3. 前端变更必须浏览器实际验证

## 待补充

- [ ] 前端英文国际化 (react-intl 语言包)
- [ ] 项目级 CLAUDE.md
- [ ] UI 验证码绕过功能
- [ ] 组件版本依赖关系文档

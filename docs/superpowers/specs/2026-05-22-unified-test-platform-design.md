# 统一测试平台 — 概要设计文档 V1.0

## 文档信息
- 版本：V1.0
- 日期：2026-05-22
- 基于：[story.md](story.md) 需求文档 V2.0

---

## 一、设计决策汇总

| # | 决策点 | 选择 | 理由 |
|---|--------|------|------|
| 1 | 整体架构 | 模块化单体 (Modular Monolith) | 初期 BackgroundTasks + asyncio，后期 executor 可拆为 Celery Worker |
| 2 | 数据库 | MySQL 8.0 一步到位 | 开发与生产一致，免迁移风险 |
| 3 | 前端构建 | Vite 6 | CRA 已停止维护 |
| 4 | 状态管理 | Zustand | 轻量(~1KB)，按模块拆分 store，选择性订阅 |
| 5 | 布局风格 | 深色侧边栏 + 扁平内容区 | 对标阿里 TestHub |
| 6 | 配色方案 | 石墨黑 #1A1A2E + 紫蓝 #6C5CE7 | 现代、有辨识度 |
| 7 | 国际化 | react-intl (默认中文) | 语言包独立 JSON |
| 8 | PO 管理 | 纯 Git 管理，IDE 编辑 | importlib 动态加载，不存 DB |
| 9 | 实现范围 | 全覆盖设计，分优先级实现 | P0→P1→P2→P3 |

---

## 二、系统架构

### 2.1 整体拓扑

```
+-------------------+       +-------------------+       +-------------------+
|   React 前端      |       |  FastAPI 后端     |       |  Worker/执行器    |
|   :5173 (Vite)    | <---> |  :8000            | <---> |  内置异步引擎     |
+-------------------+       +-------------------+       +-------------------+
                                    |         |
                                    v         v
                              +---------+ +---------+ +---------+
                              | MySQL   | |  Git    | | Allure  |
                              | 8.0     | |  Repo   | | Reports |
                              +---------+ +---------+ +---------+
```

### 2.2 后端分层架构

```
API 层 (api/)          — 参数校验(Pydantic)、调用 service、组装响应，禁止直接操作 DB
    ↓
服务层 (services/)     — 业务逻辑、事务管理、project_id 过滤
    ↓
数据层 (models/)       — SQLAlchemy 2.0 async ORM + Alembic 迁移
```

- 统一响应格式：`{"code": 0, "data": T, "message": "success"}`
- 命名空间隔离：业务路由 `/{project_id}/api/v1/*`，通过 `get_project_member` 依赖注入校验
- 非业务路由：`/api/v1/auth/*`、`/api/v1/admin/*`

---

## 三、执行引擎架构（核心）

### 3.1 共用层与隔离层

```
executor/
├── common/                    ← API & UI 共享
│   ├── loader.py              # YAML 解析 + ${var} 变量替换
│   ├── context.py             # ExecutionContext 变量作用域栈
│   ├── data_driver.py         # 数据驱动迭代器 (CSV/YAML → 参数化)
│   ├── step_runner.py         # 步骤编排器 (type→executor 路由)
│   ├── plan_runner.py         # 计划级并发调度 (asyncio.gather + Semaphore)
│   ├── validators.py          # 断言注册表 (eq/contains/jsonpath_eq/regex/...)
│   └── allure_writer.py       # Allure 结果 JSON 写入
│
├── api/                       ← API 测试隔离 (依赖 httpx, 不依赖 Playwright)
│   ├── http_executor.py       # httpx.AsyncClient 全局连接池, HTTP/2
│   ├── request_builder.py     # RequestDef → httpx.Request
│   └── extractors.py          # 响应变量提取 (jsonpath/regex/header)
│
└── ui/                        ← UI 测试隔离 (依赖 Playwright, 不依赖 httpx)
    ├── ui_executor.py         # Playwright 操作 & 断言调度
    ├── browser_pool.py        # Browser 实例池 (单例)
    ├── action_registry.py     # UIAction 注册表 (插件化, 15+ 内置动作)
    └── po_loader.py           # importlib 动态加载 Git 仓库中的 Page Object
```

**隔离保证：** 纯 API 计划不加载 Playwright/BrowserPool；纯 UI 计划不加载 httpx 连接池。混合场景两者都加载但互不调用。

### 3.2 UI 执行器内置动作

navigate / fill / click / dblclick / hover / select_option / press / type / upload_file / scroll_to / wait_for_selector / wait_for_navigation / wait_for_timeout / screenshot / execute_script

### 3.3 UI 执行器内置断言

assert_visible / assert_hidden / assert_text / assert_value / assert_url / assert_title

### 3.4 执行流程

1. 用户触发执行 → 创建 Execution 记录 (status=running)
2. 后台 asyncio 启动 plan_runner
3. loader 解析 YAML + 加载环境变量 + 数据文件 → 参数化用例列表
4. asyncio.gather + Semaphore(N) 并发调度
5. step_runner 按序执行步骤 (api→http_executor, ui→ui_executor)
6. 每步写 Allure JSON + execution_logs
7. 全部完成 → 生成 Allure HTML → 更新 Execution 状态

---

## 四、CLI 命令行工具

### 4.1 架构

```
backend/cli/                    ← 与 FastAPI 平级，共享 executor
├── main.py                     # pscli 入口 (typer)
├── run.py                      # 执行命令
└── generate.py                 # 生成命令
```

### 4.2 命令一览

```
# 执行
pscli run case cases/api/login.yaml --env staging
pscli run suite cases/api/regression/ --tags smoke,p0 --parallel 4
pscli run plan plans/nightly.yaml --env staging
pscli run plan --plan-id 42 --server http://localhost:8000

# 生成
pscli generate ui-record --name login_test --output cases/ui/
pscli generate api-from-doc --spec openapi.json --output cases/api/
pscli generate api-from-har --har network.har --output cases/api/
```

### 4.3 运行模式

- **Standalone**：不需要 FastAPI，本地文件系统读写，报告输出本地，适合开发调试/CI
- **Client**：通过 `--server` 连接平台，拉取计划/用例/环境变量，结果回传

---

## 五、用例生成器

### 5.1 模块目录

```
backend/app/generators/         ← 与 executor 平级
├── base.py                     # 生成器抽象基类
├── codegen_converter.py        # Playwright Python AST → YAML
├── openapi_parser.py           # OpenAPI/Swagger 文档解析
├── openapi_generator.py        # OpenAPI → 测试用例 YAML
└── har_converter.py            # HAR 网络抓包 → API 用例
```

### 5.2 Playwright 录制流程

1. `pscli generate ui-record` → 启动 `playwright codegen --target python`
2. 浏览器打开，用户操作网页，Playwright 记录
3. 关闭浏览器 → 生成 Python 脚本
4. `codegen_converter.py` 解析 Python AST → 映射为 YAML
5. 输出 `cases/ui/{name}.yaml`

### 5.3 OpenAPI 转换流程

1. `pscli generate api-from-doc --spec openapi.json`
2. `openapi_parser.py` 解析 → 提取 paths + methods + schemas + examples
3. 为每个 endpoint 生成：正常请求 + 必填参数缺失 + 认证失败
4. 输出 `cases/api/generated/{tag}/{operationId}.yaml`

---

## 六、测试项目工作区

### 6.1 目录结构（独立 Git 仓库）

```
taobao-tests/
├── project.yaml                # 项目元信息
├── env_vars.yaml               # 环境变量 (不入 Git)
├── cases/
│   ├── api/{smoke,regression,p0}/*.yaml
│   ├── ui/{smoke,regression,p0}/*.yaml
│   └── mixed/*.yaml
├── pages/                      # PO — Page Object (Python, Git 管理)
│   ├── base_page.py
│   ├── login_page.py
│   └── ...
└── data/                       # 测试数据文件
    ├── *.csv
    └── *.yaml
```

### 6.2 PO 模式集成

- YAML 通过 `use_pages: [login_page]` 声明依赖
- 步骤通过 `page: login_page` + `method: login` + `params: {...}` 调用
- `po_loader.py` 使用 `importlib` 从 Git 仓库动态加载 Python 类
- 与原生 selector 模式并存，简单场景可直接在 YAML 中写 selector

---

## 七、前端架构

### 7.1 技术栈

| 层次 | 选型 |
|------|------|
| 框架 | React 18 + TypeScript |
| 构建 | Vite 6 |
| UI | Ant Design 5 |
| 路由 | React Router v6 |
| 状态 | Zustand |
| HTTP | axios (拦截器注入 JWT + project_id) |
| 国际化 | react-intl (zh-CN 默认) |
| YAML 编辑器 | CodeMirror 6 |
| 图表 | @ant-design/charts |

### 7.2 前端目录

```
frontend/src/
├── components/
│   ├── layout/     # AppLayout / Sidebar / TopHeader / ProjectSwitcher
│   ├── common/     # Loading / ErrorBoundary / EmptyState
│   ├── business/   # TagSelector / YamlEditor / ExecutionStatus
│   └── charts/     # StatCard / TrendChart
├── pages/          # Login / Projects / Dashboard / CaseList / CaseDetail / ...
├── stores/         # useAuthStore / useProjectStore / useCaseStore / useExecutionStore
├── api/            # client.ts + 各域 API 模块
├── router/         # 路由表 + ProtectedRoute
├── i18n/           # zh-CN.json / en-US.json
└── styles/         # global.css + theme.ts
```

### 7.3 路由表 (12条)

`/login` → `/projects` → `/:ns/dashboard` → `/:ns/cases` → `/:ns/cases/:id` → `/:ns/cases/new` → `/:ns/data-files` → `/:ns/env-vars` → `/:ns/plans` → `/:ns/executions` → `/:ns/reports/:id` → `/:ns/ci` → `/admin`

全部页面 React.lazy 懒加载。`:ns` 为当前项目 ID。

### 7.4 主题定制

- 侧边栏：`#1A1A2E` (石墨黑) 背景，选中态 `linear-gradient(135deg, #6C5CE7, #5A4BD1)`
- 主色调：`#6C5CE7` (紫蓝)
- 通过 Ant Design 5 `ConfigProvider` token + components 定制

### 7.5 数据流

```
页面组件 → Zustand Store → api/ 模块 → axios client
    → 拦截器注入 JWT + project_id → FastAPI
    → 响应拦截器统一处理 code≠0 → Store 更新 → React 重渲染
```

---

## 八、数据库设计

### 8.1 核心表

users / projects / project_members / test_cases / data_files / environment_variables / test_plans / plan_cases / executions / execution_logs / ci_integrations

(字段定义见 story.md 第十章)

### 8.2 索引

- `project_id` 在所有业务表上创建索引
- `executions(project_id, status, start_time)` 复合索引
- `project_members(user_id)` 索引
- `test_cases(tags)` 前缀索引

---

## 九、实现优先级

| 优先级 | 内容 |
|--------|------|
| **P0** | 项目骨架：Poetry + Vite + Docker Compose + MySQL + Alembic 初始化 |
| **P0** | 用户权限：注册/登录 JWT + 项目 CRUD + 成员管理 + 命名空间中间件 |
| **P0** | executor/common/ 共用层 (loader/context/data_driver/validators/allure_writer) |
| **P0** | CLI Standalone 模式 (pscli run case) |
| **P1** | executor/api/ API 测试执行器 (http_executor) |
| **P1** | executor/ui/ UI 测试执行器 (ui_executor + browser_pool) |
| **P1** | 用例管理：CRUD + YAML 存储 + 标签 |
| **P1** | 步骤编排器 (step_runner) + 混合场景 |
| **P2** | 测试计划与调度：plan CRUD + 手动触发 + 后台异步执行 + 实时日志 |
| **P2** | 报告服务：Allure HTML 生成 + 前端 iframe 预览 |
| **P2** | 数据驱动与环境变量：data_file CRUD + env_var CRUD + 运行时注入 |
| **P2** | 前端页面：仪表盘 + 用例管理 + 计划 + 执行历史 + 报告 |
| **P2** | 国际化 (zh-CN / en-US) |
| **P2** | 用例生成器 (Playwright 录制 + OpenAPI 转换) |
| **P3** | CI 预留接口：Jenkins/Git 抽象 + Mock |
| **P3** | CLI Client 模式 (连接平台) |
| **P3** | 系统管理：用户管理 + 全局配置 |
| **P3** | 容器化：Dockerfile + docker-compose 完整配置 |

---

## 十、技术栈依赖（2026-05 版本检查，稳优先）

> 选择原则：不求最新，求生产验证 6 个月以上的稳定版本。避免 alpha/beta/rc。

### 后端 (pyproject.toml)

```
python = "^3.12"                        # Python 3.12 LTS，生态兼容最好
fastapi = "0.128.5"                     # 稳定版本，pydantic v1 已移除
uvicorn = {extras = ["standard"], version = "0.42.0"}  # 2026-03，已验证
sqlalchemy = "2.0.49"                   # 2.0 系列最新稳定
alembic = "1.18.4"                      # 2026-02，稳定
aiomysql = "0.3.0"                      # MySQL async 驱动
httpx = "0.28.1"                        # 2024-12 发布，仍是最新稳定版
playwright = "1.59.1"                   # 2026-04-01，官方稳定版
pydantic = "2.11.9"                     # 2.11 系列，与 FastAPI 0.128 兼容
python-jose = {extras = ["cryptography"], version = "^3.3.0"}
passlib = {extras = ["bcrypt"], version = "^1.7.4"}
python-multipart = "^0.0.9"             # 文件上传支持
pyyaml = "6.0.2"                        # 2024-08 发布，安全修复
jsonpath-ng = "^1.7.0"                  # JSON Path 提取
jinja2 = "3.1.6"                        # 模板变量渲染
allure-python-commons = "2.13.5"        # Allure 结果 JSON 写入
cryptography = "^44.0.0"                # Fernet 环境变量加密
click = "^8.1.0"                        # CLI (typer 依赖)
typer = "^0.15.0"                       # CLI 框架
```

### 前端 (package.json)

```
react: ^18.3.1                          # React 18 最终版，React 19 尚新
react-dom: ^18.3.1
react-router-dom: ^6.30.3               # v6 最终稳定，v7 大改
antd: ^5.22.0                           # Ant Design 5 稳定，v6 刚出
@ant-design/icons: ^5.5.0
@ant-design/charts: ^2.2.0              # 仪表盘图表
zustand: ^4.5.0                         # 4.x 最广泛使用
axios: ^1.7.0                           # HTTP 客户端
react-intl: ^6.8.0                      # 国际化
@codemirror/state ^6.5.0                # YAML 编辑器
@codemirror/view ^6.35.0
@codemirror/lang-yaml ^6.1.0
typescript: ^5.7.0
vite: ^6.1.0                            # Vite 6 稳定
@vitejs/plugin-react: ^4.4.0
```

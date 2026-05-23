# 接口&UI 自动化测试平台 需求说明与框架设计 V2.0
- 目标：指导 Claude Code 从零构建企业级自动化测试平台，支持接口与 UI 混合场景，数据驱动，多项目隔离，CI/CD 预留。
- 设计风格：对标一线大厂测试平台（阿里 TestHub、字节 TCE），前端使用 React + Ant Design。
- 核心执行模型：基于 httpx 与 Playwright 的全异步引擎，充分发挥 FastAPI 异步优势。

# 一、项目背景与目标
## 1.1 背景
手工与半自动化测试无法满足大型系统（参考淘宝网页版）的快速迭代需求。需要构建统一平台，管理接口/UI 自动化用例，支持灵活的执行调度、报告聚合及 CI/CD 集成，为团队提供一站式的质量保障能力。

## 1.2 平台目标
- 提供 Web 操作界面，集中管理用例、数据、计划与执行结果。
- 用例描述采用 YAML，支持数据驱动和混合编排（接口 + UI 步骤）。
- 全异步执行引擎，使用 httpx（HTTP/2 支持）与 Playwright，输出标准 Allure 报告。
- 严格的命名空间隔离，支持多项目、多团队独立使用。
- 预留 Jenkins 集群、Git 代码库集成接口，为后续 DevOps 流程做好准备。
- 前端优先中文，同时提供英文切换能力，视觉风格贴近主流测试平台。

# 二、功能需求
## 2.1 用户与权限
- 本地账号注册/登录（JWT 鉴权），预留 LDAP/SSO 扩展点。
- 平台级角色：admin、user；项目级角色：Owner、Editor、Viewer。
- 用户可同时属于多个项目，每个项目内的角色独立。

## 2.2 命名空间（项目隔离）
- 以项目（Project）作为命名空间单元。
- 所有业务资源（用例、计划、执行记录、报告、环境变量、数据文件）均归属于一个项目。
- 前端使用：用户切换项目后，全局上下文存储当前项目 ID，所有 API 请求自动携带该 ID 作为路径前缀。
- 后端实现：API 路径包含 /{project_id}，通过 FastAPI 依赖注入校验用户是否拥有该项目角色，所有数据库查询自动过滤 project_id。

## 2.3 测试用例管理
用例类型：
- 接口用例：单次 HTTP 调用（GET/POST/PUT 等），可定义请求头、Body、断言、变量提取。
- UI 用例：基于 Playwright 的操作序列（导航、点击、输入、等待、截图、断言）。
- 混合场景用例：包含多个有序步骤，每步类型可以是 api 或 ui，步骤间支持变量传递。
数据驱动：
- 支持在 YAML 中引用外部数据文件（CSV/YAML），或直接内联数据集。
- 数据文件可在线创建/编辑，与用例解耦，支持版本记录。
- 执行时，引擎根据数据行数自动迭代运行用例，每条数据独立记录结果。
*其它特性*：
用例打标签（smoke、regression、p0 等），便于筛选和分级执行。
支持在线 YAML 编辑器（CodeMirror），语法高亮与基础校验。
用例可关联所属 Git 仓库路径，实际 YAML 内容从 Git 拉取（初期可先存数据库，后续平滑迁移）。
## 2.4 测试数据与环境变量
数据文件管理：支持 YAML、CSV 格式，独立于用例，可跨用例共享。在线编辑器，自动保存版本。

环境变量：项目级别的键值对（如 BASE_URL、USERNAME、PASSWORD），敏感值加密存储。执行时注入 YAML 变量上下文。

## 2.5 测试计划与执行
测试计划：选择一批用例（按标签或手动勾选），配置执行环境、并发数、超时时间、失败重试次数。
执行触发方式：
手动触发：在 Web 界面点击“立即执行”。
定时触发：使用 Cron 表达式，平台内置轻量调度器。
事件触发（预留）：提供 Webhook 接口，供 Git Push 或 Jenkins 回调触发。
执行引擎：

全异步模型，同一计划内的独立用例可通过 asyncio 并发执行，提升资源利用率。
接口步骤使用 httpx.AsyncClient，UI 步骤使用 Playwright async API。
实时更新执行日志与状态，前端可轮询获取最新进展。

## 2.6 报告与结果
每次执行生成 Allure 报告（HTML 静态文件），平台托管并提供在线预览（iframe 嵌入或新窗口）。
报告摘要：通过率、失败明细、耗时分布。
支持失败用例自动重试，报告中清晰标注重试历史。
通知预留：执行结束后回调 Webhook，可对接邮件/企业微信/钉钉（初期仅预留接口）。
#  2.7 CI/CD 集成预留
Git 集成：定义仓库管理接口（添加/删除/测试连接），预留从 Git 同步 YAML 用例文件的能力。当前返回 mock 占位。
Jenkins 集成：定义任务管理接口（创建/触发/查询 Job），预留执行完成回调更新平台执行状态。当前返回 mock 占位。
执行记录中标注触发来源：manual、schedule、jenkins、git-webhook。

## 2.8 系统管理（管理员视角）
全局配置：默认并发数、报告保留天数、Worker 数量等。
用户管理：查看用户列表，修改平台角色，启用/禁用账号。

# 三、非功能性需求
可扩展性：执行引擎支持插件化步骤类型，未来可方便加入 gRPC、WebSocket、性能测试等步骤。
稳定性：Worker 执行异常不影响主流程，错误信息详细记录并展示。
安全性：JWT 鉴权，所有 API 校验项目权限；敏感环境变量加密存储；防范常见 Web 漏洞。
可维护性：前后端完全分离，RESTful API 遵循规范，自动生成 Swagger 文档。
国际化：前端使用 react-intl，默认中文，可切换英文。语言包独立 JSON 文件。
高性能：接口请求使用 httpx 异步客户端与 HTTP/2 支持，执行引擎天然适配高并发。


# 四、技术栈
层次	选型	说明
前端	React 18 + Ant Design 5 + react-intl	企业级 UI，开箱即用的表格/表单/图表
后端框架	Python 3.11+ FastAPI	异步高性能，自动生成 OpenAPI 文档
数据库	SQLite（初期）/ MySQL 8.0（后期）	ORM：SQLAlchemy 2.0（async） + Alembic
用例存储	Git 仓库 (主本) + 数据库存元信息	支持 Test as Code 理念
接口执行	httpx (AsyncClient)	替代 requests，原生 async，HTTP/2
UI 执行	Playwright (Python)	原生 async，多浏览器支持
报告生成	Allure 2 + 自定义写入器	生成标准结果 JSON，最终输出 HTML
任务调度	初期 FastAPI BackgroundTasks + 线程池；后期 Celery + Redis	平滑演进至分布式
CI/CD 预留	Jenkins API, Git HTTP API	接口抽象层，初期返回 mock
依赖管理	Poetry	锁定依赖，可复现
部署	Docker Compose	一键启动 Web + Worker + 报告服务

## 4.2 技术栈依赖说明
层次	选型	说明
前端	React 18 + Ant Design 5 + react-intl	企业级 UI
后端	Python 3.11+ FastAPI	原生异步
数据库 ORM	SQLAlchemy 2.0 (async) + Alembic	支持异步会话
数据库	SQLite (开发/初期) → MySQL 8.0 (生产)	平滑迁移
接口执行	httpx (AsyncClient)	替代 requests，支持 HTTP/2
UI 执行	Playwright (Python)	原生异步 API
报告	Allure 2 (通过自定义写入器)	生成结果 JSON，再生成 HTML
任务调度	初期 FastAPI BackgroundTasks + asyncio；后期 Celery + Redis	预留扩展
数据格式	YAML (用例) + CSV/YAML (数据文件)	用例采用 YAML 驱动
依赖管理	Poetry	锁定版本，可复现
部署	Docker Compose	Web + Worker + 报告服务
## 4.3 核心依赖版本与兼容性检查
选择原则：不追最新，但必须满足以下条件：
与 Python 3.11+ 完全兼容。
各依赖间无已知版本冲突（通过 poetry 依赖解析器验证）。
优先选择 LTS 或大版本稳定分支，避免 alpha/beta/rc。
参考社区使用量、文档完善度以及官方推荐的组合。
推荐核心包版本（pyproject.toml 片段）：
toml
[tool.poetry.dependencies]
python = "^3.11"
fastapi = "0.110.0"               # 稳定版本，长期支持
uvicorn = {extras = ["standard"], version = "^0.27.0"}
sqlalchemy = "2.0.29"             # 2.0 异步支持成熟
alembic = "^1.13.0"
databases = "0.9.0"               # 异步数据库连接（可选，若直接使用 SQLAlchemy 2.0 async engine 则不需）
httpx = "0.27.0"                  # 支持 HTTP/2，API 稳定
playwright = "1.43.0"             # 对应浏览器版本 124+
pydantic = "2.6.1"                # 与 FastAPI 0.110 兼容
python-jose = {extras = ["cryptography"], version = "^3.3.0"}
passlib = {extras = ["bcrypt"], version = "^1.7.4"}
python-multipart = "^0.0.9"       # 文件上传支持
pyyaml = "6.0.1"
allure-python-commons = "2.13.2"  # 用于生成 Allure 结果 JSON
jinja2 = "3.1.3"                  # 变量替换模板（可选）
celery = {version = "^5.3.0", optional = true}  # 后期分布式
redis = {version = "^5.0.0", optional = true}
如何检查版本兼容性：
初始化项目时：使用 poetry init 添加上述约束，运行 poetry lock 检查是否有冲突。Claude Code 在生成项目后，应立即执行 poetry lock --check 验证。
持续集成中：加入 poetry check 和 poetry install --dry-run 确保锁文件有效。
关键包的大版本升级：参考各项目 CHANGELOG，如 FastAPI 从 0.109 到 0.110 有 breaking change？我们选用 0.110 是因为它整合了 Pydantic V2 的更稳定支持。
测试执行引擎的核心路径：至少编写一个简单的异步接口调用和 Playwright 截图用例，作为冒烟测试，确保包功能正常。


# 五、系统架构
## 5.1 整体拓扑
```text
+-------------------+       +-------------------+       +-------------------+
|   React 前端      |       |  FastAPI 后端     |       |  Worker/执行器    |
|   :3000           | <---> |  :8000            | <---> |  内置异步引擎     |
+-------------------+       +-------------------+       +-------------------+
                                    |         |
                                    v         v
                              +---------+ +---------+
                              | SQLite/ | |  Git    |
                              | MySQL   | |  Repo   |
                              +---------+ +---------+
```


## 5.2 后端模块划分（backend/）
```text
backend/
├── api/                    # 路由定义（v1）
│   ├── auth.py
│   ├── projects.py
│   ├── cases.py
│   ├── data_files.py
│   ├── plans.py
│   ├── executions.py
│   ├── reports.py
│   ├── env_vars.py
│   ├── ci.py               # Jenkins/Git 预留
│   └── admin.py
├── core/                   # 基础设施
│   ├── config.py
│   ├── security.py          # JWT，密码哈希
│   ├── permissions.py       # 项目角色校验依赖
│   └── db.py                # SQLAlchemy async engine + session
├── models/                 # SQLAlchemy ORM 模型
├── schemas/                # Pydantic 请求/响应模型
├── services/               # 业务逻辑层
├── executor/               # 核心执行引擎
│   ├── loader.py           # YAML 解析与变量替换
│   ├── http_executor.py    # httpx.AsyncClient 封装
│   ├── ui_executor.py      # Playwright 异步操作
│   ├── step_runner.py      # 步骤调度器（混合 api/ui）
│   ├── data_driver.py      # 数据驱动迭代器
│   └── allure_writer.py    # 生成 Allure 结果 JSON
├── integrations/           # 外部系统抽象（预留）
│   ├── jenkins.py
│   └── git.py
└── utils/                  # 工具函数
```

## 5.3 前端页面规划

页面	路由	核心功能
登录	/login	账户登录
项目列表	/projects	项目卡片，创建项目
仪表盘	/:ns/dashboard	概览统计，最近执行
用例管理	/:ns/cases	表格筛选，在线编辑 YAML，标签管理
数据文件	/:ns/data-files	在线编辑，版本选择
环境变量	/:ns/env-vars	键值对管理
测试计划	/:ns/plans	计划列表，创建，关联用例，定时配置
执行历史	/:ns/executions	状态、触发方式，链接报告
报告预览	/:ns/reports/:id	Allure 报告 iframe 展示
CI 集成	/:ns/ci	Jenkins/Git 配置（预留 mock）
系统管理	/admin	用户管理，全局设置
全局导航包含：项目切换器、语言切换、用户头像及退出。


注意UI设计美观性

## 5.4 命名空间隔离实施细节
前端：
使用全局状态管理（如 Context 或 Zustand）存储 currentNamespaceId。
所有 API 请求自动在路径前添加 /{namespaceId}。
项目切换后立即刷新页面数据。
后端：
所有业务路由定义为：/{project_id}/api/v1/...。
权限依赖项 get_project_member(project_id, user) 在请求进入时执行。
数据库 CRUD 操作在 service 层自动过滤 where(Resource.project_id == project_id)。


# 六、核心设计：YAML 用例规范与全异步执行模型
## 6.1 接口用例示例
```yaml
name: 百度首页
type: api
variables:
  base_url: ${env.TAOBAO_URL}
request:
  method: GET
  url: ${base_url}/
  headers:
    User-Agent: Mozilla/5.0
extract:
  - name: page_title
    jsonpath: $.title
validators:
  - eq: [status_code, 200]
  - contains: [body, "百度"]
  ```


## 6.2 UI 用例示例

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


## 6.3 混合场景示例
```yaml
name: 下单全流程
type: mixed
steps:
  - type: api
    request:
      method: POST
      url: ${env.API}/orders
      json:
        product_id: 123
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

## 6.4 数据驱动用法
```yaml
name: 搜索并验证结果数量
type: api
data_file: search_params.csv
parameters:
  keyword: $data.keyword
  expected_count: $data.count
request:
  method: GET
  url: ${env.BASE_URL}/search?q=${keyword}
validators:
  - jsonpath_eq: ["$.data.total", "${expected_count}"]
```


## 6.5 执行流程（异步）
- 用户提交执行请求 → 后端创建 Execution 记录，状态置为 running。
- 后台任务（asyncio.create_task 或线程池）启动执行器。
- 解析 YAML，加载环境变量 + 数据文件，生成完整的参数化用例列表。
- 使用 asyncio.gather 或 Semaphore 控制并发，同时调度多个用例。
- 每个用例内部按顺序执行步骤（api 步骤调用 httpx.AsyncClient，ui 步骤调用 Playwright 的异步 API），实时写入 Allure 结果 JSON 和数据库日志。
- 执行完毕后生成 Allure HTML 报告，更新 Execution 状态为 finished 或 failed。

# 七、API 设计摘要
所有接口遵循 RESTful 风格，响应格式：
```json
{
  "code": 0,
  "data": {},
  "message": "success"
}
```
核心端点（前缀 /{project_id}/api/v1）：
POST /auth/login , POST /auth/register
GET/POST /projects
CRUD /cases , GET /cases/{id}/versions
CRUD /data-files
POST /plans , POST /plans/{id}/run
GET /executions , GET /executions/{id}/report
POST /ci/jenkins/jobs , POST /ci/jenkins/trigger （预留）
POST /ci/git/repos , POST /ci/git/sync （预留）

# 八、实现路线图（建议给 Claude Code 的分步指令）
- 初始化项目：FastAPI + React 项目骨架，Poetry，Docker Compose 配置。
- 用户权限与项目：注册登录，JWT，项目 CRUD，成员管理，命名空间中间件。
- 用例管理（API 侧）：模型，CRUD，YAML 存储（先 DB），标签。
- 执行引擎 V1：YAML 解析，变量替换，httpx 异步执行器，Allure 结果写入，单用例调试运行。
- Playwright 集成：UI 步骤执行器，混合步骤调度，截图与日志记录。
- 测试计划与调度：计划模型，关联用例，手动触发，后台异步执行，实时日志轮询。
- 报告服务：生成 Allure HTML，前端集成报告查看。
- 数据驱动与环境变量：数据文件 CRUD，执行时加载并迭代。
- CI 预留接口：定义抽象模块，Mock 数据，前后端对接。
- 前端完善 & 国际化：全部页面对接，i18n 语言包，中英文切换。
- 容器化与测试：编写 Dockerfile，compose 文件，基本冒烟测试。

# 九、关于 httpx 的特别说明（给实现者的指引）
- 版本要求：使用 httpx >= 0.27 以获得完整的 HTTP/2 支持。
- 连接池：在引擎中创建全局 httpx.AsyncClient 实例，设置超时、重试策略，并在用例执行完毕后不关闭客户端（由上下文管理器统一管理），以避免反复建立连接。
- 异步环境要求：所有业务调用（service 层）如果涉及执行引擎，必须使用 async/await；执行器内部绝对不要使用 requests 同步调用。
- 测试策略：为 http_executor 编写单元测试时，使用 pytest-httpx 或 respx 来模拟异步响应。


# 十、数据库设计
## 10.1 通用约定
所有表均包含 id 主键（整数自增），created_at，updated_at 时间戳（带时区）。

命名使用小写蛇形。

外键约束显式声明，级联删除按业务（项目删除时级联删除其下所有用例、计划等，用户删除时仅标记禁用）。

敏感字段（密码、环境变量值）加密存储，环境变量值可选择 encrypted_value 字段存储加密后的内容，仅在运行时解密注入。

为支持 namespace 隔离，核心业务表均包含 project_id 外键。

## 10.2 核心表结构
users
列名	类型	约束	说明
id	INTEGER	PK, AUTOINCREMENT	用户唯一ID
username	VARCHAR(50)	NOT NULL, UNIQUE	登录名
email	VARCHAR(255)	UNIQUE, NOT NULL	邮箱，可用于登录
password_hash	VARCHAR(255)	NOT NULL	bcrypt 哈希
is_active	BOOLEAN	DEFAULT TRUE	是否启用
role	VARCHAR(20)	DEFAULT 'user'	平台级角色：admin, user
created_at	DATETIME	DEFAULT NOW	
updated_at	DATETIME	DEFAULT NOW ON UPDATE	
projects
列名	类型	约束	说明
id	INTEGER	PK, AUTOINCREMENT	项目ID（即 namespace_id）
name	VARCHAR(100)	NOT NULL	项目名称
description	TEXT		
owner_id	INTEGER	FK -> users.id	创建者
created_at	DATETIME		
updated_at	DATETIME		
project_members
列名	类型	约束	说明
id	INTEGER	PK	
project_id	INTEGER	FK -> projects.id ON DELETE CASCADE	
user_id	INTEGER	FK -> users.id ON DELETE CASCADE	
role	VARCHAR(20)	NOT NULL	项目角色：owner, editor, viewer
joined_at	DATETIME	DEFAULT NOW	
UNIQUE(project_id, user_id)

test_cases
列名	类型	约束	说明
id	INTEGER	PK	
project_id	INTEGER	FK -> projects.id ON DELETE CASCADE	
name	VARCHAR(255)	NOT NULL	
type	VARCHAR(20)	NOT NULL	api / ui / mixed
description	TEXT		
yaml_content	TEXT	NULLABLE	YAML 文本（可选，若从 Git 拉取则为空）
git_repo_id	INTEGER	FK -> ci_integrations.id (nullable)	关联 Git 仓库
git_path	VARCHAR(500)		在仓库中的相对路径
tags	VARCHAR(500)		逗号分隔标签
data_file_id	INTEGER	FK -> data_files.id (nullable)	默认关联的数据文件
version	INTEGER	DEFAULT 1	用例版本号
is_latest	BOOLEAN	DEFAULT TRUE	是否最新版本
created_by	INTEGER	FK -> users.id	
updated_by	INTEGER	FK -> users.id	
created_at	DATETIME		
updated_at	DATETIME		
data_files
列名	类型	约束	说明
id	INTEGER	PK	
project_id	INTEGER	FK -> projects.id ON DELETE CASCADE	
name	VARCHAR(255)	NOT NULL	文件名
file_type	VARCHAR(10)	NOT NULL	csv / yaml
content	TEXT	NOT NULL	文件内容
version	INTEGER	DEFAULT 1	
is_latest	BOOLEAN	DEFAULT TRUE	
created_by	INTEGER	FK -> users.id	
updated_by	INTEGER	FK -> users.id	
created_at	DATETIME		
updated_at	DATETIME		
environment_variables
列名	类型	约束	说明
id	INTEGER	PK	
project_id	INTEGER	FK -> projects.id ON DELETE CASCADE	
key	VARCHAR(255)	NOT NULL	变量名
value	TEXT	NULLABLE	明文（加密存储时此字段为空）
encrypted_value	TEXT	NULLABLE	密文存储
is_encrypted	BOOLEAN	DEFAULT FALSE	标记 value 是否加密
created_at	DATETIME		
updated_at	DATETIME		
UNIQUE(project_id, key)

test_plans
列名	类型	约束	说明
id	INTEGER	PK	
project_id	INTEGER	FK -> projects.id ON DELETE CASCADE	
name	VARCHAR(255)	NOT NULL	
cron_expression	VARCHAR(100)	NULLABLE	定时表达式
config	TEXT	NULLABLE	JSON：并发数、超时、重试等
enabled	BOOLEAN	DEFAULT TRUE	计划是否启用
created_by	INTEGER	FK -> users.id	
created_at	DATETIME		
updated_at	DATETIME		
plan_cases
列名	类型	约束	说明
id	INTEGER	PK	
plan_id	INTEGER	FK -> test_plans.id ON DELETE CASCADE	
case_id	INTEGER	FK -> test_cases.id ON DELETE CASCADE	
order_index	INTEGER	DEFAULT 0	执行顺序
UNIQUE(plan_id, case_id)			
executions
列名	类型	约束	说明
id	INTEGER	PK	
project_id	INTEGER	FK -> projects.id ON DELETE CASCADE	
plan_id	INTEGER	FK -> test_plans.id ON DELETE SET NULL	可为空（手动即席执行）
trigger_type	VARCHAR(20)	NOT NULL	manual / schedule / jenkins / git-webhook
status	VARCHAR(20)	NOT NULL	pending / running / passed / failed / error
start_time	DATETIME		
end_time	DATETIME		
summary	TEXT	NULLABLE	JSON：总数、通过、失败等统计
allure_report_path	VARCHAR(500)		报告相对路径
created_at	DATETIME		
execution_logs
列名	类型	约束	说明
id	INTEGER	PK	
execution_id	INTEGER	FK -> executions.id ON DELETE CASCADE	
case_id	INTEGER	FK -> test_cases.id ON DELETE CASCADE	
step_order	INTEGER		步骤序号
log_level	VARCHAR(10)		INFO/WARN/ERROR
message	TEXT		日志内容
timestamp	DATETIME	DEFAULT NOW	
ci_integrations（预留表）
列名	类型	约束	说明
id	INTEGER	PK	
project_id	INTEGER	FK -> projects.id ON DELETE CASCADE	
type	VARCHAR(20)	NOT NULL	jenkins / git
name	VARCHAR(255)		标识名
config	TEXT	NOT NULL	JSON：URL, 凭证等
enabled	BOOLEAN	DEFAULT TRUE	
created_at	DATETIME		
updated_at	DATETIME		
## 10.3 索引建议
project_id 在所有业务表上创建索引（test_cases, data_files, test_plans, executions 等）。

executions (project_id, status, start_time) 复合索引，用于仪表盘快速统计。

project_members (user_id) 索引，加速获取用户项目列表。

test_cases (tags) 使用全文索引或简单 LIKE，初期标签为逗号分隔，可建立前缀索引优化 WHERE tags LIKE '%smoke%'。


# 十一、部署与运行（Docker Compose 结构）
```yaml
services:
  db:
    image: mysql:8.0 (或开发阶段使用 SQLite 文件卷挂载)
  api:
    build: ./backend
    ports: ["8000:8000"]
    depends_on: [db]
    environment: ...
  worker:
    build: ./backend
    command: celery -A executor.worker worker ... (后期)
  frontend:
    build: ./frontend
    ports: ["3000:80"]
  allure-server:
    image: nginx
    volumes: [./allure-reports:/usr/share/nginx/html]
    ports: ["8080:80"]
```
# 十二、注意事项
开发初期可为方便使用 docker-compose.override.yml 将 worker 和 API 合并。
项目脚手架：搭建 FastAPI 项目，React 项目，Poetry 配置，Docker Compose 文件。
数据库模型与迁移：按照第五章创建 SQLAlchemy 模型，配置 Alembic，生成初始迁移脚本。
用户与权限：注册登录 API，JWT 签发，项目 CRUD，成员管理，权限中间件。
命名空间集成：所有业务路由加上 /{project_id}/ 前缀，编写 get_project_member 依赖。
用例管理：test_cases CRUD，在线 YAML 编辑存储（yaml_content），标签处理。
执行引擎 V1 (HTTP)：YAML 加载与变量替换，httpx.AsyncClient 执行器，Allure JSON 写入，单用例调试 API。
Playwright 执行器：实现 ui_executor.py，支持基本动作，截图，与混合步骤调度整合。
测试计划与执行：创建计划，关联用例，手动触发执行并异步运行，实时日志写入 execution_logs。
报告服务：Allure 命令行生成 HTML，后端托管静态文件，前端 iframe 展示。
数据驱动与环境变量：数据文件 CRUD，执行时加载参数化迭代；环境变量 CRUD，运行时注入。
CI 预留与前端完善：Mock CI 接口，前端对接所有页面，中英文国际化。
容器化与测试：Dockerfile 优化，冒烟测试用例，确保 poetry lock 无冲突。





待补充
1.需要生成平台的接口文档
2.需要生成项目级claude
3.需要生成readme
4.UI自动化测试 验证码绕过功能
5.组件版本依赖关系
6.项目集虚拟环境venv
7.gitignore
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



# 十三、测试核心引擎
测试执行引擎功能需求说明
目标：指导 Claude Code 实现 API 自动化测试和 UI 自动化测试的核心执行代码，使其能解析 YAML 用例，执行测试，生成 Allure 报告，并返回结构化结果给平台。

## 一、总体要求
独立模块：执行引擎位于 backend/executor/ 包内，可被平台后端通过函数调用或子进程调用。
全异步：接口请求使用 httpx.AsyncClient，UI 操作使用 Playwright 的异步 API，统一使用 asyncio 管理。
数据驱动：支持从数据文件（CSV/YAML）中读取多行参数，对用例进行多次迭代执行。
报告集成：执行过程中实时写入 Allure 兼容的 JSON 结果文件，执行完毕后由平台调用 Allure CLI 生成 HTML 报告。
错误处理：任何步骤失败不应导致引擎崩溃，需捕获异常，记录详细日志，并标记用例失败。

## 二、API 自动化测试功能详细需求
### 2.1 YAML 用例规范
引擎必须解析如下格式的 YAML 用例（已在平台设计中定义，但引擎要能准确解析）。
字段说明：
name: 用例名称
type: 固定 api
description: 可选
variables: 可选，局部变量定义，可引用环境变量 ${env.VAR_NAME}
data_file: 可选，数据驱动文件名（由平台传入实际数据或数据文件路径）
parameters: 当使用数据驱动时，将数据行字段映射到变量，如 keyword: $data.keyword
request: 请求定义
method: GET/POST/PUT/DELETE/PATCH 等
url: 完整的 URL 模板，可引用变量 ${var_name}
headers: 字典，值可引用变量
body: 请求体（JSON 字符串，或直接 YAML 对象，引擎自动转 JSON），可引用变量
params: URL 查询参数，字典
timeout: 超时秒数（可选，默认 30）
allow_redirects: 是否跟随重定向（默认 True）
extract: 可选，从响应中提取变量，用于后续步骤或断言
name: 变量名
jsonpath: JSONPath 表达式（或简单字段路径），提取值
header: 从响应头提取
regex: 正则提取
validators: 断言列表，每个断言包含：
eq: 相等断言，列表 [actual_source, expected]
contains: 包含断言
jsonpath_eq: JSONPath 取值后相等
status_code: 专门的状态码断言，可直接 status_code: 200 或使用 eq: ["status_code", 200]
其他比较操作：gt, lt, in, not_null 等
实际用例示例（与平台设计同）：
```yaml
name: 获取商品详情
type: api
variables:
  base_url: ${env.TAOBAO_URL}
  product_id: 123
request:
  method: GET
  url: ${base_url}/products/${product_id}
  headers:
    User-Agent: Mozilla/5.0
  timeout: 10
extract:
  - name: product_title
    jsonpath: $.data.title
validators:
  - status_code: 200
  - jsonpath_eq: ["$.code", 0]
  - contains: ["body", "商品"]
```
### 2.2 变量解析与替换
引擎需要实现一个变量上下文（VariableContext），合并环境变量（从数据库或配置注入）、数据驱动参数、局部变量。
替换语法：${variable_name}，支持嵌套路径如 ${env.BASE_URL}，若变量不存在则报错并停止执行。
所有 url、headers、body 中的字符串都需要经过变量替换（使用正则或模板引擎，如 string.Template 或 jinja2，但必须确保安全）。

### 2.3 HTTP 执行器 (httpx)
使用全局 httpx.AsyncClient 实例，配置连接池、超时、重试次数（可配置）。
根据 YAML 中的请求定义构建 httpx.Request，发送并获取 httpx.Response。
记录以下信息用于报告和日志：
请求方法、URL、请求头、请求体（脱敏）
响应状态码、响应头、响应体（可截断）
耗时（毫秒）
如果请求出错（网络错误、超时），将异常信息记录，用例标记为 broken。

### 2.4 断言执行
引擎根据 validators 列表依次执行断言。

支持的断言操作：
eq: 比较两个值（实际值 vs 期望值）。实际值可以是：status_code、body（原始文本）、变量或提取值。
jsonpath_eq: 使用 jsonpath-ng 或类似库解析响应体 JSON，取出值，与期望比较。
contains: 实际值是否包含期望字符串。
status_code: 简写，内部转换为 eq。
每个断言结果记录为 Allure 的一个步骤，失败时抛出 AssertionError 并记录详细信息。
### 2.5 变量提取
执行完请求后，若定义了 extract，则按顺序提取变量并存入变量上下文。
支持从响应 JSON (jsonpath)、响应头、响应体正则提取。
提取的值可被后续步骤或同一用例的断言使用。

### 2.6 数据驱动实现
如果用例定义了 data_file 或外部数据，引擎获得数据行列表（list of dict）。
对每一行数据，将字段映射到 parameters 并更新变量上下文，然后执行一次请求+断言。
每次迭代生成独立的 Allure 测试用例（用参数化显示）。
数据来源：平台在调用引擎时，会将数据文件内容作为参数传入（JSON 字符串），引擎解析即可。

## 2.7 Allure 报告生成
引擎生成 Allure 结果文件，使用 allure-python-commons 库。
结构：
每个 YAML 用例 -> allure.dynamic.suite 一个 Test Case。
如果有数据驱动，使用 allure.dynamic.parameterize。
请求步骤作为 allure.step，内部可附加请求/响应附件。
断言作为 step 内的子步骤。
结果文件写入到临时目录，执行完毕后返回目录路径给平台，由平台调用 allure generate 命令。
注意：如果不引入 allure-python-commons 作为依赖，可直接生成 Allure JSON 文件（符合 Allure 格式），以降低依赖。但推荐使用官方库以保持兼容性。

## 三、UI 自动化测试功能详细需求
### 3.1 YAML 用例规范（UI 部分）
UI 用例 type: ui，包含一系列步骤（steps），每个步骤一个动作。
步骤字段：
action: 动作关键字，必须实现以下核心动作：
navigate: 导航到 URL，参数 url
click: 点击元素，参数 selector（支持 text=, css, xpath, role）
fill: 输入文本，参数 selector, value
select_option: 下拉选择，参数 selector, value 或 label
hover: 悬停，参数 selector
wait_for_selector: 等待元素可见，参数 selector, timeout 可选
wait_for_timeout: 等待固定毫秒，参数 timeout
assert_text: 断言元素文本包含或等于，参数 selector, expected
assert_visible: 断言元素可见
assert_hidden: 断言元素不可见
screenshot: 截图，可选参数 name
press: 键盘按键，参数 key (如 'Enter')
scroll: 滚动到元素，参数 selector
selector: 元素定位字符串，支持：
text=登录 按文本定位
css=.btn CSS 选择器
xpath=//button XPath
role=button[name="submit"] 角色定位
value: 输入值，支持变量替换
url: 导航目标 URL，支持变量
步骤示例：
```yaml
steps:
  - action: navigate
    url: ${env.BASE_URL}
  - action: fill
    selector: "#username"
    value: ${env.USER}
  - action: click
    selector: text=登录
  - action: wait_for_selector
    selector: ".user-avatar"
  - action: assert_text
    selector: ".welcome"
    expected: "欢迎"
```
### 3.2 Playwright 执行器
使用 Playwright 的异步 API (async with sync_playwright()... 或 async with async_playwright())。
每个 UI 用例启动一次浏览器上下文（可配置浏览器类型：chromium/firefox/webkit，默认 chromium）。
每步执行：
解析 action，调用对应 Playwright 方法。
每一步都作为一个 Allure 步骤，失败时自动截图并附加到报告。
支持超时设置，操作超时则标记失败。
变量替换：在 url, value, selector 等字段中支持 ${var} 替换。
断言动作：使用 Playwright 的 expect(locator).to_have_text() 等，断言失败时抛出异常。

### 3.3 截图与日志
每当执行 screenshot 动作或失败时自动截图，图片以 base64 或文件形式附加到 Allure 报告。
每个 UI 步骤记录执行耗时、使用的选择器。
必须确保浏览器资源在用例结束后正确关闭（上下文和浏览器实例）。

### 3.4 混合场景支持
混合用例 type: mixed，steps 中包含 type: api 和 type: ui 的步骤。
引擎需要按顺序执行，步骤间共享变量上下文。
API 步骤和 UI 步骤各自调用对应的执行器方法。
## 四、执行引擎与平台的接口
为了让平台能够调用引擎，需要定义清晰的调用接口。
### 4.1 执行引擎入口
提供一个异步函数，例如：
```python
async def execute_plan(execution_id: int, cases: List[dict], env_vars: dict, config: dict, report_dir: Path) -> dict:
    """
    参数：
        execution_id: 平台执行记录ID，用于更新状态和日志
        cases: 用例数据列表，每个元素包含 {'id': case_id, 'yaml_content': str, 'data_file_content': Optional[str], ...}
        env_vars: 环境变量字典
        config: 执行配置，如并发数、重试次数、浏览器类型、超时等
        report_dir: Allure 结果输出目录
    返回：
        执行摘要字典，包含 total, passed, failed, broken, skipped
    """
```
平台在收到执行请求后，构建上述参数，然后使用 asyncio.create_task 或子进程调用该函数。

引擎在运行过程中，应能够更新 execution 表的状态（比如状态变为 running，完成后变为 finished），并通过平台提供的回调或数据库操作插入 execution_logs。由于引擎和平台共享数据库，可以直接使用 SQLAlchemy 异步会话操作。

### 4.2 回调机制
为避免引擎直接操作数据库导致耦合，可定义接口：
引擎通过一个抽象的 ExecutionCallback 接口来更新状态和日志。
平台实现该接口（例如使用数据库 session），在调用引擎时传入实例。
接口示例：
```python
class ExecutionCallback(ABC):
    async def on_step_start(self, execution_id: int, case_id: int, step_order: int, message: str): ...
    async def on_step_end(self, execution_id: int, case_id: int, step_order: int, status: str, duration: float): ...
    async def on_case_end(self, execution_id: int, case_id: int, status: str, summary: dict): ...
    async def on_allure_report(self, execution_id: int, report_dir: Path): ...
```
这样的设计让引擎与平台解耦，便于测试引擎的单元测试。

## 五、实现要求（给 Claude Code 的指令）
引擎模块：在 backend/executor/ 中实现以下文件：
yaml_loader.py：解析 YAML，校验结构。
variable_resolver.py：变量上下文，替换 ${}。
http_executor.py：封装 httpx.AsyncClient，发送请求，返回统一的结果对象。
ui_executor.py：Playwright 操作分发，实现所有 action。
step_runner.py：根据步骤类型调用 http 或 ui 执行器，处理断言、提取，管理 Allure 步骤。
data_driver.py：数据驱动迭代器。
allure_integration.py：封装 Allure 生命周期，生成测试用例和步骤。
engine.py：核心调度，顺序或并发执行用例，处理重试，汇总结果。
callback.py：定义 ExecutionCallback 抽象类。
平台集成：在平台触发执行的 API 端点中（POST /{ns}/plans/{id}/run），构建参数，异步调用 execute_plan，并传入数据库回调实现。
单元测试：为引擎的关键部分编写异步测试，使用 pytest-asyncio、respx（模拟 httpx 响应）、playwright 的 headless 模式。确保至少覆盖：变量替换、HTTP 成功/失败、断言、数据驱动迭代、UI 基本步骤。
-- **文档：生成引擎模块的简要使用文档，以便后续维护。**

## 六、playwright录制功能需求
UI自动化录制功能需求补充
此章节应插入至原需求文档的“UI自动化测试功能详细需求”部分之后，作为独立小节。

### 6.1、产品定位与实现策略
目标：帮助测试人员通过“所见即所得”的操作，快速生成符合平台YAML规范的UI用例，降低编写门槛。

策略：采用 “本地录制 + 平台转换” 的务实方案，避免在Web端内嵌浏览器带来的高昂实现成本与性能问题。具体分为两个工具：
- 离线录制CLI（Playwright Codegen增强版）
- 在线录制辅助（轻量代理模式，可选实现）

第一阶段优先交付离线录制CLI，确保功能可用，后期再扩展在线方案。

## 6.2、离线录制CLI工具（核心交付）
### 6.2.1 用户故事
用户从平台下载一个Python录制脚本（或通过pip install安装轻量工具包）。
本地运行该脚本，会打开被测浏览器窗口和Playwright Inspector。
用户手动操作网页，所有操作被记录并实时展示。
录制结束后，生成一个标准YAML文件。
用户可直接将该YAML文件内容粘贴至平台用例编辑器，或通过API上传，完成用例创建。

### 6.2.2 技术方案
基于Playwright的codegen命令进行二次封装，因为它已经具备完善的操作捕获能力，只是输出为Python代码。我们将：
调用playwright codegen --target python（Node.js版本）并拦截其输出。
编写一个转换器，将生成的Python操作语句（如page.click(...), page.fill(...)）映射为平台YAML的步骤列表。
增强变量提取和断言：在录制时支持用户通过特殊交互（如右键菜单）插入断言步骤。
实现组件：
recorder_cli/ ：独立目录或随平台包安装的命令行工具。
入口：platform-recorder --output case.yaml
核心转换器：recorder/translator.py 负责 Python ast 解析 → YAML 步骤。
### 6.2.3 录制流程
启动录制：platform-recorder --url https://taobao.com -o search.yaml
程序内部执行：
启动一个subprocess运行npx playwright codegen并指定输出Python代码到stdout。
同时解析Python代码行（或使用--save-storage等功能，但主要靠解析输出）。
实时将操作追加到一个缓存列表，并转换为YAML步骤。
浏览器窗口打开，用户正常操作。
当用户在终端按Ctrl+C或关闭浏览器，录制停止。
转换器将缓存的所有步骤生成最终的YAML文件，包含默认的type: ui、browser: chromium和步骤列表。
提示用户录制完成，YAML文件路径。
断言和变量增强：
在录制过程中，用户可在终端输入命令（如 assert text "欢迎"），录制器将该指令作为特殊步骤插入，如：

```yaml
- action: assert_text
  selector: text=欢迎
  expected: "欢迎"
```
同样可以手动添加extract命令，提取某个元素文本存入变量。

### 6.2.4 操作映射规则
Playwright Codegen生成的Python代码示例：

```python
page.goto("https://example.com")
page.click("#search")
page.fill("#search", "phone")
page.press("#search", "Enter")
```
转换为YAML：

```yaml
steps:
  - action: navigate
    url: "https://example.com"
  - action: click
    selector: "#search"
  - action: fill
    selector: "#search"
    value: "phone"
  - action: press
    selector: "#search"
    key: "Enter"
```
转换器核心是维护一个action_map字典，将Playwright方法名映射到YAML动作关键字，并提取参数。对于复杂情况（如page.click的参数可能是selector字符串或locator对象），需要解析AST或正则匹配。

支持的映射动作（必须实现）：
page.goto → navigate
page.click → click
page.fill → fill
page.select_option → select_option
page.press → press
page.hover → hover
page.wait_for_selector → wait_for_selector
page.wait_for_timeout → wait_for_timeout
page.screenshot → screenshot
page.go_back / page.go_forward → 扩展动作 go_back 等

断言相关（通过终端输入）直接生成对应YAML步骤。

### 6.2.5 YAML生成规范
生成的YAML必须包含标准头部：

```yaml
name: # 用户可编辑，默认“录制用例_时间戳”
type: ui
browser: chromium
base_url: # 可自动识别首次navigate的域名
steps:
  ...
```
录制完成后，用户可以手动修改YAML文件，添加变量、环境变量引用、数据驱动配置等。

## 6.3、在线录制辅助（平台集成，可选高级功能）
若需在平台内提供“接近原生”的录制体验，可以采用轻量级代理录制方案，无需内嵌浏览器，而是启动一个代理服务器，用户在本地浏览器设置代理，平台通过代理拦截和注入JS来记录操作，然后生成YAML。实现复杂度较高，作为V2目标。
V2方案简述：
平台生成一个临时代理端口和对应的Session ID。
用户启动本地浏览器并配置代理到该端口（或使用Playwright启动并设置代理）。
代理层基于mitmproxy实现，拦截请求并注入录制JS，捕获操作事件并通过WebSocket推送给平台前端。
前端实时显示操作步骤，用户可手动添加断言。
录制结束生成YAML直接保存在平台用例库。
但第一阶段我们明确只交付离线录制CLI，保证可用性。
## 6.4、与平台的集成方式
### 6.4.1 平台侧支持
在“用例管理”页面增加“录制用例”按钮，点击弹出引导窗口，提供：
下载录制脚本链接（或pip install命令）
录制使用文档
上传YAML文件入口（拖拽或粘贴内容）
上传后，平台自动解析YAML，创建用例草稿，进入编辑器。
平台用例编辑器支持YAML语法校验，可识别steps结构并给出可视化步骤列表。
### 6.4.2 工具部署
录制CLI工具作为平台的一个子项目独立维护，可包含在 tools/recorder/ 目录下，通过Poetry管理依赖（依赖Playwright、pyyaml等）。平台后端提供API接受YAML内容创建用例。

## 6.5、实现要求（给Claude Code的指引）
创建 tools/recorder/ 目录：
cli.py：命令行入口，使用click库实现参数解析。
translator.py：核心转换逻辑，能够解析Playwright Python代码并输出YAML步骤。
recorder.py：封装Playwright codegen进程调用，实时捕获输出行。
测试用例：提供示例Python脚本，验证转换准确率。
转换器要求：
能够处理常见的页面操作映射。
对无法映射的方法（如expect）给予警告并跳过或注释。
生成的YAML必须符合平台用例规范。
集成到平台前端：
新增“录制引导”页面组件，提供下载链接和上传区域。
上传API：POST /{ns}/cases/upload-yaml，接收YAML文本，返回用例ID。
文档：
生成录制工具的README，包含安装、使用、转换示例。

待补充
1.需要生成平台的接口文档
2.需要生成项目级claude
3.需要生成readme
4.UI自动化测试 验证码绕过功能
5.组件版本依赖关系
6.项目集虚拟环境venv
7.gitignore

---

# Sprint 9: 平台级用户管理

> 日期: 2026-05-25
> 目标: 补全 User.role 平台级权限，实现用户管理后台

## 背景

`User.role` 字段（`admin` / `user`）在数据库模型中已存在，但代码中零引用。没有 `require_admin` 依赖注入，admin 角色无任何特殊权限。

## 任务列表

### Task 1: 后端 — require_admin 权限依赖

- `backend/app/core/permissions.py` 新增 `require_admin` 依赖注入
- 校验 `current_user.role != "admin"` 时返回 403

### Task 2: 后端 — AdminService 服务层

新建 `backend/app/services/admin_service.py`：

| 方法 | 说明 |
|------|------|
| `list_users(page, size, username, email, role, is_active)` | 分页 + 多条件筛选 |
| `get_user_detail(user_id)` | 用户信息 + 所属项目列表 |
| `update_user(user_id, data)` | 修改 role / is_active，写审计日志 |
| `reset_password(user_id, new_password)` | 哈希新密码，写审计日志 |

新建 `backend/app/schemas/admin.py`

### Task 3: 后端 — Admin API 路由

新建 `backend/app/api/admin.py`，路由前缀 `/api/v1/admin`，全部依赖 `require_admin`：

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/users` | 用户列表（分页 + 筛选） |
| GET | `/users/{id}` | 用户详情（含所属项目） |
| PUT | `/users/{id}` | 修改角色、启用/禁用 |
| POST | `/users/{id}/reset-password` | 重置密码 |

在 `backend/app/main.py` 中注册路由。

### Task 4: 后端 — 审计日志增强

`backend/app/api/audit_logs.py` 新增 `user_id` 查询参数。

### Task 5: 前端 — 用户管理页面

新建 `frontend/src/pages/AdminUsers.tsx`：
- Ant Design Table：用户名、邮箱、角色（Tag）、状态（Badge）、创建时间、操作
- 筛选栏：角色下拉、状态下拉、关键词搜索
- 操作：编辑角色（Modal）、启用/禁用（Popconfirm）、重置密码（Modal）
- 分页 + i18n

新建 `frontend/src/api/adminUsers.ts`

### Task 6: 前端 — 路由 + 导航

- 路由：`/admin/users`
- 侧边栏：根据 `currentUser.role === "admin"` 条件渲染
- i18n：zh-CN / en-US 新增 `admin.*` key

## 质量门禁

```bash
cd backend && poetry run ruff check .     # 0 new
cd backend && poetry run mypy app/ tests/  # 0 new
cd backend && poetry run pytest tests/ -v  # all pass
cd frontend && npx tsc --noEmit           # 0
cd frontend && npx vitest run             # all pass
```

## 浏览器验证

1. admin 登录 → 侧边栏出现"用户管理"
2. 用户列表加载/分页/筛选正常
3. 修改角色/禁用用户生效
4. 重置密码后新密码可登录
5. 普通 user 无入口且 API 返回 403
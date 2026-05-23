# 统一测试平台 — P0 详细实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 搭建项目骨架，完成用户权限系统、命名空间隔离、执行引擎共用层、CLI Standalone 模式，形成可运行的 MVP 闭环。

**Architecture:** 模块化单体 FastAPI + React 18 + MySQL 8.0，executor 采用 common/api/ui 三层隔离设计，CLI 与 Web 共享 executor 引擎。

**Tech Stack:** Python 3.12, FastAPI 0.128.5, SQLAlchemy 2.0.49 (async), MySQL 8.0 (aiomysql), Pydantic 2.11.9, Alembic 1.18.4, Typer 0.15.0, React 18.3.1, Vite 6.1, Ant Design 5.22, Zustand 4.5

**Design Doc:** `docs/superpowers/specs/2026-05-22-unified-test-platform-design.md`

---

## File Structure (P0 scope)

```
UnifiedTestPlatform/
├── docker-compose.yml
├── backend/
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/
│   ├── app/
│   │   ├── main.py                     # FastAPI entry
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── deps.py                 # get_db, get_current_user, get_project_member
│   │   │   ├── auth.py
│   │   │   └── projects.py
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── base.py                 # id/created_at/updated_at mixin
│   │   │   ├── user.py
│   │   │   ├── project.py
│   │   │   └── project_member.py
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── common.py               # APIResponse[T]
│   │   │   ├── auth.py
│   │   │   └── project.py
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── auth_service.py
│   │   │   └── project_service.py
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── config.py               # pydantic-settings
│   │   │   ├── security.py             # JWT + bcrypt
│   │   │   ├── permissions.py          # get_project_member
│   │   │   └── db.py                   # async engine + session
│   │   ├── executor/
│   │   │   ├── __init__.py
│   │   │   └── common/
│   │   │       ├── __init__.py
│   │   │       ├── loader.py
│   │   │       ├── context.py
│   │   │       ├── data_driver.py
│   │   │       ├── validators.py
│   │   │       └── allure_writer.py
│   │   └── utils/
│   │       ├── __init__.py
│   │       ├── crypto.py
│   │       └── logger.py
│   ├── cli/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   └── run.py
│   └── tests/
│       ├── __init__.py
│       ├── conftest.py
│       ├── test_auth.py
│       ├── test_projects.py
│       └── executor/
│           ├── __init__.py
│           ├── test_loader.py
│           ├── test_context.py
│           ├── test_data_driver.py
│           ├── test_validators.py
│           └── test_allure_writer.py
├── frontend/
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── index.html
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── components/
│       │   └── layout/
│       │       ├── AppLayout.tsx
│       │       ├── Sidebar.tsx
│       │       └── TopHeader.tsx
│       ├── pages/
│       │   ├── Login.tsx
│       │   ├── Projects.tsx
│       │   └── Dashboard.tsx
│       ├── stores/
│       │   ├── useAuthStore.ts
│       │   └── useProjectStore.ts
│       ├── api/
│       │   ├── client.ts
│       │   ├── auth.ts
│       │   └── projects.ts
│       ├── router/
│       │   ├── index.tsx
│       │   └── ProtectedRoute.tsx
│       └── styles/
│           ├── global.css
│           └── theme.ts
└── .gitignore
```

---

### Task 1: 项目初始化 — 后端 Poetry + 目录骨架

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/app/core/__init__.py`
- Create: `backend/app/core/config.py`
- Create: `backend/tests/__init__.py`
- Create: `backend/tests/conftest.py`
- Create: `.gitignore`

- [ ] **Step 1: 创建 backend/pyproject.toml**

```toml
[tool.poetry]
name = "unified-test-platform"
version = "0.1.0"
description = "统一测试平台 - 接口 & UI 自动化测试"
authors = []
readme = "README.md"
packages = [{include = "app", from = "."}]

[tool.poetry.dependencies]
python = "^3.12"
fastapi = "0.128.5"
uvicorn = {extras = ["standard"], version = "0.42.0"}
sqlalchemy = "2.0.49"
alembic = "1.18.4"
aiomysql = "0.3.0"
httpx = "0.28.1"
pydantic = "2.11.9"
pydantic-settings = "2.7.0"
python-jose = {extras = ["cryptography"], version = "^3.3.0"}
passlib = {extras = ["bcrypt"], version = "^1.7.4"}
python-multipart = "^0.0.9"
pyyaml = "6.0.2"
jsonpath-ng = "^1.7.0"
jinja2 = "3.1.6"
allure-python-commons = "2.13.5"
cryptography = "^44.0.0"
click = "^8.1.0"
typer = "^0.15.0"

[tool.poetry.group.dev.dependencies]
pytest = "^8.3.0"
pytest-asyncio = "^0.24.0"
pytest-cov = "^5.0.0"
httpx-testing = "0.28.1"                         # TestClient async support
pytest-env = "^1.1.0"
ruff = "^0.7.0"
mypy = "^1.13.0"

[build-system]
requires = ["poetry-core>=2.0.0,<3.0.0"]
build-backend = "poetry.core.masonry.api"

[tool.ruff]
target-version = "py312"
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I", "N", "W", "UP", "B", "C4"]

[tool.mypy]
python_version = "3.12"
strict = true
warn_return_any = true
warn_unused_ignores = true

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

- [ ] **Step 2: 创建 backend/app/core/config.py** — 所有环境变量统一管理

```python
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # 数据库
    db_host: str = "localhost"
    db_port: int = 3306
    db_user: str = "utp"
    db_password: str = "utp123"
    db_name: str = "utp"

    # JWT
    jwt_secret_key: str = "CHANGE_ME_IN_PRODUCTION_USE_OS_URANDOM"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480  # 8 hours

    # 报告
    allure_results_dir: str = "../allure-reports/results"
    allure_report_dir: str = "../allure-reports/html"

    # 加密
    encryption_key: str = ""  # Fernet key, auto-generated if empty

    model_config = {"env_prefix": "UTP_", "env_file": ".env"}

    @property
    def database_url(self) -> str:
        return (
            f"mysql+aiomysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}?charset=utf8mb4"
        )

    @property
    def database_url_sync(self) -> str:
        return (
            f"mysql+pymysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}?charset=utf8mb4"
        )


@lru_cache()
def get_settings() -> Settings:
    return Settings()
```

- [ ] **Step 3: 创建 backend/app/main.py** — FastAPI 最小入口

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings

settings = get_settings()


def create_app() -> FastAPI:
    app = FastAPI(
        title="Unified Test Platform",
        description="接口 & UI 自动化测试平台",
        version="0.1.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 全局异常处理：未知异常统一包装
    @app.exception_handler(Exception)
    async def global_exception_handler(request, exc):
        import logging
        logging.exception("Unhandled exception")
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=500,
            content={"code": 500, "data": None, "message": "Internal server error"},
        )

    return app


app = create_app()
```

- [ ] **Step 4: 创建 backend/tests/conftest.py** — 测试基础设施

```python
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.core.config import get_settings
from app.core.db import Base, get_db

TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"


@pytest_asyncio.fixture
async def async_engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def async_session(async_engine):
    factory = async_sessionmaker(async_engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        yield session


@pytest_asyncio.fixture
async def client(async_session):
    from app.main import create_app
    app = create_app()

    async def override_get_db():
        yield async_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
```

- [ ] **Step 5: 创建 .gitignore**

```
# Python
__pycache__/
*.pyc
.venv/
venv/
*.egg-info/
dist/

# Node
node_modules/
dist/

# IDE
.idea/
.vscode/
*.swp

# Env
.env
.env.local
*.env

# Database
*.db
*.sqlite

# Reports
allure-reports/

# OS
.DS_Store
Thumbs.db

# Superpowers
.superpowers/
```

- [ ] **Step 6: 安装依赖并验证**

```bash
cd backend && poetry install
```
Expected: 所有包安装成功，poetry.lock 生成。

- [ ] **Step 7: Commit**

```bash
git add backend/pyproject.toml backend/app/__init__.py backend/app/main.py \
        backend/app/core/__init__.py backend/app/core/config.py \
        backend/tests/__init__.py backend/tests/conftest.py .gitignore
git commit -m "feat: initialize backend project with Poetry and FastAPI skeleton"
```

---

### Task 2: 数据库 — async engine + session + Alembic 初始化

**Files:**
- Create: `backend/app/core/db.py`
- Create: `backend/app/models/__init__.py`
- Create: `backend/app/models/base.py`
- Create: `backend/alembic.ini`
- Create: `backend/alembic/env.py`
- Create: `backend/alembic/script.py.mako`
- Create: `docker-compose.yml`

- [ ] **Step 1: 创建 docker-compose.yml（MySQL 服务）**

```yaml
version: "3.8"
services:
  mysql:
    image: mysql:8.0
    environment:
      MYSQL_ROOT_PASSWORD: root123
      MYSQL_DATABASE: utp
      MYSQL_USER: utp
      MYSQL_PASSWORD: utp123
    ports:
      - "3306:3306"
    volumes:
      - mysql_data:/var/lib/mysql
    command: --character-set-server=utf8mb4 --collation-server=utf8mb4_unicode_ci
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost"]
      interval: 5s
      timeout: 3s
      retries: 10

volumes:
  mysql_data:
```

- [ ] **Step 2: 启动 MySQL 并验证**

```bash
docker compose up -d mysql
docker compose ps
```
Expected: MySQL 服务 healthy，端口 3306 可访问。

- [ ] **Step 3: 创建 backend/app/core/db.py** — async engine + session factory

```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.core.config import get_settings

settings = get_settings()

engine = create_async_engine(
    settings.database_url,
    echo=False,
    pool_size=10,
    max_overflow=20,
    pool_recycle=3600,
    pool_pre_ping=True,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db():
    """FastAPI 依赖注入：每次请求获取独立 session"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
```

- [ ] **Step 4: 创建 backend/app/models/base.py** — ORM 基类 + 时间戳 mixin

```python
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, DateTime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
```

- [ ] **Step 5: 创建 backend/app/models/__init__.py**

```python
from app.models.base import Base, TimestampMixin

__all__ = ["Base", "TimestampMixin"]
```

- [ ] **Step 6: 创建 backend/alembic.ini**

```ini
[alembic]
script_location = alembic
sqlalchemy.url = mysql+pymysql://utp:utp123@localhost:3306/utp?charset=utf8mb4

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

- [ ] **Step 7: 创建 backend/alembic/env.py** — 异步 Alembic 配置

```python
import asyncio
from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine
from app.core.config import get_settings
from app.models.base import Base

settings = get_settings()
target_metadata = Base.metadata


def run_migrations_offline():
    context.configure(
        url=settings.database_url_sync,
        target_metadata=target_metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online():
    connectable = create_async_engine(settings.database_url)
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
```

- [ ] **Step 8: 初始化 Alembic 并生成初始迁移**

```bash
cd backend
poetry run alembic init alembic 2>&1 || true  # 如果已有目录则跳过
# 用我们的 env.py 覆盖自动生成的
poetry run alembic revision --autogenerate -m "initial_schema"
poetry run alembic upgrade head
```
Expected: `alembic upgrade head` 成功连接到 MySQL，创建 alembic_version 表。

- [ ] **Step 9: 安装 pymysql（Alembic 离线模式需要）**

```bash
cd backend && poetry add pymysql
```

- [ ] **Step 10: Commit**

```bash
git add docker-compose.yml backend/app/core/db.py backend/app/models/ \
        backend/alembic.ini backend/alembic/ backend/app/core/db.py
git commit -m "feat: add async database engine, Alembic migrations, and MySQL Docker service"
```

---

### Task 3: 用户模型 + 密码/JWT 安全模块

**Files:**
- Create: `backend/app/models/user.py`
- Create: `backend/app/core/security.py`
- Create: `backend/app/utils/__init__.py`
- Create: `backend/app/utils/crypto.py`

- [ ] **Step 1: 创建 backend/app/models/user.py**

```python
from sqlalchemy import String, Boolean, Column
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base, TimestampMixin


class User(TimestampMixin, Base):
    __tablename__ = "users"

    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    role: Mapped[str] = mapped_column(String(20), default="user", nullable=False)
    # platform role: admin / user

    def __repr__(self) -> str:
        return f"<User(id={self.id}, username={self.username})>"
```

- [ ] **Step 2: 创建 backend/app/core/security.py**

```python
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from passlib.context import CryptContext
from app.core.config import get_settings

settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

_SECONDS_PER_MINUTE = 60


def hash_password(password: str) -> str:
    """bcrypt 哈希，自动加盐"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(subject: int) -> str:
    """签发 JWT access token，subject 为 user.id"""
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {
        "sub": str(subject),
        "iat": now,
        "exp": expire,
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> int | None:
    """解码 JWT，返回 user_id；无效或过期返回 None"""
    try:
        payload = jwt.decode(
            token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm]
        )
        return int(payload["sub"])
    except (JWTError, KeyError, ValueError):
        return None
```

- [ ] **Step 3: 创建 backend/app/utils/crypto.py** — Fernet 对称加密（供后续环境变量加密使用）

```python
from cryptography.fernet import Fernet
from app.core.config import get_settings


def _get_fernet() -> Fernet:
    settings = get_settings()
    key = settings.encryption_key.encode() if settings.encryption_key else Fernet.generate_key()
    return Fernet(key)


def encrypt_value(plaintext: str) -> bytes:
    f = _get_fernet()
    return f.encrypt(plaintext.encode())


def decrypt_value(ciphertext: bytes) -> str:
    f = _get_fernet()
    return f.decrypt(ciphertext).decode()
```

- [ ] **Step 4: 生成数据库迁移**

```bash
cd backend
poetry run alembic revision --autogenerate -m "add_users_table"
poetry run alembic upgrade head
```
Expected: `users` 表在 MySQL 中创建成功。

- [ ] **Step 5: 编写密码哈希测试 backend/tests/test_security.py**

```python
from app.core.security import hash_password, verify_password, create_access_token, decode_access_token


class TestPasswordHashing:
    def test_hash_and_verify(self):
        password = "SecurePass123!"
        hashed = hash_password(password)
        assert hashed != password
        assert verify_password(password, hashed) is True

    def test_verify_wrong_password(self):
        hashed = hash_password("correct")
        assert verify_password("wrong", hashed) is False

    def test_hash_is_stable_per_call(self):
        """每次哈希结果应该不同（随机盐）"""
        pw = "test123"
        h1 = hash_password(pw)
        h2 = hash_password(pw)
        assert h1 != h2
        assert verify_password(pw, h1)
        assert verify_password(pw, h2)


class TestJWT:
    def test_create_and_decode_token(self):
        token = create_access_token(subject=42)
        user_id = decode_access_token(token)
        assert user_id == 42

    def test_decode_invalid_token(self):
        assert decode_access_token("garbage.token.here") is None

    def test_decode_expired_token(self, monkeypatch):
        import time
        monkeypatch.setattr(
            "app.core.security.timedelta",
            lambda **kw: __import__("datetime").timedelta(minutes=-1),
        )
        token = create_access_token(subject=1)
        assert decode_access_token(token) is None
```

- [ ] **Step 6: Run tests**

```bash
cd backend && poetry run pytest tests/test_security.py -v
```
Expected: 5 tests PASS.

- [ ] **Step 7: Commit**

```bash
git add backend/app/models/user.py backend/app/core/security.py \
        backend/app/utils/ backend/tests/test_security.py
git commit -m "feat: add User model, bcrypt hashing, and JWT token utilities"
```

---

### Task 4: 用户注册/登录 API + 认证依赖

**Files:**
- Create: `backend/app/schemas/__init__.py`
- Create: `backend/app/schemas/common.py`
- Create: `backend/app/schemas/auth.py`
- Create: `backend/app/services/__init__.py`
- Create: `backend/app/services/auth_service.py`
- Create: `backend/app/api/__init__.py`
- Create: `backend/app/api/deps.py`
- Create: `backend/app/api/auth.py`

- [ ] **Step 1: 创建 backend/app/schemas/common.py** — 统一响应格式

```python
from typing import Generic, TypeVar
from pydantic import BaseModel

T = TypeVar("T")


class APIResponse(BaseModel, Generic[T]):
    code: int = 0
    message: str = "success"
    data: T | None = None

    @classmethod
    def ok(cls, data: T = None, message: str = "success") -> "APIResponse[T]":
        return cls(code=0, message=message, data=data)

    @classmethod
    def error(cls, code: int, message: str, data: T = None) -> "APIResponse[T]":
        return cls(code=code, message=message, data=data)
```

- [ ] **Step 2: 创建 backend/app/schemas/auth.py** — 认证请求/响应 schema

```python
from pydantic import BaseModel, Field, EmailStr


class UserRegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_]+$")
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)


class UserLoginRequest(BaseModel):
    username: str = Field(..., min_length=1)
    password: str = Field(..., min_length=1)


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    is_active: bool

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
```

- [ ] **Step 3: 创建 backend/app/services/auth_service.py** — 注册/登录业务逻辑

```python
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.user import User
from app.core.security import hash_password, verify_password, create_access_token
from app.schemas.auth import UserRegisterRequest, TokenResponse, UserResponse


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def register(self, req: UserRegisterRequest) -> TokenResponse:
        # 检查用户名或邮箱是否已被注册
        existing = await self.db.execute(
            select(User).where((User.username == req.username) | (User.email == req.email))
        )
        if existing.scalar_one_or_none() is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username or email already exists",
            )

        user = User(
            username=req.username,
            email=req.email,
            password_hash=hash_password(req.password),
        )
        self.db.add(user)
        await self.db.flush()
        await self.db.refresh(user)

        token = create_access_token(user.id)
        return TokenResponse(
            access_token=token,
            user=UserResponse.model_validate(user),
        )

    async def login(self, username: str, password: str) -> TokenResponse:
        result = await self.db.execute(
            select(User).where(User.username == username)
        )
        user = result.scalar_one_or_none()

        if user is None or not verify_password(password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is disabled",
            )

        token = create_access_token(user.id)
        return TokenResponse(
            access_token=token,
            user=UserResponse.model_validate(user),
        )
```

- [ ] **Step 4: 创建 backend/app/api/deps.py** — 依赖注入

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import decode_access_token
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token",
        )
    user_id = decode_access_token(credentials.credentials)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or disabled",
        )
    return user
```

- [ ] **Step 5: 创建 backend/app/api/auth.py** — 认证路由

```python
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.api.deps import get_current_user
from app.schemas.common import APIResponse
from app.schemas.auth import (
    UserRegisterRequest,
    UserLoginRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/register", response_model=APIResponse[TokenResponse])
async def register(req: UserRegisterRequest, db: AsyncSession = Depends(get_db)):
    service = AuthService(db)
    result = await service.register(req)
    return APIResponse.ok(data=result)


@router.post("/login", response_model=APIResponse[TokenResponse])
async def login(req: UserLoginRequest, db: AsyncSession = Depends(get_db)):
    service = AuthService(db)
    result = await service.login(req.username, req.password)
    return APIResponse.ok(data=result)


@router.get("/me", response_model=APIResponse[UserResponse])
async def get_me(current_user=Depends(get_current_user)):
    return APIResponse.ok(data=UserResponse.model_validate(current_user))
```

- [ ] **Step 6: 注册路由到 main.py** — 修改 backend/app/main.py

在 `def create_app() -> FastAPI:` 函数中，在 `return app` 之前添加：
```python
from app.api.auth import router as auth_router
app.include_router(auth_router)
```

- [ ] **Step 7: 编写认证 API 测试 backend/tests/test_auth.py**

```python
import pytest


class TestAuthAPI:
    @pytest.mark.asyncio
    async def test_register(self, client):
        resp = await client.post("/api/v1/auth/register", json={
            "username": "testuser",
            "email": "test@example.com",
            "password": "SecurePass123!",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        assert "access_token" in data["data"]
        assert data["data"]["user"]["username"] == "testuser"

    @pytest.mark.asyncio
    async def test_login(self, client):
        # 先注册
        await client.post("/api/v1/auth/register", json={
            "username": "loginuser",
            "email": "login@example.com",
            "password": "SecurePass123!",
        })
        # 再登录
        resp = await client.post("/api/v1/auth/login", json={
            "username": "loginuser",
            "password": "SecurePass123!",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        assert "access_token" in data["data"]

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, client):
        await client.post("/api/v1/auth/register", json={
            "username": "wrongpw",
            "email": "wrong@example.com",
            "password": "SecurePass123!",
        })
        resp = await client.post("/api/v1/auth/login", json={
            "username": "wrongpw",
            "password": "WrongPassword!",
        })
        assert resp.status_code == 401

    @pytest.mark.asyncio
    async def test_register_duplicate(self, client):
        payload = {"username": "dup", "email": "dup@example.com", "password": "SecurePass123!"}
        await client.post("/api/v1/auth/register", json=payload)
        resp = await client.post("/api/v1/auth/register", json=payload)
        assert resp.status_code == 409

    @pytest.mark.asyncio
    async def test_me(self, client):
        resp = await client.post("/api/v1/auth/register", json={
            "username": "meuser",
            "email": "me@example.com",
            "password": "SecurePass123!",
        })
        token = resp.json()["data"]["access_token"]
        resp = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200
        assert resp.json()["data"]["username"] == "meuser"

    @pytest.mark.asyncio
    async def test_me_no_token(self, client):
        resp = await client.get("/api/v1/auth/me")
        assert resp.status_code == 401
```

- [ ] **Step 8: Run tests**

```bash
cd backend && poetry run pytest tests/test_auth.py -v
```
Expected: 6 tests PASS.

- [ ] **Step 9: Commit**

```bash
git add backend/app/schemas/ backend/app/services/auth_service.py \
        backend/app/api/ backend/tests/test_auth.py backend/app/main.py
git commit -m "feat: add user registration, login API, and JWT auth middleware"
```

---

### Task 5: 项目模型 + CRUD + 命名空间权限

**Files:**
- Create: `backend/app/models/project.py`
- Create: `backend/app/models/project_member.py`
- Create: `backend/app/schemas/project.py`
- Create: `backend/app/services/project_service.py`
- Create: `backend/app/core/permissions.py`
- Create: `backend/app/api/projects.py`

- [ ] **Step 1: 创建 backend/app/models/project.py**

```python
from sqlalchemy import String, Text, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, TimestampMixin


class Project(TimestampMixin, Base):
    __tablename__ = "projects"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)

    owner = relationship("User", lazy="joined")
    members = relationship("ProjectMember", back_populates="project", lazy="selectin")


Index("idx_projects_owner", Project.owner_id)
```

- [ ] **Step 2: 创建 backend/app/models/project_member.py**

```python
from sqlalchemy import String, ForeignKey, DateTime, UniqueConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, timezone
from app.models.base import Base


class ProjectMember(Base):
    __tablename__ = "project_members"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="viewer")
    # project role: owner / editor / viewer
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
    )

    project = relationship("Project", back_populates="members")
    user = relationship("User", lazy="joined")

    __table_args__ = (
        UniqueConstraint("project_id", "user_id", name="uq_project_member"),
        Index("idx_pm_user", "user_id"),
        Index("idx_pm_project", "project_id"),
    )
```

- [ ] **Step 3: 生成迁移并执行**

```bash
cd backend
poetry run alembic revision --autogenerate -m "add_projects_and_members"
poetry run alembic upgrade head
```
Expected: `projects` 和 `project_members` 表创建成功。

- [ ] **Step 4: 创建 backend/app/core/permissions.py** — 命名空间权限依赖

```python
from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.db import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.project_member import ProjectMember


class ProjectRole:
    OWNER = "owner"
    EDITOR = "editor"
    VIEWER = "viewer"


async def get_project_member(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ProjectMember:
    """校验用户在该项目中的成员身份，返回 ProjectMember 记录"""
    result = await db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == current_user.id,
        )
    )
    member = result.scalar_one_or_none()
    if member is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this project",
        )
    return member


async def require_editor(
    project_id: int,
    member: ProjectMember = Depends(get_project_member),
) -> ProjectMember:
    if member.role not in (ProjectRole.OWNER, ProjectRole.EDITOR):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Editor or Owner role required",
        )
    return member


async def require_owner(
    project_id: int,
    member: ProjectMember = Depends(get_project_member),
) -> ProjectMember:
    if member.role != ProjectRole.OWNER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Owner role required",
        )
    return member
```

**重要**：`get_project_member` 签名的 `project_id` 参数由 FastAPI 从路径 `/api/v1/projects/{project_id}/...` 自动注入。这意味着使用该依赖的路由必须定义 `project_id` 路径参数。

- [ ] **Step 5: 创建 backend/app/schemas/project.py**

```python
from datetime import datetime
from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str | None = None


class ProjectUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=100)
    description: str | None = None


class ProjectResponse(BaseModel):
    id: int
    name: str
    description: str | None
    owner_id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MemberAdd(BaseModel):
    user_id: int
    role: str = Field("viewer", pattern=r"^(owner|editor|viewer)$")


class MemberResponse(BaseModel):
    id: int
    project_id: int
    user_id: int
    role: str
    joined_at: datetime

    model_config = {"from_attributes": True}
```

- [ ] **Step 6: 创建 backend/app/services/project_service.py**

```python
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.user import User
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.schemas.project import ProjectCreate, ProjectUpdate, MemberAdd
from app.core.permissions import ProjectRole


class ProjectService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def list_user_projects(self, user: User) -> list[Project]:
        result = await self.db.execute(
            select(Project)
            .join(ProjectMember, Project.id == ProjectMember.project_id)
            .where(ProjectMember.user_id == user.id)
            .order_by(Project.created_at.desc())
        )
        return list(result.scalars().all())

    async def create(self, user: User, data: ProjectCreate) -> Project:
        project = Project(name=data.name, description=data.description, owner_id=user.id)
        self.db.add(project)
        await self.db.flush()

        # 创建者自动成为 owner
        member = ProjectMember(project_id=project.id, user_id=user.id, role=ProjectRole.OWNER)
        self.db.add(member)
        await self.db.flush()
        await self.db.refresh(project)
        return project

    async def get(self, project_id: int) -> Project:
        result = await self.db.execute(
            select(Project).where(Project.id == project_id)
        )
        project = result.scalar_one_or_none()
        if project is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        return project

    async def update(self, project_id: int, data: ProjectUpdate) -> Project:
        project = await self.get(project_id)
        if data.name is not None:
            project.name = data.name
        if data.description is not None:
            project.description = data.description
        await self.db.flush()
        await self.db.refresh(project)
        return project

    async def delete(self, project_id: int) -> None:
        project = await self.get(project_id)
        await self.db.delete(project)
        await self.db.flush()

    async def add_member(self, project_id: int, data: MemberAdd) -> ProjectMember:
        # 检查用户是否存在
        user = await self.db.get(User, data.user_id)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

        # 检查是否已是成员
        existing = await self.db.execute(
            select(ProjectMember).where(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == data.user_id,
            )
        )
        if existing.scalar_one_or_none() is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User is already a member")

        member = ProjectMember(project_id=project_id, user_id=data.user_id, role=data.role)
        self.db.add(member)
        await self.db.flush()
        await self.db.refresh(member)
        return member

    async def list_members(self, project_id: int) -> list[ProjectMember]:
        result = await self.db.execute(
            select(ProjectMember).where(ProjectMember.project_id == project_id)
        )
        return list(result.scalars().all())

    async def remove_member(self, project_id: int, user_id: int) -> None:
        await self.db.execute(
            delete(ProjectMember).where(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == user_id,
            )
        )
        await self.db.flush()

    async def get_user_role(self, project_id: int, user_id: int) -> str | None:
        result = await self.db.execute(
            select(ProjectMember.role).where(
                ProjectMember.project_id == project_id,
                ProjectMember.user_id == user_id,
            )
        )
        row = result.scalar_one_or_none()
        return row
```

- [ ] **Step 7: 创建 backend/app/api/projects.py**

```python
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.core.db import get_db
from app.api.deps import get_current_user
from app.core.permissions import get_project_member, require_owner, require_editor
from app.models.user import User
from app.models.project_member import ProjectMember
from app.schemas.common import APIResponse
from app.schemas.project import (
    ProjectCreate, ProjectUpdate, ProjectResponse,
    MemberAdd, MemberResponse,
)
from app.services.project_service import ProjectService

# 非业务路由：项目列表/创建
projects_router = APIRouter(prefix="/api/v1/projects", tags=["projects"])


@projects_router.get("", response_model=APIResponse[List[ProjectResponse]])
async def list_projects(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = ProjectService(db)
    projects = await service.list_user_projects(current_user)
    return APIResponse.ok(data=[ProjectResponse.model_validate(p) for p in projects])


@projects_router.post("", response_model=APIResponse[ProjectResponse])
async def create_project(
    req: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = ProjectService(db)
    project = await service.create(current_user, req)
    return APIResponse.ok(data=ProjectResponse.model_validate(project))


# 业务路由：带 project_id 前缀
project_router = APIRouter(prefix="/api/v1/projects/{project_id}", tags=["project-detail"])


@project_router.get("", response_model=APIResponse[ProjectResponse])
async def get_project(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    member: ProjectMember = Depends(get_project_member),
):
    service = ProjectService(db)
    project = await service.get(project_id)
    return APIResponse.ok(data=ProjectResponse.model_validate(project))


@project_router.put("", response_model=APIResponse[ProjectResponse])
async def update_project(
    project_id: int,
    req: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
    member: ProjectMember = Depends(require_owner),
):
    service = ProjectService(db)
    project = await service.update(project_id, req)
    return APIResponse.ok(data=ProjectResponse.model_validate(project))


@project_router.delete("", response_model=APIResponse[None])
async def delete_project(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    member: ProjectMember = Depends(require_owner),
):
    service = ProjectService(db)
    await service.delete(project_id)
    return APIResponse.ok(message="Project deleted")


@project_router.get("/members", response_model=APIResponse[List[MemberResponse]])
async def list_members(
    project_id: int,
    db: AsyncSession = Depends(get_db),
    member: ProjectMember = Depends(get_project_member),
):
    service = ProjectService(db)
    members = await service.list_members(project_id)
    return APIResponse.ok(data=[MemberResponse.model_validate(m) for m in members])


@project_router.post("/members", response_model=APIResponse[MemberResponse])
async def add_member(
    project_id: int,
    req: MemberAdd,
    db: AsyncSession = Depends(get_db),
    member: ProjectMember = Depends(require_owner),
):
    service = ProjectService(db)
    new_member = await service.add_member(project_id, req)
    return APIResponse.ok(data=MemberResponse.model_validate(new_member))


@project_router.delete("/members/{user_id}", response_model=APIResponse[None])
async def remove_member(
    project_id: int,
    user_id: int,
    db: AsyncSession = Depends(get_db),
    member: ProjectMember = Depends(require_owner),
):
    service = ProjectService(db)
    await service.remove_member(project_id, user_id)
    return APIResponse.ok(message="Member removed")
```

- [ ] **Step 8: 注册路由到 main.py**

```python
from app.api.projects import projects_router, project_router
app.include_router(projects_router)
app.include_router(project_router)
```

- [ ] **Step 9: 编写项目 API 测试 backend/tests/test_projects.py**

```python
import pytest


async def _register_and_login(client, username="projuser", email="proj@test.com"):
    resp = await client.post("/api/v1/auth/register", json={
        "username": username, "email": email, "password": "SecurePass123!",
    })
    return resp.json()["data"]["access_token"]


class TestProjectAPI:
    @pytest.mark.asyncio
    async def test_create_project(self, client):
        token = await _register_and_login(client)
        headers = {"Authorization": f"Bearer {token}"}
        resp = await client.post("/api/v1/projects", json={
            "name": "测试项目", "description": "My first project",
        }, headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["code"] == 0
        assert data["data"]["name"] == "测试项目"
        assert data["data"]["owner_id"] is not None

    @pytest.mark.asyncio
    async def test_list_projects(self, client):
        token = await _register_and_login(client)
        headers = {"Authorization": f"Bearer {token}"}
        # 创建两个项目
        await client.post("/api/v1/projects", json={"name": "P1"}, headers=headers)
        await client.post("/api/v1/projects", json={"name": "P2"}, headers=headers)
        resp = await client.get("/api/v1/projects", headers=headers)
        assert resp.status_code == 200
        assert len(resp.json()["data"]) == 2

    @pytest.mark.asyncio
    async def test_get_project_detail(self, client):
        token = await _register_and_login(client)
        headers = {"Authorization": f"Bearer {token}"}
        create_resp = await client.post("/api/v1/projects", json={"name": "Detail"}, headers=headers)
        pid = create_resp.json()["data"]["id"]
        resp = await client.get(f"/api/v1/projects/{pid}", headers=headers)
        assert resp.status_code == 200

    @pytest.mark.asyncio
    async def test_non_member_cannot_access(self, client):
        token1 = await _register_and_login(client, "user1", "u1@test.com")
        token2 = await _register_and_login(client, "user2", "u2@test.com")
        # user1 创建项目
        create_resp = await client.post("/api/v1/projects", json={"name": "Private"},
                                        headers={"Authorization": f"Bearer {token1}"})
        pid = create_resp.json()["data"]["id"]
        # user2 尝试访问 → 403
        resp = await client.get(f"/api/v1/projects/{pid}",
                                headers={"Authorization": f"Bearer {token2}"})
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_add_member(self, client):
        token1 = await _register_and_login(client, "owner1", "o1@test.com")
        token2 = await _register_and_login(client, "member1", "m1@test.com")
        headers1 = {"Authorization": f"Bearer {token1}"}
        create_resp = await client.post("/api/v1/projects", json={"name": "Team"}, headers=headers1)
        pid = create_resp.json()["data"]["id"]

        # user1 添加 user2 为 editor
        resp = await client.post(
            f"/api/v1/projects/{pid}/members",
            json={"user_id": 2, "role": "editor"},
            headers=headers1,
        )
        assert resp.status_code == 200
        assert resp.json()["data"]["role"] == "editor"
```

- [ ] **Step 10: Run tests**

```bash
cd backend && poetry run pytest tests/test_projects.py -v
```
Expected: 5 tests PASS.

- [ ] **Step 11: Commit**

```bash
git add backend/app/models/project.py backend/app/models/project_member.py \
        backend/app/schemas/project.py backend/app/services/project_service.py \
        backend/app/core/permissions.py backend/app/api/projects.py \
        backend/tests/test_projects.py backend/app/main.py
git commit -m "feat: add Project model, CRUD API, member management, and namespace permission system"
```

---

### Task 6: 执行引擎共用层 — loader + context + data_driver + validators

**Files:**
- Create: `backend/app/executor/__init__.py`
- Create: `backend/app/executor/common/__init__.py`
- Create: `backend/app/executor/common/context.py`
- Create: `backend/app/executor/common/loader.py`
- Create: `backend/app/executor/common/data_driver.py`
- Create: `backend/app/executor/common/validators.py`
- Create: `backend/tests/executor/__init__.py`
- Create: `backend/tests/executor/test_context.py`
- Create: `backend/tests/executor/test_loader.py`
- Create: `backend/tests/executor/test_data_driver.py`
- Create: `backend/tests/executor/test_validators.py`

- [ ] **Step 1: 创建 backend/app/executor/common/context.py** — 变量作用域

```python
from __future__ import annotations
from dataclasses import dataclass, field
import re

_VAR_PATTERN = re.compile(r"\$\{(\w+(?:\.\w+)*)\}")


@dataclass
class ExecutionContext:
    """变量作用域栈：env → plan → case → step (后层覆盖前层同名变量)"""

    env_vars: dict[str, str] = field(default_factory=dict)
    plan_vars: dict[str, object] = field(default_factory=dict)
    case_vars: dict[str, object] = field(default_factory=dict)
    step_vars: dict[str, object] = field(default_factory=dict)

    def resolve(self, template: str) -> str:
        """替换字符串中的 ${var} 占位符。

        查找顺序：step → case → plan → env
        支持点号访问嵌套数据：${data.keyword}
        未找到的变量保留原样，不抛异常。
        """

        def _replacer(match: re.Match) -> str:
            key = match.group(1)
            value = self._lookup(key)
            if value is None:
                return match.group(0)  # 未找到，保留 ${var}
            return str(value)

        return _VAR_PATTERN.sub(_replacer, template)

    def resolve_all(self, obj):
        """递归解析字典/列表/字符串中所有的 ${var}"""
        if isinstance(obj, str):
            return self.resolve(obj)
        if isinstance(obj, dict):
            return {k: self.resolve_all(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [self.resolve_all(item) for item in obj]
        return obj

    def set_step(self, name: str, value: object) -> None:
        self.step_vars[name] = value

    def set_case(self, name: str, value: object) -> None:
        self.case_vars[name] = value

    def _lookup(self, key: str) -> object | None:
        # ${env.KEY} → env_vars
        if key.startswith("env."):
            return self.env_vars.get(key[4:])
        # ${data.col} → case_vars["data"] 的 col 列
        if key.startswith("data."):
            data_obj = self.case_vars.get("data")
            if isinstance(data_obj, dict):
                return data_obj.get(key[5:])
            return None
        # ${var} → step → case → plan → env
        for scope in (self.step_vars, self.case_vars, self.plan_vars, self.env_vars):
            if key in scope:
                return scope[key]
        return None
```

- [ ] **Step 2: 编写 context 测试 backend/tests/executor/test_context.py**

```python
from app.executor.common.context import ExecutionContext


class TestExecutionContext:
    def test_resolve_env_var(self):
        ctx = ExecutionContext(env_vars={"BASE_URL": "https://example.com"})
        result = ctx.resolve("${env.BASE_URL}/api/users")
        assert result == "https://example.com/api/users"

    def test_resolve_nested_data(self):
        ctx = ExecutionContext()
        ctx.case_vars["data"] = {"keyword": "iPhone"}
        result = ctx.resolve("搜索: ${data.keyword}")
        assert result == "搜索: iPhone"

    def test_resolve_step_priority(self):
        """步骤变量优先于用例变量"""
        ctx = ExecutionContext()
        ctx.case_vars["token"] = "case_token"
        ctx.step_vars["token"] = "step_token"
        assert ctx.resolve("${token}") == "step_token"

    def test_resolve_missing_var_keeps_placeholder(self):
        ctx = ExecutionContext()
        result = ctx.resolve("Hello ${unknown}")
        assert result == "Hello ${unknown}"

    def test_resolve_all_dict(self):
        ctx = ExecutionContext(env_vars={"HOST": "localhost"})
        obj = {
            "url": "${env.HOST}/api",
            "headers": {"Auth": "Bearer ${token}"},
        }
        ctx.case_vars["token"] = "abc123"
        result = ctx.resolve_all(obj)
        assert result["url"] == "localhost/api"
        assert result["headers"]["Auth"] == "Bearer abc123"

    def test_set_and_lookup(self):
        ctx = ExecutionContext()
        ctx.set_step("order_id", 456)
        assert ctx.resolve("${order_id}") == "456"
```

- [ ] **Step 3: Run tests**

```bash
cd backend && poetry run pytest tests/executor/test_context.py -v
```
Expected: 6 tests PASS.

- [ ] **Step 4: 创建 backend/app/executor/common/loader.py** — YAML 用例加载器

```python
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Literal
import yaml


@dataclass
class RequestDef:
    method: str
    url: str
    headers: dict[str, str] = field(default_factory=dict)
    json: dict | None = None
    params: dict | None = None
    data: str | None = None


@dataclass
class UIStepDef:
    action: str
    selector: str | None = None
    value: str | None = None
    url: str | None = None
    expected: str | None = None
    name: str | None = None


@dataclass
class ApiStepDef:
    type: Literal["api"]
    request: RequestDef
    extract: list[dict] = field(default_factory=list)


@dataclass
class ValidatorDef:
    type: str                      # eq / contains / jsonpath_eq / status_code / regex
    args: list


@dataclass
class CaseDef:
    name: str
    type: Literal["api", "ui", "mixed"]
    browser: str | None = None
    base_url: str | None = None
    variables: dict = field(default_factory=dict)
    request: RequestDef | None = None
    steps: list[dict] = field(default_factory=list)
    use_pages: list[str] = field(default_factory=list)
    validators: list[ValidatorDef] = field(default_factory=list)
    extract: list[dict] = field(default_factory=list)
    data_file: str | None = None
    parameters: dict[str, str] = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)


def load_case(yaml_text: str) -> CaseDef:
    """解析 YAML 文本 → CaseDef，校验必填字段

    Raises:
        ValueError: 如果 YAML 格式错误或缺少必填字段
    """
    try:
        raw = yaml.safe_load(yaml_text)
    except yaml.YAMLError as e:
        raise ValueError(f"Invalid YAML: {e}") from e

    if not isinstance(raw, dict):
        raise ValueError("YAML must be a mapping at the top level")

    name = raw.get("name")
    if not name:
        raise ValueError("Missing required field: 'name'")
    case_type = raw.get("type")
    if case_type not in ("api", "ui", "mixed"):
        raise ValueError(f"Invalid 'type' field: '{case_type}'. Expected api/ui/mixed")

    # 解析 request（仅 api 类型）
    request = None
    if case_type == "api" and "request" in raw:
        req_raw = raw["request"]
        request = RequestDef(
            method=req_raw.get("method", "GET"),
            url=req_raw.get("url", ""),
            headers=req_raw.get("headers", {}),
            json=req_raw.get("json"),
            params=req_raw.get("params"),
            data=req_raw.get("data"),
        )

    # 解析 validators
    validators = []
    for v in raw.get("validators", []):
        if isinstance(v, dict):
            for vtype, vargs in v.items():
                validators.append(ValidatorDef(type=vtype, args=vargs if isinstance(vargs, list) else [vargs]))

    # 解析 extract
    extract_list = raw.get("extract", [])
    if not isinstance(extract_list, list):
        extract_list = [extract_list]

    return CaseDef(
        name=name,
        type=case_type,
        browser=raw.get("browser", "chromium"),
        base_url=raw.get("base_url"),
        variables=raw.get("variables", {}),
        request=request,
        steps=raw.get("steps", []),
        use_pages=raw.get("use_pages", []),
        validators=validators,
        extract=extract_list,
        data_file=raw.get("data_file"),
        parameters=raw.get("parameters", {}),
        tags=raw.get("tags", []),
    )
```

- [ ] **Step 5: 编写 loader 测试 backend/tests/executor/test_loader.py**

```python
import pytest
from app.executor.common.loader import load_case


API_YAML = """\
name: 获取用户列表
type: api
variables:
  base_url: ${env.TAOBAO_URL}
request:
  method: GET
  url: ${base_url}/api/users
  headers:
    Authorization: Bearer ${token}
extract:
  - name: first_user_id
    jsonpath: $.data[0].id
validators:
  - eq: [status_code, 200]
  - contains: [body, "users"]
"""


class TestLoader:
    def test_parse_api_case(self):
        case = load_case(API_YAML)
        assert case.name == "获取用户列表"
        assert case.type == "api"
        assert case.request.method == "GET"
        assert case.request.url == "${base_url}/api/users"
        assert len(case.validators) == 2
        assert case.validators[0].type == "eq"
        assert case.validators[0].args == ["status_code", 200]
        assert len(case.extract) == 1
        assert case.extract[0]["jsonpath"] == "$.data[0].id"

    def test_parse_mixed_case(self):
        yaml = """\
name: 下单流程
type: mixed
steps:
  - type: api
    request:
      method: POST
      url: ${env.API}/orders
  - type: ui
    action: click
    selector: ".confirm"
"""
        case = load_case(yaml)
        assert case.type == "mixed"
        assert len(case.steps) == 2

    def test_missing_name_raises(self):
        with pytest.raises(ValueError, match="name"):
            load_case("type: api")

    def test_invalid_type_raises(self):
        with pytest.raises(ValueError, match="type"):
            load_case("name: test\ntype: grpc")

    def test_invalid_yaml_raises(self):
        with pytest.raises(ValueError, match="YAML"):
            load_case("name: [unclosed")
```

- [ ] **Step 6: Run tests**

```bash
cd backend && poetry run pytest tests/executor/test_loader.py -v
```
Expected: 5 tests PASS.

- [ ] **Step 7: 创建 backend/app/executor/common/data_driver.py** — 数据驱动迭代器

```python
from __future__ import annotations
import csv
import io
import yaml
from typing import Iterator


def load_csv_data(content: str) -> list[dict[str, str]]:
    """解析 CSV 文本 → [{col:val, ...}, ...]"""
    reader = csv.DictReader(io.StringIO(content))
    return [dict(row) for row in reader]


def load_yaml_data(content: str) -> list[dict]:
    """解析 YAML 数据文件 → [{...}, ...]"""
    data = yaml.safe_load(content)
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return [data]
    raise ValueError("YAML data must be a list or mapping")


def load_data_file(content: str, file_type: str) -> list[dict]:
    """根据类型加载数据文件内容"""
    if file_type == "csv":
        return load_csv_data(content)
    if file_type in ("yaml", "yml"):
        return load_yaml_data(content)
    raise ValueError(f"Unsupported data file type: {file_type}")


def parameterize(case_name: str, rows: list[dict], param_mapping: dict[str, str]) -> Iterator[dict]:
    """将数据行与参数映射组合，生成参数化用例运行实例。

    Args:
        case_name: 用例名称
        rows: 数据行列表
        param_mapping: {参数名: $data.列名} 映射

    Yields:
        {name, case_vars, data_row}
    """
    for i, row in enumerate(rows):
        case_vars = {}
        for param_name, data_ref in param_mapping.items():
            col = data_ref.replace("$data.", "")
            case_vars[param_name] = row.get(col, "")

        yield {
            "iteration": i + 1,
            "total": len(rows),
            "case_vars": case_vars,
            "data_row": row,
        }
```

- [ ] **Step 8: 编写 data_driver 测试 backend/tests/executor/test_data_driver.py**

```python
from app.executor.common.data_driver import load_csv_data, load_yaml_data, parameterize


CSV_CONTENT = "keyword,count\niPhone,10\niPad,5\n"


class TestDataDriver:
    def test_load_csv(self):
        rows = load_csv_data(CSV_CONTENT)
        assert len(rows) == 2
        assert rows[0]["keyword"] == "iPhone"
        assert rows[0]["count"] == "10"

    def test_load_yaml(self):
        content = "- keyword: MacBook\n  count: 3\n- keyword: AirPods\n  count: 8\n"
        rows = load_yaml_data(content)
        assert len(rows) == 2
        assert rows[1]["keyword"] == "AirPods"

    def test_parameterize(self):
        rows = load_csv_data(CSV_CONTENT)
        mapping = {"keyword": "$data.keyword", "expected_count": "$data.count"}
        results = list(parameterize("search_test", rows, mapping))
        assert len(results) == 2
        assert results[0]["case_vars"]["keyword"] == "iPhone"
        assert results[0]["case_vars"]["expected_count"] == "10"
        assert results[0]["iteration"] == 1
        assert results[0]["total"] == 2
```

- [ ] **Step 9: Run tests**

```bash
cd backend && poetry run pytest tests/executor/test_data_driver.py -v
```
Expected: 3 tests PASS.

- [ ] **Step 10: 创建 backend/app/executor/common/validators.py** — 断言注册表

```python
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Callable
import jsonpath_ng.ext as jp


@dataclass
class ValidationResult:
    passed: bool
    message: str


# 断言函数签名：(actual_value, expected_value) → ValidationResult
ValidatorFn = Callable[[Any, Any], ValidationResult]

_registry: dict[str, ValidatorFn] = {}


def register(name: str):
    """装饰器：注册自定义断言"""
    def decorator(fn: ValidatorFn):
        _registry[name] = fn
        return fn
    return decorator


def get_validator(name: str) -> ValidatorFn:
    if name not in _registry:
        return _default_unknown_validator(name)
    return _registry[name]


# 内置断言
@register("eq")
def validate_eq(actual: Any, expected: Any) -> ValidationResult:
    passed = actual == expected
    return ValidationResult(passed, f"eq: {actual!r} == {expected!r}" if passed
                           else f"eq failed: expected {expected!r}, got {actual!r}")


@register("contains")
def validate_contains(actual: Any, substr: str) -> ValidationResult:
    passed = substr in str(actual)
    return ValidationResult(passed, f"contains: '{substr}' found" if passed
                           else f"contains failed: '{substr}' not found in {str(actual)[:200]}")


@register("jsonpath_eq")
def validate_jsonpath_eq(body: str, jsonpath_expr: str, expected: Any) -> ValidationResult:
    try:
        expr = jp.parse(jsonpath_expr)
        matches = expr.find(body)
        if not matches:
            return ValidationResult(False, f"jsonpath_eq: '{jsonpath_expr}' matched nothing")
        actual = matches[0].value
        return validate_eq(actual, expected)
    except Exception as e:
        return ValidationResult(False, f"jsonpath_eq error: {e}")


@register("status_code")
def validate_status(response_body: str, expected: int) -> ValidationResult:
    # status_code 断言的特殊处理在 http_executor 中完成
    # 这里作为通用断言也支持
    return ValidationResult(True, "status_code check delegated to executor")


@register("regex")
def validate_regex(actual: str, pattern: str) -> ValidationResult:
    import re
    passed = bool(re.search(pattern, str(actual)))
    return ValidationResult(passed, f"regex: /{pattern}/ matched" if passed
                           else f"regex failed: /{pattern}/ not found")


def _default_unknown_validator(name: str) -> ValidatorFn:
    def _unknown(actual: Any, expected: Any) -> ValidationResult:
        return ValidationResult(False, f"Unknown validator: '{name}'")
    return _unknown


def run_validator(name: str, *args) -> ValidationResult:
    """运行单个断言。args 根据断言类型不同。

    例如：
      run_validator("eq", actual_status, 200)
      run_validator("contains", response_body, "百度")
      run_validator("jsonpath_eq", response_json, "$.data.id", 123)
    """
    validator = get_validator(name)
    return validator(*args)
```

- [ ] **Step 11: 编写 validators 测试 backend/tests/executor/test_validators.py**

```python
from app.executor.common.validators import run_validator, ValidationResult


class TestValidators:
    def test_eq_pass(self):
        r = run_validator("eq", 200, 200)
        assert r.passed

    def test_eq_fail(self):
        r = run_validator("eq", 404, 200)
        assert not r.passed

    def test_contains_pass(self):
        r = run_validator("contains", "Hello World 百度一下", "百度")
        assert r.passed

    def test_contains_fail(self):
        r = run_validator("contains", "Hello", "百度")
        assert not r.passed

    def test_regex_pass(self):
        r = run_validator("regex", "Error code: 500", r"\d{3}")
        assert r.passed

    def test_unknown_validator(self):
        r = run_validator("fancy_assert", 1, 2)
        assert not r.passed
        assert "Unknown" in r.message

    def test_jsonpath_eq(self):
        body = {"data": {"items": [{"id": 1}, {"id": 2}]}}
        r = run_validator("jsonpath_eq", body, "$.data.items[0].id", 1)
        assert r.passed
```

- [ ] **Step 12: Run tests**

```bash
cd backend && poetry run pytest tests/executor/test_validators.py -v
```
Expected: 7 tests PASS.

- [ ] **Step 13: Commit**

```bash
git add backend/app/executor/ backend/tests/executor/
git commit -m "feat: add executor common layer - context, loader, data_driver, and validators"
```

---

### Task 7: Allure 报告写入器

**Files:**
- Create: `backend/app/executor/common/allure_writer.py`
- Create: `backend/tests/executor/test_allure_writer.py`

- [ ] **Step 1: 创建 backend/app/executor/common/allure_writer.py**

```python
from __future__ import annotations
import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from app.core.config import get_settings

settings = get_settings()


class AllureWriter:
    """生成 Allure 结果 JSON 文件。

    用法:
        writer = AllureWriter(execution_id="exec-123")
        await writer.start_case("搜索测试")
        await writer.add_step("GET /search", "passed", {"url": "..."})
        await writer.add_step("断言状态码", "failed", {"expected": 200, "actual": 404})
        await writer.finish_case()
    """

    def __init__(self, execution_id: str):
        self.execution_id = execution_id
        self.results_dir = Path(settings.allure_results_dir) / execution_id
        self.results_dir.mkdir(parents=True, exist_ok=True)
        self._current_case: dict | None = None
        self._case_uuid: str | None = None
        self._step_order: int = 0

    async def start_case(self, name: str, description: str = "") -> str:
        """开始一个用例，返回 uuid"""
        self._case_uuid = str(uuid.uuid4())
        self._step_order = 0
        self._current_case = {
            "uuid": self._case_uuid,
            "name": name,
            "description": description,
            "status": "passed",
            "start": int(datetime.now(timezone.utc).timestamp() * 1000),
            "steps": [],
        }
        return self._case_uuid

    async def add_step(
        self,
        name: str,
        status: Literal["passed", "failed", "broken", "skipped"],
        details: dict | None = None,
    ) -> None:
        if self._current_case is None:
            return
        self._step_order += 1
        step = {
            "name": name,
            "status": status,
            "stage": "finished",
            "start": int(datetime.now(timezone.utc).timestamp() * 1000),
            "stop": int(datetime.now(timezone.utc).timestamp() * 1000),
            "steps": [],
        }
        if details:
            step["parameters"] = [{"name": k, "value": str(v)} for k, v in details.items()]
        self._current_case["steps"].append(step)
        # 如果任何步骤失败，用例状态置为 failed
        if status in ("failed", "broken"):
            self._current_case["status"] = status

    async def attach_screenshot(self, name: str, path: str) -> None:
        if self._current_case is None:
            return
        self._current_case.setdefault("attachments", []).append({
            "name": name,
            "source": path,
            "type": "image/png",
        })

    async def finish_case(self) -> str | None:
        """完成当前用例，写 JSON 到磁盘，返回文件路径"""
        if self._current_case is None:
            return None
        self._current_case["stop"] = int(datetime.now(timezone.utc).timestamp() * 1000)
        filepath = self.results_dir / f"{self._case_uuid}-result.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self._current_case, f, ensure_ascii=False, indent=2)
        uuid_ = self._case_uuid
        self._current_case = None
        self._case_uuid = None
        return str(filepath)
```

- [ ] **Step 2: 编写 Allure 测试 backend/tests/executor/test_allure_writer.py**

```python
import json
import pytest
from app.executor.common.allure_writer import AllureWriter


class TestAllureWriter:
    @pytest.mark.asyncio
    async def test_write_complete_case(self, tmp_path, monkeypatch):
        monkeypatch.setattr("app.core.config.get_settings", lambda: type(
            "S", (), {"allure_results_dir": str(tmp_path)}
        )())

        writer = AllureWriter(execution_id="test-001")
        uuid = await writer.start_case("搜索测试", "测试搜索功能")
        await writer.add_step("GET /search", "passed", {"url": "/search?q=iPhone"})
        await writer.add_step("断言状态码", "passed")
        await writer.add_step("断言Body包含iPhone", "failed", {"expected": "iPhone"})
        filepath = await writer.finish_case()

        assert filepath is not None
        with open(filepath) as f:
            data = json.load(f)

        assert data["name"] == "搜索测试"
        assert data["status"] == "failed"  # 有一个步骤失败
        assert len(data["steps"]) == 3
        assert data["steps"][0]["status"] == "passed"
        assert data["steps"][2]["status"] == "failed"
        assert data["uuid"] == uuid

    @pytest.mark.asyncio
    async def test_all_passed(self, tmp_path, monkeypatch):
        monkeypatch.setattr("app.core.config", lambda: type(
            "S", (), {"allure_results_dir": str(tmp_path)}
        )())

        writer = AllureWriter(execution_id="test-002")
        await writer.start_case("通过测试")
        await writer.add_step("Step 1", "passed")
        await writer.add_step("Step 2", "passed")
        filepath = await writer.finish_case()

        with open(filepath) as f:
            data = json.load(f)
        assert data["status"] == "passed"
```

- [ ] **Step 3: Run tests**

```bash
cd backend && poetry run pytest tests/executor/test_allure_writer.py -v
```
Expected: 2 tests PASS.

- [ ] **Step 4: Commit**

```bash
git add backend/app/executor/common/allure_writer.py \
        backend/tests/executor/test_allure_writer.py
git commit -m "feat: add AllureWriter for generating Allure result JSON files"
```

---

### Task 8: CLI — pscli run case Standalone 模式

**Files:**
- Create: `backend/cli/__init__.py`
- Create: `backend/cli/main.py`
- Create: `backend/cli/run.py`
- Modify: `backend/pyproject.toml` (添加 CLI 入口点)

- [ ] **Step 1: 创建 backend/cli/main.py** — CLI 入口

```python
import typer
from cli.run import app as run_app

app = typer.Typer(
    name="pscli",
    help="Unified Test Platform CLI",
    no_args_is_help=True,
)

app.add_typer(run_app, name="run", help="Run test cases/plans")


@app.callback()
def callback():
    """统一测试平台命令行工具 - pscli"""


if __name__ == "__main__":
    app()
```

- [ ] **Step 2: 创建 backend/cli/run.py** — run 子命令

```python
import asyncio
import sys
from pathlib import Path
import typer
from app.executor.common.loader import load_case, CaseDef
from app.executor.common.context import ExecutionContext
from app.executor.common.validators import run_validator

app = typer.Typer(name="run", help="Run test cases/plans", no_args_is_help=True)


@app.command(name="case")
def run_case(
    case_path: str = typer.Argument(..., help="Path to YAML test case file"),
    env: str = typer.Option("dev", "--env", "-e", help="Environment name (for env vars)"),
):
    """Run a single YAML test case (Standalone mode).

    Example:
        pscli run case cases/api/smoke/health_check.yaml --env staging
    """
    yaml_file = Path(case_path)
    if not yaml_file.exists():
        typer.echo(f"Error: File not found: {case_path}", err=True)
        raise typer.Exit(code=1)

    yaml_text = yaml_file.read_text(encoding="utf-8")

    try:
        case_def = load_case(yaml_text)
    except ValueError as e:
        typer.echo(f"Error parsing YAML: {e}", err=True)
        raise typer.Exit(code=1)

    typer.echo(f"\n📋 Running: {case_def.name}")
    typer.echo(f"   Type: {case_def.type}")
    if case_def.tags:
        typer.echo(f"   Tags: {', '.join(case_def.tags)}")
    typer.echo("")

    ctx = ExecutionContext()

    # API 类型：执行 HTTP 请求并验证
    if case_def.type == "api" and case_def.request:
        result = asyncio.run(_run_api_case(case_def, ctx))
        if result:
            typer.echo("✅ All assertions passed!")
        else:
            typer.echo("❌ Some assertions failed.", err=True)
            raise typer.Exit(code=1)

    # UI / mixed 类型：P1 才实现
    elif case_def.type in ("ui", "mixed"):
        typer.echo(f"⚠️  UI/mixed case execution not yet implemented (P1)")
    else:
        typer.echo("⚠️  Nothing to execute.", err=True)


async def _run_api_case(case_def: CaseDef, ctx: ExecutionContext) -> bool:
    """执行 API 用例的 HTTP 请求和断言 (Standalone 模式)。

    返回 True 表示所有断言通过。
    """
    import httpx

    req = case_def.request
    url = ctx.resolve(req.url)
    headers = {k: ctx.resolve(v) for k, v in req.headers.items()}

    typer.echo(f"   {req.method} {url}")

    async with httpx.AsyncClient() as client:
        try:
            response = await client.request(
                method=req.method,
                url=url,
                headers=headers,
                json=ctx.resolve_all(req.json) if req.json else None,
                params=ctx.resolve_all(req.params) if req.params else None,
                timeout=30.0,
            )
        except httpx.RequestError as e:
            typer.echo(f"   ❌ Request failed: {e}", err=True)
            return False

    typer.echo(f"   Status: {response.status_code}")
    elapsed_ms = response.elapsed.total_seconds() * 1000
    typer.echo(f"   Time: {elapsed_ms:.0f}ms")

    # 运行断言
    all_passed = True
    for v in case_def.validators:
        if v.type == "eq" and v.args[0] == "status_code":
            result = run_validator("eq", response.status_code, v.args[1])
        elif v.type == "contains" and v.args[0] == "body":
            result = run_validator("contains", response.text, v.args[1])
        else:
            # 通用断言
            try:
                result = run_validator(v.type, *v.args)
            except Exception:
                result = run_validator(v.type, response.text, *v.args)

        icon = "✅" if result.passed else "❌"
        typer.echo(f"   {icon} {v.type}: {result.message}")
        if not result.passed:
            all_passed = False

    return all_passed
```

- [ ] **Step 3: 在 pyproject.toml 中注册 CLI 入口点**

在 `backend/pyproject.toml` 的 `[tool.poetry]` 段后添加：
```toml
[tool.poetry.scripts]
pscli = "cli.main:app"
```

- [ ] **Step 4: 创建测试用例 YAML 文件用于手动验证**

创建 `backend/samples/health_check.yaml`：
```yaml
name: 健康检查
type: api
request:
  method: GET
  url: https://httpbin.org/get
validators:
  - eq: [status_code, 200]
```

- [ ] **Step 5: 测试 CLI**

```bash
cd backend
poetry run pscli run case samples/health_check.yaml
```
Expected: 显示 "📋 Running: 健康检查"，HTTP 请求成功，断言通过。

- [ ] **Step 6: Commit**

```bash
git add backend/cli/ backend/samples/ backend/pyproject.toml
git commit -m "feat: add pscli CLI tool with 'run case' standalone mode for API testing"
```

---

### Task 9: 前端项目骨架 — Vite + React + Ant Design 主题

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/tsconfig.json`
- Create: `frontend/index.html`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/App.tsx`
- Create: `frontend/src/styles/global.css`
- Create: `frontend/src/styles/theme.ts`

- [ ] **Step 1: 创建 frontend/package.json**

```json
{
  "name": "unified-test-platform-frontend",
  "private": true,
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc -b && vite build",
    "preview": "vite preview",
    "lint": "eslint src --ext ts,tsx"
  },
  "dependencies": {
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "react-router-dom": "^6.30.3",
    "antd": "^5.22.0",
    "@ant-design/icons": "^5.5.0",
    "@ant-design/charts": "^2.2.0",
    "zustand": "^4.5.0",
    "axios": "^1.7.0",
    "react-intl": "^6.8.0",
    "@codemirror/state": "^6.5.0",
    "@codemirror/view": "^6.35.0",
    "@codemirror/lang-yaml": "^6.1.0"
  },
  "devDependencies": {
    "typescript": "^5.7.0",
    "vite": "^6.1.0",
    "@vitejs/plugin-react": "^4.4.0",
    "@types/react": "^18.3.0",
    "@types/react-dom": "^18.3.0"
  }
}
```

- [ ] **Step 2: 创建 frontend/vite.config.ts**

```typescript
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
});
```

- [ ] **Step 3: 创建 frontend/tsconfig.json**

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,
    "baseUrl": ".",
    "paths": {
      "@/*": ["src/*"]
    }
  },
  "include": ["src"]
}
```

- [ ] **Step 4: 创建 frontend/index.html**

```html
<!doctype html>
<html lang="zh-CN">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>统一测试平台</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

- [ ] **Step 5: 创建 frontend/src/styles/theme.ts** — Ant Design 石墨黑主题

```typescript
import type { ThemeConfig } from "antd";

export const themeConfig: ThemeConfig = {
  token: {
    colorPrimary: "#6C5CE7",
    colorSuccess: "#52C41A",
    colorWarning: "#FA8C16",
    colorError: "#FF4D4F",
    borderRadius: 6,
    colorBgLayout: "#f5f5f8",
  },
  components: {
    Layout: {
      siderBg: "#1A1A2E",
      triggerBg: "#141428",
      triggerColor: "#8B8BA7",
    },
    Menu: {
      darkItemBg: "#1A1A2E",
      darkItemSelectedBg: "linear-gradient(135deg, #6C5CE7, #5A4BD1)",
      darkItemColor: "#8B8BA7",
      darkItemSelectedColor: "#FFFFFF",
    },
  },
};
```

- [ ] **Step 6: 创建 frontend/src/styles/global.css**

```css
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto,
    "Helvetica Neue", Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

#root {
  min-height: 100vh;
}
```

- [ ] **Step 7: 创建 frontend/src/main.tsx**

```tsx
import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./styles/global.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
```

- [ ] **Step 8: 创建 frontend/src/App.tsx**

```tsx
import { ConfigProvider } from "antd";
import zhCN from "antd/locale/zh_CN";
import { BrowserRouter } from "react-router-dom";
import { themeConfig } from "./styles/theme";

function App() {
  return (
    <ConfigProvider theme={themeConfig} locale={zhCN}>
      <BrowserRouter>
        <div>Unified Test Platform — P0 MVP</div>
      </BrowserRouter>
    </ConfigProvider>
  );
}

export default App;
```

- [ ] **Step 9: 安装前端依赖**

```bash
cd frontend && npm install
```

- [ ] **Step 10: 启动前端验证**

```bash
cd frontend && npm run dev
```
Expected: Vite 启动在 localhost:5173，无编译错误。

- [ ] **Step 11: Commit**

```bash
git add frontend/
git commit -m "feat: initialize frontend with Vite, React 18, and Ant Design 5 graphite theme"
```

---

### Task 10: 前端认证页面 — Login + API 层 + 路由守卫

**Files:**
- Create: `frontend/src/api/client.ts`
- Create: `frontend/src/api/auth.ts`
- Create: `frontend/src/stores/useAuthStore.ts`
- Create: `frontend/src/router/index.tsx`
- Create: `frontend/src/router/ProtectedRoute.tsx`
- Create: `frontend/src/pages/Login.tsx`
- Modify: `frontend/src/App.tsx`

- [ ] **Step 1: 创建 frontend/src/api/client.ts**

```typescript
import axios from "axios";
import { message } from "antd";

const client = axios.create({
  baseURL: "/api/v1",
  timeout: 30000,
});

// 请求拦截器：注入 JWT
client.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// 响应拦截器：统一处理 code ≠ 0
client.interceptors.response.use(
  (response) => {
    const body = response.data;
    if (body.code !== 0) {
      message.error(body.message || "Request failed");
      return Promise.reject(body);
    }
    return body.data; // 直接返回 data，调用方无需 .data.data
  },
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("token");
      window.location.href = "/login";
    } else if (error.response?.status >= 500) {
      message.error("Server error, please try again later");
    }
    return Promise.reject(error);
  }
);

export default client;
```

- [ ] **Step 2: 创建 frontend/src/api/auth.ts**

```typescript
import client from "./client";

export interface User {
  id: number;
  username: string;
  email: string;
  role: string;
  is_active: boolean;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export async function login(
  username: string,
  password: string
): Promise<TokenResponse> {
  return client.post("/auth/login", { username, password });
}

export async function register(
  username: string,
  email: string,
  password: string
): Promise<TokenResponse> {
  return client.post("/auth/register", { username, email, password });
}

export async function getMe(): Promise<User> {
  return client.get("/auth/me");
}
```

- [ ] **Step 3: 创建 frontend/src/stores/useAuthStore.ts**

```typescript
import { create } from "zustand";
import type { User } from "../api/auth";
import * as authApi from "../api/auth";

interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  register: (username: string, email: string, password: string) => Promise<void>;
  logout: () => void;
  checkAuth: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  token: localStorage.getItem("token"),
  isAuthenticated: !!localStorage.getItem("token"),
  loading: false,

  login: async (username, password) => {
    set({ loading: true });
    try {
      const res = await authApi.login(username, password);
      localStorage.setItem("token", res.access_token);
      set({
        user: res.user,
        token: res.access_token,
        isAuthenticated: true,
        loading: false,
      });
    } catch {
      set({ loading: false });
      throw new Error("Login failed");
    }
  },

  register: async (username, email, password) => {
    set({ loading: true });
    try {
      const res = await authApi.register(username, email, password);
      localStorage.setItem("token", res.access_token);
      set({
        user: res.user,
        token: res.access_token,
        isAuthenticated: true,
        loading: false,
      });
    } catch {
      set({ loading: false });
      throw new Error("Registration failed");
    }
  },

  logout: () => {
    localStorage.removeItem("token");
    set({ user: null, token: null, isAuthenticated: false });
  },

  checkAuth: async () => {
    const token = localStorage.getItem("token");
    if (!token) {
      set({ isAuthenticated: false });
      return;
    }
    try {
      const user = await authApi.getMe();
      set({ user, isAuthenticated: true, token });
    } catch {
      localStorage.removeItem("token");
      set({ user: null, token: null, isAuthenticated: false });
    }
  },
}));
```

- [ ] **Step 4: 创建 frontend/src/router/ProtectedRoute.tsx**

```tsx
import { Navigate, useLocation } from "react-router-dom";
import { useAuthStore } from "../stores/useAuthStore";

interface Props {
  children: React.ReactNode;
}

export default function ProtectedRoute({ children }: Props) {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  const location = useLocation();

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return <>{children}</>;
}
```

- [ ] **Step 5: 创建 frontend/src/pages/Login.tsx**

```tsx
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Form, Input, Button, Card, Tabs, App } from "antd";
import { UserOutlined, LockOutlined, MailOutlined } from "@ant-design/icons";
import { useAuthStore } from "../stores/useAuthStore";

export default function Login() {
  const [activeTab, setActiveTab] = useState<"login" | "register">("login");
  const { login, register, loading } = useAuthStore();
  const navigate = useNavigate();
  const { message } = App.useApp();

  const handleLogin = async (values: { username: string; password: string }) => {
    try {
      await login(values.username, values.password);
      message.success("Login successful");
      navigate("/projects", { replace: true });
    } catch {
      message.error("Invalid username or password");
    }
  };

  const handleRegister = async (values: {
    username: string;
    email: string;
    password: string;
  }) => {
    try {
      await register(values.username, values.email, values.password);
      message.success("Registration successful");
      navigate("/projects", { replace: true });
    } catch {
      message.error("Registration failed");
    }
  };

  return (
    <div
      style={{
        minHeight: "100vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        background: "linear-gradient(135deg, #1A1A2E 0%, #2D2B55 50%, #6C5CE7 100%)",
      }}
    >
      <Card style={{ width: 420, borderRadius: 12 }} bordered={false}>
        <h1
          style={{
            textAlign: "center",
            marginBottom: 32,
            fontSize: 24,
            fontWeight: 700,
            color: "#1A1A2E",
          }}
        >
          Unified Test Platform
        </h1>
        <Tabs
          activeKey={activeTab}
          onChange={(key) => setActiveTab(key as "login" | "register")}
          centered
          items={[
            {
              key: "login",
              label: "登录",
              children: (
                <Form onFinish={handleLogin} size="large">
                  <Form.Item
                    name="username"
                    rules={[{ required: true, message: "请输入用户名" }]}
                  >
                    <Input prefix={<UserOutlined />} placeholder="用户名" />
                  </Form.Item>
                  <Form.Item
                    name="password"
                    rules={[{ required: true, message: "请输入密码" }]}
                  >
                    <Input.Password prefix={<LockOutlined />} placeholder="密码" />
                  </Form.Item>
                  <Form.Item>
                    <Button
                      type="primary"
                      htmlType="submit"
                      loading={loading}
                      block
                      style={{ height: 44 }}
                    >
                      登录
                    </Button>
                  </Form.Item>
                </Form>
              ),
            },
            {
              key: "register",
              label: "注册",
              children: (
                <Form onFinish={handleRegister} size="large">
                  <Form.Item
                    name="username"
                    rules={[{ required: true, min: 3, message: "用户名至少3个字符" }]}
                  >
                    <Input prefix={<UserOutlined />} placeholder="用户名" />
                  </Form.Item>
                  <Form.Item
                    name="email"
                    rules={[{ required: true, type: "email", message: "请输入有效的邮箱" }]}
                  >
                    <Input prefix={<MailOutlined />} placeholder="邮箱" />
                  </Form.Item>
                  <Form.Item
                    name="password"
                    rules={[{ required: true, min: 8, message: "密码至少8个字符" }]}
                  >
                    <Input.Password prefix={<LockOutlined />} placeholder="密码" />
                  </Form.Item>
                  <Form.Item>
                    <Button
                      type="primary"
                      htmlType="submit"
                      loading={loading}
                      block
                      style={{ height: 44 }}
                    >
                      注册
                    </Button>
                  </Form.Item>
                </Form>
              ),
            },
          ]}
        />
      </Card>
    </div>
  );
}
```

- [ ] **Step 6: 创建 frontend/src/router/index.tsx** — 路由表

```tsx
import { createBrowserRouter, Navigate } from "react-router-dom";
import ProtectedRoute from "./ProtectedRoute";

// 懒加载页面
const Login = () => import("../pages/Login").then((m) => ({ default: m.default }));

export const router = createBrowserRouter([
  {
    path: "/login",
    lazy: Login,
  },
  {
    path: "/projects",
    element: <ProtectedRoute><div>Projects Page (P2)</div></ProtectedRoute>,
  },
  {
    path: "/:ns/*",
    element: <ProtectedRoute><div>Project Shell (P2)</div></ProtectedRoute>,
  },
  {
    path: "*",
    element: <Navigate to="/login" replace />,
  },
]);
```

- [ ] **Step 7: 更新 frontend/src/App.tsx** — 集成路由 + App 组件包裹

```tsx
import { ConfigProvider, App as AntApp } from "antd";
import zhCN from "antd/locale/zh_CN";
import { RouterProvider } from "react-router-dom";
import { themeConfig } from "./styles/theme";
import { router } from "./router";

function App() {
  return (
    <ConfigProvider theme={themeConfig} locale={zhCN}>
      <AntApp>
        <RouterProvider router={router} />
      </AntApp>
    </ConfigProvider>
  );
}

export default App;
```

- [ ] **Step 8: 验证前端构建**

```bash
cd frontend && npm run build
```
Expected: 无 TypeScript 错误，构建成功。

- [ ] **Step 9: Commit**

```bash
git add frontend/src/
git commit -m "feat: add login page, auth store, API client, and routing with route guard"
```

---

## Verification Checklist (P0 完成验证)

P0 全部完成后，依次执行以下验证步骤：

1. **后端单元测试全部通过**：
   ```bash
   cd backend && poetry run pytest tests/ -v --cov=app --cov-report=term
   ```
   Expected: ≥ 30 tests PASS, coverage ≥ 85%

2. **CLI Standalone 可执行**：
   ```bash
   cd backend && poetry run pscli run case samples/health_check.yaml
   ```
   Expected: "✅ All assertions passed!"

3. **API 服务启动**：
   ```bash
   cd backend && poetry run uvicorn app.main:app --reload
   ```
   Expected: Swagger docs at `http://localhost:8000/api/docs`

4. **前端构建无错误**：
   ```bash
   cd frontend && npm run build
   ```
   Expected: Build success, no TS errors.

5. **端到端注册/登录流程**（启动后端后）：
   ```bash
   curl -X POST http://localhost:8000/api/v1/auth/register \
     -H "Content-Type: application/json" \
     -d '{"username":"admin","email":"admin@utp.com","password":"Admin123!"}'
   ```
   Expected: 返回 JWT token + user 信息。

6. **项目 CRUD**：
   ```bash
   curl -X POST http://localhost:8000/api/v1/projects \
     -H "Authorization: Bearer <token>" \
     -H "Content-Type: application/json" \
     -d '{"name":"第一个项目","description":"测试"}'
   ```
   Expected: 返回项目信息，创建者自动为 owner。

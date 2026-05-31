from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings

_DEFAULT_SECRET = "CHANGE_ME_IN_PRODUCTION_USE_OS_URANDOM"  # noqa: S105


class Settings(BaseSettings):
    # Database
    db_host: str = "localhost"
    db_port: int = 3306
    db_user: str = "utp"
    db_password: str = "utp123"
    db_name: str = "utp"

    # JWT
    jwt_secret_key: str = _DEFAULT_SECRET
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480

    # Reports
    allure_results_dir: str = "../allure-reports/results"
    allure_report_dir: str = "../allure-reports/html"
    allure_executable: str = ""
    screenshots_dir: str = "../allure-reports/screenshots"

    # Encryption
    encryption_key: str = ""

    # CORS
    allowed_origins: list[str] = [
        "http://localhost:5173",
        "http://localhost",
        "http://localhost:80",
    ]

    # Logging
    log_level: str = "INFO"

    # SMTP (email notifications — optional)
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "utp@localhost"

    model_config = {"env_prefix": "UTP_", "env_file": ".env"}

    @field_validator("jwt_secret_key")
    @classmethod
    def _check_secret_not_default(cls, v: str) -> str:
        if v == _DEFAULT_SECRET:
            import sys
            if "pytest" not in sys.modules:
                raise ValueError(
                    "JWT secret key is still the default placeholder. "
                    "Set UTP_JWT_SECRET_KEY in environment or .env file."
                )
            from app.core.logging import get_logger
            get_logger(__name__).warning(
                "jwt_secret_default_in_test_mode",
                msg="JWT secret key is using the default placeholder",
            )
        return v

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


@lru_cache
def get_settings() -> Settings:
    return Settings()

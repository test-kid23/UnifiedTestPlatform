from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Database
    db_host: str = "localhost"
    db_port: int = 3306
    db_user: str = "utp"
    db_password: str = "utp123"
    db_name: str = "utp"

    # JWT
    jwt_secret_key: str = "CHANGE_ME_IN_PRODUCTION_USE_OS_URANDOM"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480

    # Reports
    allure_results_dir: str = "../allure-reports/results"
    allure_report_dir: str = "../allure-reports/html"

    # Encryption
    encryption_key: str = ""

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

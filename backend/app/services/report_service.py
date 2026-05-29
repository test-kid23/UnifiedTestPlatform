import os
import shutil
import subprocess
from pathlib import Path

from app.core.config import get_settings
from app.core.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)


class ReportService:
    """Generate Allure HTML reports from JSON result files."""

    @staticmethod
    def _collect_allure_candidates() -> list[Path]:
        """Collect possible allure executable paths from common install locations."""
        candidates: list[Path] = []
        home = Path.home()
        is_windows = os.name == "nt"

        if Path("/opt").exists():
            candidates.extend(sorted(Path("/opt").glob("allure-*/bin/allure"), reverse=True))
        if home.exists():
            if is_windows:
                bats = sorted((home / "allure").glob("allure-*/bin/allure.bat"), reverse=True)
                candidates.extend(bats)
            candidates.extend(sorted((home / "allure").glob("allure-*/bin/allure"), reverse=True))
        if is_windows:
            softwares = Path("C:/softwares")
            if softwares.exists():
                candidates.extend(sorted(softwares.glob("allure-*/bin/allure.bat"), reverse=True))
        return candidates

    @staticmethod
    def _find_allure() -> str | None:
        """Find the allure executable path.

        Priority: config → common install locations → shutil.which().
        Returns the absolute path to allure (or allure.bat on Windows), or None.
        """
        # 1. 显式配置的绝对路径
        if settings.allure_executable:
            path = Path(settings.allure_executable)
            if path.exists():
                return str(path)
            logger.warning(
                "allure_executable_configured_but_not_found",
                path=settings.allure_executable,
            )

        # 2. 常见安装位置搜索（Windows 优先 .bat）
        for c in ReportService._collect_allure_candidates():
            if c.exists():
                logger.info("allure_auto_discovered", path=str(c))
                return str(c)

        # 3. Fallback: 从当前 PATH 查找
        which = shutil.which("allure")
        if which:
            logger.info("allure_found_in_path", path=which)
            return which

        return None

    @staticmethod
    def generate(execution_id: int) -> str | None:
        """Run `allure generate` to produce HTML. Returns path to index.html or None."""
        results_dir = Path(settings.allure_results_dir) / str(execution_id)
        report_dir = Path(settings.allure_report_dir) / str(execution_id)

        if not results_dir.exists() or not any(results_dir.iterdir()):
            logger.warning(
                "allure_results_empty",
                execution_id=execution_id,
                results_dir=str(results_dir),
            )
            return None

        allure = ReportService._find_allure()
        if allure is None:
            logger.exception(
                "allure_cli_not_found",
                msg="Allure CLI is not installed. Set UTP_ALLURE_EXECUTABLE env var or install from https://github.com/allure-framework/allure2/releases",
                execution_id=execution_id,
            )
            return None

        report_dir.mkdir(parents=True, exist_ok=True)

        try:
            subprocess.run(  # noqa: S603
                [allure, "generate", str(results_dir), "-o", str(report_dir), "--clean"],
                check=True,
                capture_output=True,
                timeout=30,
            )
        except subprocess.CalledProcessError as exc:
            logger.exception(
                "allure_generate_failed",
                execution_id=execution_id,
                stderr=exc.stderr.decode() if exc.stderr else str(exc),
            )
            return None
        except subprocess.TimeoutExpired:
            logger.exception(
                "allure_generate_timeout",
                execution_id=execution_id,
                msg="allure generate timed out after 30s",
            )
            return None

        index_file = report_dir / "index.html"
        return str(index_file) if index_file.exists() else None

    @staticmethod
    def get_report_path(execution_id: int) -> str | None:
        """Get the path to the generated report index.html."""
        index_file = Path(settings.allure_report_dir) / str(execution_id) / "index.html"
        return str(index_file) if index_file.exists() else None

import subprocess
from pathlib import Path

from app.core.config import get_settings

settings = get_settings()


class ReportService:
    """Generate Allure HTML reports from JSON result files."""

    @staticmethod
    def generate(execution_id: int) -> str | None:
        """Run `allure generate` to produce HTML. Returns path to index.html or None."""
        results_dir = Path(settings.allure_results_dir) / str(execution_id)
        report_dir = Path(settings.allure_report_dir) / str(execution_id)

        if not results_dir.exists() or not any(results_dir.iterdir()):
            return None

        report_dir.mkdir(parents=True, exist_ok=True)

        try:
            subprocess.run(  # noqa: S603
                ["allure", "generate", str(results_dir), "-o", str(report_dir), "--clean"],  # noqa: S607
                check=True,
                capture_output=True,
                timeout=30,
            )
        except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
            return None

        index_file = report_dir / "index.html"
        return str(index_file) if index_file.exists() else None

    @staticmethod
    def get_report_path(execution_id: int) -> str | None:
        """Get the path to the generated report index.html."""
        index_file = Path(settings.allure_report_dir) / str(execution_id) / "index.html"
        return str(index_file) if index_file.exists() else None

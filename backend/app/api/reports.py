from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.db import get_db
from app.core.permissions import get_project_member
from app.models.project_member import ProjectMember
from app.schemas.common import APIResponse
from app.services.report_service import ReportService

router = APIRouter(
    prefix="/api/v1/projects/{project_id}/reports", tags=["reports"]
)
settings = get_settings()


class ReportStatus(BaseModel):
    available: bool
    url: str | None = None


@router.get("/{execution_id}/status", response_model=APIResponse[ReportStatus])
async def get_report_status(
    project_id: int,
    execution_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> APIResponse[ReportStatus]:
    path = ReportService.get_report_path(execution_id)
    if path:
        return APIResponse.ok(data=ReportStatus(
            available=True,
            url=f"/api/v1/projects/{project_id}/reports/{execution_id}/view",
        ))
    return APIResponse.ok(data=ReportStatus(available=False))


@router.get("/{execution_id}/view")
async def view_report(
    project_id: int,
    execution_id: int,
    member: ProjectMember = Depends(get_project_member),  # noqa: B008
) -> FileResponse:
    index_path = Path(settings.allure_report_dir) / str(execution_id) / "index.html"
    if not index_path.exists():
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Report not found")

    # Rewrite asset paths to use the static mount
    content = index_path.read_text(encoding="utf-8")
    content = content.replace(
        'href="', f'href="/api/v1/reports-static/{execution_id}/'
    ).replace(
        'src="', f'src="/api/v1/reports-static/{execution_id}/'
    )
    return FileResponse(
        str(index_path), media_type="text/html",
        headers={"Content-Disposition": "inline"},
    )

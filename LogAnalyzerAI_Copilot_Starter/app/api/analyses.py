"""Operaciones HTTP v1; IA solo por solicitudes explicitas del usuario."""

from typing import Annotated, Any, TypeVar

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from app.ai.contracts import FollowUpTurn
from app.api.dependencies import AnalysisID, DiagnosisStore, Gateway, groups_query, history_query
from app.api.uploads import UPLOAD_REQUEST_BODY, read_uploads
from app.core.config import Settings
from app.core.errors import AppError, ErrorCode
from app.domain.persistence import AnalysisQuery, GroupQuery, Page
from app.schemas.analyses import (
    AnalysisDetailDTO,
    AnalysisSummaryDTO,
    CreatedAnalysisDTO,
    DiagnosedAnalysisDTO,
    FollowUpAnswerDTO,
    FollowUpQuestionDTO,
    HistoryDTO,
    IssuesDTO,
    PaginationDTO,
    ReportDTO,
    creation_dto,
    issue_dto,
)
from app.schemas.errors import ErrorResponse
from app.services.diagnosis import diagnose_analysis
from app.services.follow_up import ask_about_report
from app.services.ingestion import ingest_log
from app.services.queries import get_detail, get_report

Item = TypeVar("Item")


ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    status: {"model": ErrorResponse} for status in (401, 403, 404, 405, 422, 500)
}
router = APIRouter(
    prefix="/analyses",
    tags=["Analisis"],
    responses=ERROR_RESPONSES,
    default_response_class=JSONResponse,
)


def _pagination(page: Page[Item]) -> PaginationDTO:
    return PaginationDTO(
        page=page.page,
        page_size=page.page_size,
        total=page.total,
        total_pages=page.total_pages,
        has_next=page.has_next,
    )


@router.post(
    "",
    status_code=201,
    response_model=CreatedAnalysisDTO,
    summary="Crear un analisis sin invocar IA",
    openapi_extra=UPLOAD_REQUEST_BODY,
    responses={
        201: {"headers": {"Location": {"schema": {"type": "string"}}}},
        **{status: {"model": ErrorResponse} for status in (400, 413, 415)},
    },
)
async def create_analysis(
    request: Request, response: Response, gateway: Gateway
) -> CreatedAnalysisDTO:
    settings: Settings = request.app.state.settings
    inputs = await read_uploads(request)
    snapshot = await run_in_threadpool(
        ingest_log,
        inputs.log_file,
        gateway=gateway,
        context_file=inputs.context_file,
        application=inputs.application,
        requested_format=inputs.requested_format.value,
        log_max_bytes=settings.log_max_bytes,
        context_max_bytes=settings.context_max_bytes,
    )
    response.headers["Location"] = f"/api/v1/analyses/{snapshot.metadata.id}"
    return creation_dto(snapshot)


@router.get("", response_model=HistoryDTO, summary="Consultar el historial paginado")
def list_analyses(
    query: Annotated[AnalysisQuery, Depends(history_query)], gateway: Gateway
) -> HistoryDTO:
    page = gateway.list_analyses(query)
    return HistoryDTO(
        items=tuple(AnalysisSummaryDTO.model_validate(item.model_dump()) for item in page.items),
        pagination=_pagination(page),
    )


@router.get(
    "/{analysis_id}", response_model=AnalysisDetailDTO, summary="Consultar un analisis guardado"
)
def analysis_detail(analysis_id: AnalysisID, gateway: Gateway) -> AnalysisDetailDTO:
    return get_detail(analysis_id, gateway)


@router.get(
    "/{analysis_id}/issues", response_model=IssuesDTO, summary="Consultar grupos de incidencias"
)
def list_issues(
    analysis_id: AnalysisID, query: Annotated[GroupQuery, Depends(groups_query)], gateway: Gateway
) -> IssuesDTO:
    page = gateway.list_groups(analysis_id, query)
    if page is None:
        raise AppError(ErrorCode.ANALYSIS_NOT_FOUND)
    return IssuesDTO(
        analysis_id=analysis_id,
        items=tuple(issue_dto(group) for group in page.items),
        pagination=_pagination(page),
    )


@router.get(
    "/{analysis_id}/report", response_model=ReportDTO, summary="Consultar el informe almacenado"
)
def analysis_report(analysis_id: AnalysisID, gateway: Gateway) -> ReportDTO:
    return get_report(analysis_id, gateway)


@router.post(
    "/{analysis_id}/diagnose",
    response_model=DiagnosedAnalysisDTO,
    summary="Solicitar un diagnostico IA explicito",
    responses={status: {"model": ErrorResponse} for status in (409, 502, 503, 504)},
)
async def diagnose(
    analysis_id: AnalysisID,
    request: Request,
    gateway: DiagnosisStore,
    force: bool = False,
) -> DiagnosedAnalysisDTO:
    settings: Settings = request.app.state.settings
    result = await diagnose_analysis(analysis_id, gateway=gateway, settings=settings, force=force)
    return DiagnosedAnalysisDTO(analysis_id=analysis_id, diagnosis=result)


@router.post(
    "/{analysis_id}/follow-up",
    response_model=FollowUpAnswerDTO,
    summary="Preguntar sobre el diagnostico guardado",
    responses={status: {"model": ErrorResponse} for status in (404, 409, 502, 503, 504)},
)
async def follow_up(
    analysis_id: AnalysisID,
    body: FollowUpQuestionDTO,
    request: Request,
    gateway: Gateway,
) -> FollowUpAnswerDTO:
    answer = await ask_about_report(
        analysis_id,
        question=body.question,
        history=tuple(FollowUpTurn(role=turn.role, content=turn.content) for turn in body.history),
        gateway=gateway,
        settings=request.app.state.settings,
    )
    return FollowUpAnswerDTO(answer=answer.answer)


@router.delete(
    "/{analysis_id}",
    status_code=204,
    response_class=Response,
    summary="Eliminar el analisis y sus dependencias",
    responses={409: {"model": ErrorResponse}},
)
def delete_analysis(analysis_id: AnalysisID, gateway: Gateway) -> Response:
    if not gateway.delete(analysis_id):
        raise AppError(ErrorCode.ANALYSIS_NOT_FOUND)
    return Response(status_code=204)

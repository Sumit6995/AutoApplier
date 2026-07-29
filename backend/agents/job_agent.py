"""LangGraph autonomous job application agent.

Nodes:
  search_jobs → read_job → analyse_jd → score_match → generate_resume
  → generate_cover_letter → open_browser → fill_form → wait_confirmation
  → submit → save_result

Compliance: wait_confirmation always runs before submit. CAPTCHA is never bypassed.
"""

from __future__ import annotations

import time
import uuid
from typing import Any, Optional, TypedDict
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from models.agent_log import AgentLog
from models.base import AgentNodeStatus
from repositories.notification_repo import AgentLogRepository
from schemas.job import JobSearchRequest
from services.apply_service import ApplyService
from services.cover_letter_service import CoverLetterService
from services.job_search_service import JobSearchService
from services.matching_service import MatchingService
from services.notification_service import NotificationService
from services.resume_service import ResumeService
from utils.logging import get_logger

logger = get_logger(__name__)


class AgentState(TypedDict, total=False):
    user_id: str
    run_id: str
    keywords: str
    location: Optional[str]
    work_mode: Optional[str]
    sources: Optional[list[str]]
    job_ids: list[str]
    current_job_id: Optional[str]
    application_id: Optional[str]
    match_score: Optional[float]
    resume_id: Optional[str]
    cover_letter: Optional[str]
    requires_confirmation: bool
    confirm_submit: bool
    status: str
    errors: list[str]
    results: list[dict[str, Any]]


class JobApplicationAgent:
    """Orchestrates the full pipeline; uses LangGraph when available."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.search = JobSearchService(session)
        self.matching = MatchingService(session)
        self.resumes = ResumeService(session)
        self.covers = CoverLetterService(session)
        self.apply = ApplyService(session)
        self.notifications = NotificationService(session)
        self.logs = AgentLogRepository(session)

    async def run(
        self,
        user_id: UUID,
        *,
        keywords: str,
        location: Optional[str] = None,
        work_mode: Optional[str] = None,
        sources: Optional[list[str]] = None,
        confirm_submit: bool = False,
        application_id: Optional[UUID] = None,
        max_jobs: int = 3,
    ) -> dict[str, Any]:
        run_id = uuid.uuid4()
        state: AgentState = {
            "user_id": str(user_id),
            "run_id": str(run_id),
            "keywords": keywords,
            "location": location,
            "work_mode": work_mode,
            "sources": sources,
            "job_ids": [],
            "requires_confirmation": False,
            "confirm_submit": confirm_submit,
            "status": "running",
            "errors": [],
            "results": [],
        }

        graph = self._build_graph()
        if graph is not None:
            # LangGraph path
            final = await graph.ainvoke(state)
            return dict(final)

        # Fallback sequential path (same nodes)
        state = await self._node_search_jobs(state)
        for job_id in state.get("job_ids", [])[:max_jobs]:
            state["current_job_id"] = job_id
            state = await self._node_read_job(state)
            state = await self._node_analyse_jd(state)
            state = await self._node_score_match(state)
            if (state.get("match_score") or 0) < 40:
                continue
            state = await self._node_generate_resume(state)
            state = await self._node_generate_cover_letter(state)
            state = await self._node_open_browser(state)
            state = await self._node_fill_form(state)
            state = await self._node_wait_confirmation(state)
            if state.get("requires_confirmation") and not confirm_submit:
                state["status"] = "awaiting_confirmation"
                break
            if confirm_submit and application_id:
                state["application_id"] = str(application_id)
                state = await self._node_submit(state)
            state = await self._node_save_result(state)

        if state.get("status") == "running":
            state["status"] = "completed"
        return dict(state)

    def _build_graph(self):
        try:
            from langgraph.graph import END, StateGraph
        except ImportError:
            logger.warning("langgraph_unavailable", msg="Using sequential fallback")
            return None

        graph = StateGraph(AgentState)
        graph.add_node("search_jobs", self._node_search_jobs)
        graph.add_node("process_jobs", self._node_process_jobs_batch)
        graph.add_edge("search_jobs", "process_jobs")
        graph.add_edge("process_jobs", END)
        graph.set_entry_point("search_jobs")
        return graph.compile()

    async def _log(
        self,
        state: AgentState,
        node: str,
        status: str,
        *,
        input_payload: Optional[dict] = None,
        output_payload: Optional[dict] = None,
        error: Optional[str] = None,
        duration_ms: Optional[int] = None,
    ) -> None:
        log = AgentLog(
            user_id=UUID(state["user_id"]),
            run_id=UUID(state["run_id"]),
            node_name=node,
            status=status,
            input_payload=input_payload,
            output_payload=output_payload,
            error_message=error,
            duration_ms=duration_ms,
            job_id=UUID(state["current_job_id"]) if state.get("current_job_id") else None,
            application_id=UUID(state["application_id"]) if state.get("application_id") else None,
        )
        await self.logs.add(log)

    async def _node_search_jobs(self, state: AgentState) -> AgentState:
        t0 = time.perf_counter()
        try:
            request = JobSearchRequest(
                keywords=state["keywords"],
                location=state.get("location"),
                work_mode=state.get("work_mode"),
                sources=state.get("sources"),
            )
            jobs = await self.search.search(request, user_id=UUID(state["user_id"]))
            state["job_ids"] = [str(j.id) for j in jobs]
            await self._log(
                state,
                "search_jobs",
                AgentNodeStatus.SUCCESS.value,
                output_payload={"count": len(jobs)},
                duration_ms=int((time.perf_counter() - t0) * 1000),
            )
        except Exception as exc:  # noqa: BLE001
            state["errors"].append(str(exc))
            await self._log(state, "search_jobs", AgentNodeStatus.FAILED.value, error=str(exc))
        return state

    async def _node_process_jobs_batch(self, state: AgentState) -> AgentState:
        """Process top jobs through analyse → match → materials → apply prep."""
        for job_id in state.get("job_ids", [])[:3]:
            state["current_job_id"] = job_id
            state = await self._node_read_job(state)
            state = await self._node_analyse_jd(state)
            state = await self._node_score_match(state)
            if (state.get("match_score") or 0) < 40:
                continue
            state = await self._node_generate_resume(state)
            state = await self._node_generate_cover_letter(state)
            state = await self._node_fill_form(state)
            state = await self._node_wait_confirmation(state)
            state = await self._node_save_result(state)
            if state.get("requires_confirmation"):
                state["status"] = "awaiting_confirmation"
                break
        if state.get("status") == "running":
            state["status"] = "completed"
        return state

    async def _node_read_job(self, state: AgentState) -> AgentState:
        await self._log(
            state,
            "read_job",
            AgentNodeStatus.SUCCESS.value,
            input_payload={"job_id": state.get("current_job_id")},
        )
        return state

    async def _node_analyse_jd(self, state: AgentState) -> AgentState:
        # Parsing already done during search; mark analysed
        await self._log(state, "analyse_jd", AgentNodeStatus.SUCCESS.value)
        return state

    async def _node_score_match(self, state: AgentState) -> AgentState:
        t0 = time.perf_counter()
        try:
            result = await self.matching.match(
                UUID(state["user_id"]), UUID(state["current_job_id"])
            )
            state["match_score"] = result.match_score
            if result.match_score >= 70:
                await self.notifications.notify_matching_job(
                    UUID(state["user_id"]),
                    job_title="Matched role",
                    company="See dashboard",
                    score=result.match_score,
                )
            await self._log(
                state,
                "score_match",
                AgentNodeStatus.SUCCESS.value,
                output_payload=result.model_dump(mode="json"),
                duration_ms=int((time.perf_counter() - t0) * 1000),
            )
        except Exception as exc:  # noqa: BLE001
            state["errors"].append(str(exc))
            await self._log(state, "score_match", AgentNodeStatus.FAILED.value, error=str(exc))
        return state

    async def _node_generate_resume(self, state: AgentState) -> AgentState:
        try:
            resume = await self.resumes.generate_for_job(
                UUID(state["user_id"]), UUID(state["current_job_id"])
            )
            state["resume_id"] = str(resume.id)
            await self._log(
                state,
                "generate_resume",
                AgentNodeStatus.SUCCESS.value,
                output_payload={"resume_id": str(resume.id)},
            )
        except Exception as exc:  # noqa: BLE001
            state["errors"].append(str(exc))
            await self._log(state, "generate_resume", AgentNodeStatus.FAILED.value, error=str(exc))
        return state

    async def _node_generate_cover_letter(self, state: AgentState) -> AgentState:
        try:
            letter = await self.covers.generate(
                UUID(state["user_id"]), UUID(state["current_job_id"])
            )
            state["cover_letter"] = letter
            await self._log(state, "generate_cover_letter", AgentNodeStatus.SUCCESS.value)
        except Exception as exc:  # noqa: BLE001
            state["errors"].append(str(exc))
            await self._log(
                state, "generate_cover_letter", AgentNodeStatus.FAILED.value, error=str(exc)
            )
        return state

    async def _node_open_browser(self, state: AgentState) -> AgentState:
        await self._log(state, "open_browser", AgentNodeStatus.SUCCESS.value)
        return state

    async def _node_fill_form(self, state: AgentState) -> AgentState:
        try:
            resp = await self.apply.apply(
                UUID(state["user_id"]),
                UUID(state["current_job_id"]),
                resume_id=UUID(state["resume_id"]) if state.get("resume_id") else None,
                confirm_submit=False,
            )
            state["application_id"] = str(resp.application_id)
            state["requires_confirmation"] = resp.requires_confirmation
            await self._log(
                state,
                "fill_form",
                AgentNodeStatus.WAITING.value if resp.requires_confirmation else AgentNodeStatus.SUCCESS.value,
                output_payload=resp.model_dump(mode="json"),
            )
        except Exception as exc:  # noqa: BLE001
            state["errors"].append(str(exc))
            await self._log(state, "fill_form", AgentNodeStatus.FAILED.value, error=str(exc))
        return state

    async def _node_wait_confirmation(self, state: AgentState) -> AgentState:
        """Human-in-the-loop gate — never auto-submit."""
        state["requires_confirmation"] = True
        await self._log(
            state,
            "wait_confirmation",
            AgentNodeStatus.WAITING.value,
            output_payload={"message": "Awaiting user confirmation before submit"},
        )
        return state

    async def _node_submit(self, state: AgentState) -> AgentState:
        if not state.get("confirm_submit"):
            await self._log(
                state,
                "submit",
                AgentNodeStatus.SKIPPED.value,
                output_payload={"reason": "confirm_submit=false"},
            )
            return state
        try:
            resp = await self.apply.apply(
                UUID(state["user_id"]),
                UUID(state["current_job_id"]),
                application_id=UUID(state["application_id"]) if state.get("application_id") else None,
                confirm_submit=True,
            )
            await self._log(
                state,
                "submit",
                AgentNodeStatus.SUCCESS.value,
                output_payload=resp.model_dump(mode="json"),
            )
        except Exception as exc:  # noqa: BLE001
            state["errors"].append(str(exc))
            await self._log(state, "submit", AgentNodeStatus.FAILED.value, error=str(exc))
        return state

    async def _node_save_result(self, state: AgentState) -> AgentState:
        result = {
            "job_id": state.get("current_job_id"),
            "application_id": state.get("application_id"),
            "match_score": state.get("match_score"),
            "resume_id": state.get("resume_id"),
            "requires_confirmation": state.get("requires_confirmation"),
        }
        state.setdefault("results", []).append(result)
        await self._log(state, "save_result", AgentNodeStatus.SUCCESS.value, output_payload=result)
        return state

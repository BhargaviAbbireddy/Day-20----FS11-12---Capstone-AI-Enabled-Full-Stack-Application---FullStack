"""FastAPI application entrypoint for SupportDesk AI."""

from __future__ import annotations

import sqlite3
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Query, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from .ai_service import search_kb, triage_ticket
from .config import get_settings, validate_runtime_security
from .db import get_db, init_db
from .observability import get_metrics_summary, record_request_metric, tracer
from .schemas import (
    AITriageRequest,
    AITriageResult,
    CommentCreate,
    CommentOut,
    KBSearchRequest,
    KBSearchResult,
    MetricsSummary,
    ProblemDetail,
    Role,
    TicketCategory,
    TicketCreate,
    TicketListResponse,
    TicketOut,
    TicketPriority,
    TicketStatus,
    TicketUpdate,
    TokenResponse,
    UserCreate,
    UserLogin,
    UserPublic,
)
from .security import (
    AppProblemError,
    create_access_token,
    decode_access_token,
    get_current_user,
    hash_password,
    require_agent,
    verify_password,
)
from .ticket_service import (
    add_comment,
    create_ticket,
    get_ticket_detail,
    list_tickets,
    update_ticket,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite schema and synthetic demo data on startup."""
    init_db()
    yield


def _triage_rate_limit_key(request: Request) -> str:
    """Rate-limit AI triage per authenticated user ID, falling back to client IP."""
    auth_header = request.headers.get("authorization", "")
    if auth_header.lower().startswith("bearer "):
        token = auth_header.split(" ", 1)[1].strip()
        if token:
            try:
                user = decode_access_token(token)
                return f"user:{user.id}"
            except Exception:
                pass
    return f"ip:{get_remote_address(request)}"


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    validate_runtime_security(settings)
    app = FastAPI(
        title="SupportDesk AI — Capstone API",
        version="1.0.0",
        description="AI-enabled IT & Facilities Support Ticket Triage and Knowledge Assistant.",
        lifespan=lifespan,
    )

    limiter = Limiter(
        key_func=get_remote_address,
        enabled=settings.rate_limit_enabled,
        headers_enabled=True,
    )
    app.state.limiter = limiter

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def observability_middleware(request: Request, call_next):
        request_id = str(uuid.uuid4())[:8]
        start = time.perf_counter()
        with tracer.start_as_current_span(f"{request.method} {request.url.path}") as span:
            response = await call_next(request)
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            span.set_attribute("http.status_code", response.status_code)
            span.set_attribute("http.latency_ms", round(elapsed_ms, 2))
            response.headers["X-Request-ID"] = request_id
            record_request_metric(
                request_id=request_id,
                method=request.method,
                path=request.url.path,
                status_code=response.status_code,
                latency_ms=elapsed_ms,
            )
            return response

    @app.exception_handler(AppProblemError)
    async def problem_error_handler(request: Request, exc: AppProblemError):
        body = ProblemDetail(
            type=exc.error_type,
            title=exc.title,
            status=exc.status_code,
            detail=exc.detail,
            instance=str(request.url.path),
        )
        return JSONResponse(status_code=exc.status_code, content=body.model_dump())

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError):
        first_err = exc.errors()[0] if exc.errors() else {"msg": "Invalid input"}
        body = ProblemDetail(
            type="https://supportdesk.local/errors/validation",
            title="Validation Error",
            status=422,
            detail=f"{'.'.join(str(x) for x in first_err.get('loc', []))}: {first_err.get('msg')}",
            instance=str(request.url.path),
        )
        return JSONResponse(
            status_code=422,
            content=body.model_dump(),
        )

    @app.exception_handler(RateLimitExceeded)
    async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
        body = ProblemDetail(
            type="https://supportdesk.local/errors/rate-limit-exceeded",
            title="Rate Limit Exceeded",
            status=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded ({exc.detail}). Please retry after a short wait.",
            instance=str(request.url.path),
        )
        resp = JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content=body.model_dump(),
        )
        view_limit = getattr(request.state, "view_rate_limit", None)
        if view_limit is not None:
            resp = request.app.state.limiter._inject_headers(resp, view_limit)
        elif "Retry-After" not in resp.headers:
            resp.headers["Retry-After"] = "60"
        return resp

    @app.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, _exc: Exception):
        body = ProblemDetail(
            type="https://supportdesk.local/errors/internal",
            title="Internal Server Error",
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected server error occurred. Please check server logs.",
            instance=str(request.url.path),
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=body.model_dump(),
        )

    @app.get("/health")
    def health_check(conn: sqlite3.Connection = Depends(get_db)):
        conn.execute("SELECT 1;").fetchone()
        return {
            "status": "ok",
            "database": "connected",
            "env": get_settings().app_env,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    @app.post("/api/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
    def register_user(payload: UserCreate, conn: sqlite3.Connection = Depends(get_db)):
        existing = conn.execute(
            "SELECT id FROM users WHERE email = ?;",
            (payload.email,),
        ).fetchone()
        if existing is not None:
            raise AppProblemError(
                status_code=status.HTTP_409_CONFLICT,
                title="Email already registered",
                detail="An account with this email address already exists.",
                error_type="https://supportdesk.local/errors/duplicate-email",
            )

        # Enforce least privilege: public registration always creates an employee account
        assigned_role = Role.EMPLOYEE
        now_iso = datetime.now(timezone.utc).isoformat()
        cursor = conn.execute(
            "INSERT INTO users (name, email, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?);",
            (payload.name.strip(), payload.email, hash_password(payload.password), assigned_role.value, now_iso),
        )
        conn.commit()
        user = UserPublic(
            id=int(cursor.lastrowid),
            name=payload.name.strip(),
            email=payload.email,
            role=assigned_role,
            created_at=now_iso,
        )
        token = create_access_token(user)
        return TokenResponse(access_token=token, user=user)

    @app.post("/api/auth/login", response_model=TokenResponse)
    @limiter.limit(settings.rate_limit_login)
    def login_user(
        request: Request,
        response: Response,
        payload: UserLogin,
        conn: sqlite3.Connection = Depends(get_db),
    ):
        email_clean = payload.email.strip().lower()
        row = conn.execute(
            "SELECT id, name, email, password_hash, role, created_at FROM users WHERE email = ?;",
            (email_clean,),
        ).fetchone()
        if row is None or not verify_password(payload.password, row["password_hash"]):
            raise AppProblemError(
                status_code=status.HTTP_401_UNAUTHORIZED,
                title="Invalid credentials",
                detail="Email or password is incorrect.",
                error_type="https://supportdesk.local/errors/invalid-credentials",
            )
        user = UserPublic(
            id=row["id"],
            name=row["name"],
            email=row["email"],
            role=Role(row["role"]),
            created_at=row["created_at"],
        )
        return TokenResponse(access_token=create_access_token(user), user=user)

    @app.get("/api/auth/me", response_model=UserPublic)
    def get_me(current_user: UserPublic = Depends(get_current_user)):
        return current_user

    @app.get("/api/tickets", response_model=TicketListResponse)
    def api_list_tickets(
        page: int = Query(default=1, ge=1),
        page_size: int = Query(default=10, ge=1, le=50),
        status_filter: Optional[TicketStatus] = Query(default=None, alias="status"),
        priority_filter: Optional[TicketPriority] = Query(default=None, alias="priority"),
        category_filter: Optional[TicketCategory] = Query(default=None, alias="category"),
        overdue: bool = Query(default=False),
        search: Optional[str] = Query(default=None),
        conn: sqlite3.Connection = Depends(get_db),
        current_user: UserPublic = Depends(get_current_user),
    ):
        return list_tickets(
            conn=conn,
            user=current_user,
            page=page,
            page_size=page_size,
            status_filter=status_filter,
            priority_filter=priority_filter,
            category_filter=category_filter,
            overdue_only=overdue,
            search=search,
        )

    @app.post("/api/tickets", response_model=TicketOut, status_code=status.HTTP_201_CREATED)
    def api_create_ticket(
        payload: TicketCreate,
        conn: sqlite3.Connection = Depends(get_db),
        current_user: UserPublic = Depends(get_current_user),
    ):
        return create_ticket(conn, payload, current_user)

    @app.get("/api/tickets/{ticket_id}", response_model=TicketOut)
    def api_get_ticket(
        ticket_id: int,
        conn: sqlite3.Connection = Depends(get_db),
        current_user: UserPublic = Depends(get_current_user),
    ):
        return get_ticket_detail(conn, ticket_id, current_user)

    @app.patch("/api/tickets/{ticket_id}", response_model=TicketOut)
    def api_update_ticket(
        ticket_id: int,
        payload: TicketUpdate,
        conn: sqlite3.Connection = Depends(get_db),
        current_user: UserPublic = Depends(get_current_user),
    ):
        return update_ticket(conn, ticket_id, payload, current_user)

    @app.post(
        "/api/tickets/{ticket_id}/comments",
        response_model=CommentOut,
        status_code=status.HTTP_201_CREATED,
    )
    def api_add_comment(
        ticket_id: int,
        payload: CommentCreate,
        conn: sqlite3.Connection = Depends(get_db),
        current_user: UserPublic = Depends(get_current_user),
    ):
        return add_comment(conn, ticket_id, payload, current_user)

    @app.post("/api/ai/triage", response_model=AITriageResult)
    @limiter.limit(settings.rate_limit_ai_triage, key_func=_triage_rate_limit_key)
    def api_ai_triage(
        request: Request,
        response: Response,
        payload: AITriageRequest,
        conn: sqlite3.Connection = Depends(get_db),
        _current_user: UserPublic = Depends(get_current_user),
    ):
        return triage_ticket(conn, payload.title, payload.description)

    @app.post("/api/ai/kb-search", response_model=KBSearchResult)
    def api_kb_search(
        payload: KBSearchRequest,
        conn: sqlite3.Connection = Depends(get_db),
        _current_user: UserPublic = Depends(get_current_user),
    ):
        return search_kb(conn, payload.query, top_k=payload.top_k)

    @app.get("/api/metrics", response_model=MetricsSummary)
    def api_metrics(
        conn: sqlite3.Connection = Depends(get_db),
        _agent: UserPublic = Depends(require_agent),
    ):
        return get_metrics_summary(conn)

    frontend_dist = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
    if (frontend_dist / "index.html").is_file():
        app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")

    return app


app = create_app()

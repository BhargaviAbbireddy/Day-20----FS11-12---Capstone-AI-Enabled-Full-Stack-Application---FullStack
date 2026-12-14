"""Ticket CRUD, SLA calculation, RBAC enforcement, and status workflow logic."""

from __future__ import annotations

import math
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import status

from .schemas import (
    CommentCreate,
    CommentOut,
    Role,
    TicketCategory,
    TicketCreate,
    TicketListResponse,
    TicketOut,
    TicketPriority,
    TicketStatus,
    TicketUpdate,
    UserPublic,
)
from .security import AppProblemError

SLA_HOURS: dict[TicketPriority, int] = {
    TicketPriority.CRITICAL: 4,
    TicketPriority.HIGH: 8,
    TicketPriority.MEDIUM: 24,
    TicketPriority.LOW: 72,
}

ALLOWED_TRANSITIONS: dict[TicketStatus, set[TicketStatus]] = {
    TicketStatus.OPEN: {TicketStatus.IN_PROGRESS, TicketStatus.RESOLVED},
    TicketStatus.IN_PROGRESS: {TicketStatus.RESOLVED, TicketStatus.OPEN},
    TicketStatus.RESOLVED: {TicketStatus.CLOSED, TicketStatus.IN_PROGRESS},
    TicketStatus.CLOSED: set(),
}


def compute_sla_due(priority: TicketPriority, created_at: datetime) -> str:
    """Calculate the SLA deadline timestamp from priority and creation time."""
    return (created_at + timedelta(hours=SLA_HOURS[priority])).isoformat()


def _is_overdue(status_val: TicketStatus, sla_due_iso: str, now: datetime) -> bool:
    if status_val in {TicketStatus.RESOLVED, TicketStatus.CLOSED}:
        return False
    due_dt = datetime.fromisoformat(sla_due_iso)
    if due_dt.tzinfo is None:
        due_dt = due_dt.replace(tzinfo=timezone.utc)
    return due_dt < now


def _fetch_comments(conn: sqlite3.Connection, ticket_id: int) -> list[CommentOut]:
    rows = conn.execute(
        """
        SELECT c.id, c.ticket_id, c.author_id, u.name AS author_name,
               u.role AS author_role, c.body, c.created_at
        FROM comments c
        JOIN users u ON u.id = c.author_id
        WHERE c.ticket_id = ?
        ORDER BY c.id ASC;
        """,
        (ticket_id,),
    ).fetchall()
    return [
        CommentOut(
            id=r["id"],
            ticket_id=r["ticket_id"],
            author_id=r["author_id"],
            author_name=r["author_name"],
            author_role=Role(r["author_role"]),
            body=r["body"],
            created_at=r["created_at"],
        )
        for r in rows
    ]


def _row_to_ticket(
    conn: sqlite3.Connection,
    row: sqlite3.Row,
    include_comments: bool = False,
    now: Optional[datetime] = None,
) -> TicketOut:
    current_time = now or datetime.now(timezone.utc)
    status_enum = TicketStatus(row["status"])
    comments = _fetch_comments(conn, row["id"]) if include_comments else []
    return TicketOut(
        id=row["id"],
        title=row["title"],
        description=row["description"],
        category=TicketCategory(row["category"]),
        priority=TicketPriority(row["priority"]),
        status=status_enum,
        sla_due_at=row["sla_due_at"],
        is_overdue=_is_overdue(status_enum, row["sla_due_at"], current_time),
        ai_suggested_category=(
            TicketCategory(row["ai_suggested_category"])
            if row["ai_suggested_category"]
            else None
        ),
        ai_suggested_priority=(
            TicketPriority(row["ai_suggested_priority"])
            if row["ai_suggested_priority"]
            else None
        ),
        ai_confidence=row["ai_confidence"],
        ai_overridden=bool(row["ai_overridden"]),
        created_by=row["created_by"],
        created_by_name=row["created_by_name"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        comments=comments,
    )


def _get_ticket_row_or_404(conn: sqlite3.Connection, ticket_id: int) -> sqlite3.Row:
    row = conn.execute(
        """
        SELECT t.*, u.name AS created_by_name
        FROM tickets t
        JOIN users u ON u.id = t.created_by
        WHERE t.id = ?;
        """,
        (ticket_id,),
    ).fetchone()
    if row is None:
        raise AppProblemError(
            status_code=status.HTTP_404_NOT_FOUND,
            title="Ticket not found",
            detail=f"Ticket #{ticket_id} does not exist.",
            error_type="https://supportdesk.local/errors/ticket-not-found",
        )
    return row


def _enforce_ticket_access(row: sqlite3.Row, user: UserPublic) -> None:
    if user.role == Role.EMPLOYEE and int(row["created_by"]) != user.id:
        raise AppProblemError(
            status_code=status.HTTP_403_FORBIDDEN,
            title="Access denied",
            detail="Employees may only view or comment on their own tickets.",
            error_type="https://supportdesk.local/errors/forbidden",
        )


def list_tickets(
    conn: sqlite3.Connection,
    user: UserPublic,
    page: int = 1,
    page_size: int = 10,
    status_filter: Optional[TicketStatus] = None,
    priority_filter: Optional[TicketPriority] = None,
    category_filter: Optional[TicketCategory] = None,
    overdue_only: bool = False,
    search: Optional[str] = None,
) -> TicketListResponse:
    """List paginated tickets scoped by user role along with summary KPIs."""
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()

    owner_id: Optional[int] = user.id if user.role == Role.EMPLOYEE else None
    all_scope_rows = conn.execute(
        "SELECT status, sla_due_at FROM tickets t WHERE (? IS NULL OR t.created_by = ?);",
        (owner_id, owner_id),
    ).fetchall()

    summary = {
        "total": len(all_scope_rows),
        "open": sum(1 for r in all_scope_rows if r["status"] == "open"),
        "in_progress": sum(1 for r in all_scope_rows if r["status"] == "in_progress"),
        "resolved": sum(1 for r in all_scope_rows if r["status"] == "resolved"),
        "closed": sum(1 for r in all_scope_rows if r["status"] == "closed"),
        "overdue": sum(
            1 for r in all_scope_rows if _is_overdue(TicketStatus(r["status"]), r["sla_due_at"], now)
        ),
    }

    status_val = status_filter.value if status_filter is not None else None
    priority_val = priority_filter.value if priority_filter is not None else None
    category_val = category_filter.value if category_filter is not None else None
    overdue_cutoff = now_iso if overdue_only else None
    like_term = f"%{search.strip()}%" if (search and search.strip()) else None

    filter_params = (
        owner_id,
        owner_id,
        status_val,
        status_val,
        priority_val,
        priority_val,
        category_val,
        category_val,
        overdue_cutoff,
        overdue_cutoff,
        like_term,
        like_term,
        like_term,
    )

    total = int(
        conn.execute(
            """
            SELECT COUNT(*) FROM tickets t
            WHERE (? IS NULL OR t.created_by = ?)
              AND (? IS NULL OR t.status = ?)
              AND (? IS NULL OR t.priority = ?)
              AND (? IS NULL OR t.category = ?)
              AND (? IS NULL OR (t.status NOT IN ('resolved', 'closed') AND t.sla_due_at < ?))
              AND (? IS NULL OR (t.title LIKE ? OR t.description LIKE ?));
            """,
            filter_params,
        ).fetchone()[0]
    )
    total_pages = max(1, math.ceil(total / page_size))
    offset = (page - 1) * page_size

    rows = conn.execute(
        """
        SELECT t.*, u.name AS created_by_name
        FROM tickets t
        JOIN users u ON u.id = t.created_by
        WHERE (? IS NULL OR t.created_by = ?)
          AND (? IS NULL OR t.status = ?)
          AND (? IS NULL OR t.priority = ?)
          AND (? IS NULL OR t.category = ?)
          AND (? IS NULL OR (t.status NOT IN ('resolved', 'closed') AND t.sla_due_at < ?))
          AND (? IS NULL OR (t.title LIKE ? OR t.description LIKE ?))
        ORDER BY t.id DESC
        LIMIT ? OFFSET ?;
        """,
        (*filter_params, page_size, offset),
    ).fetchall()

    items = [_row_to_ticket(conn, r, include_comments=True, now=now) for r in rows]
    return TicketListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        summary=summary,
    )


def create_ticket(
    conn: sqlite3.Connection, payload: TicketCreate, user: UserPublic
) -> TicketOut:
    """Persist a new ticket with computed SLA deadline."""
    now = datetime.now(timezone.utc)
    now_iso = now.isoformat()
    sla_due_at = compute_sla_due(payload.priority, now)

    cursor = conn.execute(
        """
        INSERT INTO tickets (
            title, description, category, priority, status, sla_due_at,
            ai_suggested_category, ai_suggested_priority, ai_confidence, ai_overridden,
            created_by, created_at, updated_at
        ) VALUES (?, ?, ?, ?, 'open', ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            payload.title.strip(),
            payload.description.strip(),
            payload.category.value,
            payload.priority.value,
            sla_due_at,
            payload.ai_suggested_category.value if payload.ai_suggested_category else None,
            payload.ai_suggested_priority.value if payload.ai_suggested_priority else None,
            payload.ai_confidence,
            1 if payload.ai_overridden else 0,
            user.id,
            now_iso,
            now_iso,
        ),
    )
    conn.commit()
    row = _get_ticket_row_or_404(conn, int(cursor.lastrowid))
    return _row_to_ticket(conn, row, include_comments=True, now=now)


def get_ticket_detail(
    conn: sqlite3.Connection, ticket_id: int, user: UserPublic
) -> TicketOut:
    """Return a single ticket after verifying role ownership."""
    row = _get_ticket_row_or_404(conn, ticket_id)
    _enforce_ticket_access(row, user)
    return _row_to_ticket(conn, row, include_comments=True)


def update_ticket(
    conn: sqlite3.Connection, ticket_id: int, payload: TicketUpdate, user: UserPublic
) -> TicketOut:
    """Update ticket status/priority/category (agent-only with transition checks)."""
    if user.role != Role.AGENT:
        raise AppProblemError(
            status_code=status.HTTP_403_FORBIDDEN,
            title="Insufficient permissions",
            detail="Only support agents can update ticket status or triage fields.",
            error_type="https://supportdesk.local/errors/forbidden",
        )

    row = _get_ticket_row_or_404(conn, ticket_id)
    current_status = TicketStatus(row["status"])
    new_status = payload.status or current_status
    new_priority = payload.priority or TicketPriority(row["priority"])
    new_category = payload.category or TicketCategory(row["category"])

    if payload.status is not None and payload.status != current_status:
        allowed = ALLOWED_TRANSITIONS[current_status]
        if payload.status not in allowed:
            raise AppProblemError(
                status_code=422,
                title="Invalid status transition",
                detail=(
                    f"Cannot transition ticket from '{current_status.value}' "
                    f"to '{payload.status.value}'."
                ),
                error_type="https://supportdesk.local/errors/invalid-transition",
            )

    now = datetime.now(timezone.utc)
    sla_due_at = row["sla_due_at"]
    if payload.priority is not None and payload.priority.value != row["priority"]:
        created_dt = datetime.fromisoformat(row["created_at"])
        sla_due_at = compute_sla_due(new_priority, created_dt)

    conn.execute(
        """
        UPDATE tickets
        SET status = ?, priority = ?, category = ?, sla_due_at = ?, updated_at = ?
        WHERE id = ?;
        """,
        (
            new_status.value,
            new_priority.value,
            new_category.value,
            sla_due_at,
            now.isoformat(),
            ticket_id,
        ),
    )
    conn.commit()
    updated_row = _get_ticket_row_or_404(conn, ticket_id)
    return _row_to_ticket(conn, updated_row, include_comments=True, now=now)


def add_comment(
    conn: sqlite3.Connection, ticket_id: int, payload: CommentCreate, user: UserPublic
) -> CommentOut:
    """Append a comment to a ticket after verifying access permissions."""
    row = _get_ticket_row_or_404(conn, ticket_id)
    _enforce_ticket_access(row, user)

    now_iso = datetime.now(timezone.utc).isoformat()
    cursor = conn.execute(
        "INSERT INTO comments (ticket_id, author_id, body, created_at) VALUES (?, ?, ?, ?);",
        (ticket_id, user.id, payload.body.strip(), now_iso),
    )
    conn.execute(
        "UPDATE tickets SET updated_at = ? WHERE id = ?;",
        (now_iso, ticket_id),
    )
    conn.commit()
    return CommentOut(
        id=int(cursor.lastrowid),
        ticket_id=ticket_id,
        author_id=user.id,
        author_name=user.name,
        author_role=user.role,
        body=payload.body.strip(),
        created_at=now_iso,
    )

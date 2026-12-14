import React, { useState } from 'react';
import { api } from '../api';
import type { Role, TicketOut, TicketStatus } from '../types';

interface TicketDetailPanelProps {
  ticket: TicketOut | null;
  token: string;
  userRole: Role;
  onUpdated: (ticket: TicketOut) => void;
}

const ALLOWED_NEXT: Record<TicketStatus, TicketStatus[]> = {
  open: ['in_progress', 'resolved'],
  in_progress: ['resolved', 'open'],
  resolved: ['closed', 'in_progress'],
  closed: [],
};

export const TicketDetailPanel: React.FC<TicketDetailPanelProps> = ({
  ticket,
  token,
  userRole,
  onUpdated,
}) => {
  const [commentText, setCommentText] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!ticket) {
    return (
      <section className="panel detail-empty" aria-label="Ticket details">
        <p className="muted">Select a ticket from the queue to inspect SLA status, AI metadata, and comments.</p>
      </section>
    );
  }

  const nextStatuses = ALLOWED_NEXT[ticket.status];

  const handleStatusChange = async (newStatus: TicketStatus) => {
    setError(null);
    setBusy(true);
    try {
      const updated = await api.updateTicket(token, ticket.id, { status: newStatus });
      onUpdated(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Status update failed');
    } finally {
      setBusy(false);
    }
  };

  const handleCommentSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (commentText.trim().length < 2) return;
    setError(null);
    setBusy(true);
    try {
      const comment = await api.addComment(token, ticket.id, commentText.trim());
      onUpdated({
        ...ticket,
        comments: [...ticket.comments, comment],
      });
      setCommentText('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to post comment');
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="panel detail-panel" aria-labelledby="detail-title">
      <div className="detail-top">
        <div>
          <span className="mono muted small">Ticket #{ticket.id}</span>
          <h2 id="detail-title">{ticket.title}</h2>
        </div>
        <div className="badge-group">
          <span className={`badge status-${ticket.status}`}>{ticket.status.replace('_', ' ')}</span>
          <span className={`badge priority-${ticket.priority}`}>{ticket.priority}</span>
          {ticket.is_overdue && <span className="badge badge-overdue">SLA OVERDUE</span>}
        </div>
      </div>

      <p className="detail-description">{ticket.description}</p>

      <dl className="meta-grid">
        <div>
          <dt>Category</dt>
          <dd>{ticket.category}</dd>
        </div>
        <div>
          <dt>Requester</dt>
          <dd>{ticket.created_by_name}</dd>
        </div>
        <div>
          <dt>SLA Deadline</dt>
          <dd>{new Date(ticket.sla_due_at).toLocaleString()}</dd>
        </div>
        <div>
          <dt>AI Triage Audit</dt>
          <dd>
            {ticket.ai_suggested_category
              ? `${ticket.ai_suggested_category}/${ticket.ai_suggested_priority} (${Math.round(
                  (ticket.ai_confidence ?? 0) * 100
                )}%)${ticket.ai_overridden ? ' • Human Overridden' : ' • Accepted'}`
              : 'Manual Entry'}
          </dd>
        </div>
      </dl>

      {userRole === 'agent' && nextStatuses.length > 0 && (
        <div className="agent-actions">
          <span className="small strong">Transition Status:</span>
          <div className="btn-row">
            {nextStatuses.map((st) => (
              <button
                key={st}
                type="button"
                className="btn btn-outline btn-sm"
                disabled={busy}
                onClick={() => handleStatusChange(st)}
              >
                Mark {st.replace('_', ' ')}
              </button>
            ))}
          </div>
        </div>
      )}

      {error && (
        <div className="alert error" role="alert">
          {error}
        </div>
      )}

      <div className="comments-section">
        <h3>Activity &amp; Comments ({ticket.comments.length})</h3>
        {ticket.comments.length === 0 ? (
          <p className="muted small">No comments yet.</p>
        ) : (
          <ul className="comment-list">
            {ticket.comments.map((c) => (
              <li key={c.id} className="comment-item">
                <div className="comment-head">
                  <strong>{c.author_name}</strong>
                  <span className="pill">{c.author_role}</span>
                  <span className="muted small">{new Date(c.created_at).toLocaleString()}</span>
                </div>
                <p>{c.body}</p>
              </li>
            ))}
          </ul>
        )}

        <form onSubmit={handleCommentSubmit} className="comment-form">
          <label htmlFor="new-comment" className="sr-only">
            Add a comment
          </label>
          <input
            id="new-comment"
            type="text"
            minLength={2}
            required
            value={commentText}
            onChange={(e) => setCommentText(e.target.value)}
            placeholder="Write an update or resolution note..."
          />
          <button type="submit" className="btn btn-primary" disabled={busy}>
            Post
          </button>
        </form>
      </div>
    </section>
  );
};

import React, { useEffect, useRef, useState } from 'react';
import { api } from '../api';
import type { AITriageResult, TicketCategory, TicketOut, TicketPriority } from '../types';

interface CreateTicketModalProps {
  token: string;
  onClose: () => void;
  onCreated: (ticket: TicketOut) => void;
}

const CATEGORIES: TicketCategory[] = [
  'network',
  'access',
  'hardware',
  'software',
  'facilities',
  'other',
];
const PRIORITIES: TicketPriority[] = ['low', 'medium', 'high', 'critical'];

export const CreateTicketModal: React.FC<CreateTicketModalProps> = ({
  token,
  onClose,
  onCreated,
}) => {
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState<TicketCategory>('other');
  const [priority, setPriority] = useState<TicketPriority>('medium');
  const [triage, setTriage] = useState<AITriageResult | null>(null);
  const [triageLoading, setTriageLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const titleInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    titleInputRef.current?.focus();
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [onClose]);

  const handleRunTriage = async () => {
    if (title.trim().length < 4 || description.trim().length < 8) {
      setError('Enter a title (4+ chars) and description (8+ chars) before running AI Triage.');
      return;
    }
    setError(null);
    setTriageLoading(true);
    try {
      const res = await api.aiTriage(token, title, description);
      setTriage(res);
      setCategory(res.category);
      setPriority(res.priority);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'AI triage failed');
    } finally {
      setTriageLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const overridden = Boolean(
        triage && (triage.category !== category || triage.priority !== priority)
      );
      const created = await api.createTicket(token, {
        title,
        description,
        category,
        priority,
        ai_suggested_category: triage ? triage.category : null,
        ai_suggested_priority: triage ? triage.priority : null,
        ai_confidence: triage ? triage.confidence : null,
        ai_overridden: overridden,
      });
      onCreated(created);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not create ticket');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="new-ticket-title">
      <div className="modal-card">
        <div className="modal-header">
          <h2 id="new-ticket-title">Create Support Ticket</h2>
          <button type="button" className="btn-icon" onClick={onClose} aria-label="Close modal">
            ✕
          </button>
        </div>

        <form onSubmit={handleSubmit} className="stack-form">
          <div className="field">
            <label htmlFor="ticket-title">Issue Title</label>
            <input
              ref={titleInputRef}
              id="ticket-title"
              type="text"
              required
              minLength={4}
              maxLength={160}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., VPN drops every 10 minutes on Windows"
            />
          </div>

          <div className="field">
            <label htmlFor="ticket-desc">Description</label>
            <textarea
              id="ticket-desc"
              rows={3}
              required
              minLength={8}
              maxLength={3000}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Describe what happened and steps to reproduce. Any email/phone PII is auto-masked before AI analysis."
            />
          </div>

          <div className="ai-action-row">
            <button
              type="button"
              className="btn btn-ai"
              onClick={handleRunTriage}
              disabled={triageLoading}
            >
              {triageLoading ? 'Analyzing...' : '✨ AI Suggest Category & Priority'}
            </button>
            <span className="muted small">Human review &amp; override stay in control</span>
          </div>

          {triage && (
            <div className="ai-banner" aria-live="polite">
              <div className="ai-banner-head">
                <strong>
                  AI Suggestion: {triage.category.toUpperCase()} / {triage.priority.toUpperCase()}
                </strong>
                <span className="pill pill-info">
                  Confidence {Math.round(triage.confidence * 100)}% • {triage.latency_ms} ms
                </span>
              </div>
              <p className="small">{triage.reasoning}</p>
              <p className="small muted">
                <strong>Suggested first reply:</strong> {triage.suggested_reply}
              </p>
              <div className="ai-meta-tags">
                <span className="pill">
                  Engine: {triage.fallback_used ? 'Deterministic Fallback' : triage.model_used}
                </span>
                <span className={`pill ${triage.masked_pii_count > 0 ? 'pill-warn' : ''}`}>
                  PII Masked: {triage.masked_pii_count} item(s)
                </span>
              </div>
              {triage.masked_pii_count > 0 && (
                <p className="small mono masked-box">Sanitized preview: {triage.masked_preview}</p>
              )}
            </div>
          )}

          <div className="two-col">
            <div className="field">
              <label htmlFor="ticket-category">
                Category {triage && triage.category !== category ? '(Overridden)' : ''}
              </label>
              <select
                id="ticket-category"
                value={category}
                onChange={(e) => setCategory(e.target.value as TicketCategory)}
              >
                {CATEGORIES.map((c) => (
                  <option key={c} value={c}>
                    {c.charAt(0).toUpperCase() + c.slice(1)}
                  </option>
                ))}
              </select>
            </div>

            <div className="field">
              <label htmlFor="ticket-priority">
                Priority {triage && triage.priority !== priority ? '(Overridden)' : ''}
              </label>
              <select
                id="ticket-priority"
                value={priority}
                onChange={(e) => setPriority(e.target.value as TicketPriority)}
              >
                {PRIORITIES.map((p) => (
                  <option key={p} value={p}>
                    {p.charAt(0).toUpperCase() + p.slice(1)}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {error && (
            <div className="alert error" role="alert">
              {error}
            </div>
          )}

          <div className="modal-footer">
            <button type="button" className="btn btn-outline" onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? 'Submitting...' : 'Submit Ticket'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

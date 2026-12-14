import React, { useCallback, useEffect, useState } from 'react';
import { api } from './api';
import { CreateTicketModal } from './components/CreateTicketModal';
import { KbSearchPanel } from './components/KbSearchPanel';
import { KpiStrip } from './components/KpiStrip';
import { LoginView } from './components/LoginView';
import { ObservabilityPanel } from './components/ObservabilityPanel';
import { TicketDetailPanel } from './components/TicketDetailPanel';
import type { TicketListResponse, TicketOut, TokenResponse, UserPublic } from './types';

const TOKEN_STORAGE_KEY = 'supportdesk_token';
const USER_STORAGE_KEY = 'supportdesk_user';

export const App: React.FC = () => {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem(TOKEN_STORAGE_KEY));
  const [user, setUser] = useState<UserPublic | null>(() => {
    const raw = localStorage.getItem(USER_STORAGE_KEY);
    return raw ? (JSON.parse(raw) as UserPublic) : null;
  });

  const [activeTab, setActiveTab] = useState<'tickets' | 'kb' | 'observability'>('tickets');
  const [ticketData, setTicketData] = useState<TicketListResponse | null>(null);
  const [selectedTicket, setSelectedTicket] = useState<TicketOut | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showCreateModal, setShowCreateModal] = useState(false);

  // Filters
  const [statusFilter, setStatusFilter] = useState('');
  const [priorityFilter, setPriorityFilter] = useState('');
  const [overdueOnly, setOverdueOnly] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [page, setPage] = useState(1);

  const handleLogout = useCallback(() => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    localStorage.removeItem(USER_STORAGE_KEY);
    setToken(null);
    setUser(null);
    setTicketData(null);
    setSelectedTicket(null);
    setActiveTab('tickets');
  }, []);

  const fetchTickets = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const data = await api.listTickets(token, {
        page,
        page_size: 6,
        status: statusFilter || undefined,
        priority: priorityFilter || undefined,
        overdue: overdueOnly,
        search: searchQuery || undefined,
      });
      setTicketData(data);
      setSelectedTicket((prev) => {
        if (!data.items.length) return null;
        if (prev) {
          const match = data.items.find((t) => t.id === prev.id);
          if (match) return match;
        }
        return data.items[0];
      });
    } catch (err) {
      if (err instanceof Error && err.message.includes('token')) {
        handleLogout();
      } else {
        setError(err instanceof Error ? err.message : 'Failed to load tickets');
      }
    } finally {
      setLoading(false);
    }
  }, [token, page, statusFilter, priorityFilter, overdueOnly, searchQuery, handleLogout]);

  useEffect(() => {
    if (token) {
      fetchTickets();
    }
  }, [token, fetchTickets]);

  const handleAuthSuccess = (auth: TokenResponse) => {
    localStorage.setItem(TOKEN_STORAGE_KEY, auth.access_token);
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(auth.user));
    setToken(auth.access_token);
    setUser(auth.user);
    setPage(1);
    setActiveTab('tickets');
  };

  if (!token || !user) {
    return <LoginView onSuccess={handleAuthSuccess} />;
  }

  const handleTicketCreated = (created: TicketOut) => {
    setShowCreateModal(false);
    setSelectedTicket(created);
    setPage(1);
    fetchTickets();
  };

  const handleTicketUpdated = (updated: TicketOut) => {
    setSelectedTicket(updated);
    fetchTickets();
  };

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">
        Skip to main content
      </a>
      <header className="topbar">
        <div className="topbar-left">
          <span className="brand-badge">AI</span>
          <div>
            <h1>SupportDesk AI</h1>
            <span className="muted small">Spec-Driven Ticket Triage &amp; Knowledge Assistant</span>
          </div>
        </div>

        <nav className="topbar-nav" aria-label="Main workspace tabs">
          <button
            type="button"
            className={activeTab === 'tickets' ? 'nav-btn active' : 'nav-btn'}
            aria-current={activeTab === 'tickets' ? 'page' : undefined}
            onClick={() => setActiveTab('tickets')}
          >
            Ticket Queue
          </button>
          <button
            type="button"
            className={activeTab === 'kb' ? 'nav-btn active' : 'nav-btn'}
            aria-current={activeTab === 'kb' ? 'page' : undefined}
            onClick={() => setActiveTab('kb')}
          >
            KB Assistant
          </button>
          {user.role === 'agent' && (
            <button
              type="button"
              className={activeTab === 'observability' ? 'nav-btn active' : 'nav-btn'}
              aria-current={activeTab === 'observability' ? 'page' : undefined}
              onClick={() => setActiveTab('observability')}
            >
              Observability
            </button>
          )}
        </nav>

        <div className="topbar-user">
          <div className="user-chip">
            <strong>{user.name}</strong>
            <span className={`pill ${user.role === 'agent' ? 'pill-info' : ''}`}>
              {user.role.toUpperCase()}
            </span>
          </div>
          <button type="button" className="btn btn-outline btn-sm" onClick={handleLogout}>
            Sign Out
          </button>
        </div>
      </header>

      <main id="main-content" className="main-container" tabIndex={-1}>
        {ticketData && <KpiStrip summary={ticketData.summary} />}

        {activeTab === 'tickets' && (
          <>
            <section className="toolbar" aria-label="Ticket filters and actions">
              <div className="filter-group">
                <label htmlFor="search-tickets" className="sr-only">
                  Search tickets
                </label>
                <input
                  id="search-tickets"
                  type="search"
                  value={searchQuery}
                  onChange={(e) => {
                    setSearchQuery(e.target.value);
                    setPage(1);
                  }}
                  placeholder="Search title or description..."
                />

                <label htmlFor="filter-status" className="sr-only">
                  Filter by status
                </label>
                <select
                  id="filter-status"
                  value={statusFilter}
                  onChange={(e) => {
                    setStatusFilter(e.target.value);
                    setPage(1);
                  }}
                >
                  <option value="">All Statuses</option>
                  <option value="open">Open</option>
                  <option value="in_progress">In Progress</option>
                  <option value="resolved">Resolved</option>
                  <option value="closed">Closed</option>
                </select>

                <label htmlFor="filter-priority" className="sr-only">
                  Filter by priority
                </label>
                <select
                  id="filter-priority"
                  value={priorityFilter}
                  onChange={(e) => {
                    setPriorityFilter(e.target.value);
                    setPage(1);
                  }}
                >
                  <option value="">All Priorities</option>
                  <option value="critical">Critical</option>
                  <option value="high">High</option>
                  <option value="medium">Medium</option>
                  <option value="low">Low</option>
                </select>

                <label className="checkbox-label">
                  <input
                    type="checkbox"
                    checked={overdueOnly}
                    onChange={(e) => {
                      setOverdueOnly(e.target.checked);
                      setPage(1);
                    }}
                  />
                  Overdue SLA only
                </label>
              </div>

              <button
                type="button"
                className="btn btn-primary"
                onClick={() => setShowCreateModal(true)}
              >
                + New Ticket
              </button>
            </section>

            {error && (
              <div className="alert error" role="alert">
                {error}
              </div>
            )}

            <div className="split-layout">
              <section className="panel ticket-list-panel" aria-label="Tickets list">
                <div className="panel-header-inline">
                  <h2>{user.role === 'agent' ? 'All Organization Tickets' : 'My Tickets'}</h2>
                  <span className="muted small">
                    {ticketData ? `${ticketData.total} matching` : ''}
                  </span>
                </div>

                {loading && !ticketData ? (
                  <p className="muted">Loading tickets...</p>
                ) : !ticketData || ticketData.items.length === 0 ? (
                  <div className="empty-box">No tickets match the current filter.</div>
                ) : (
                  <ul className="ticket-cards">
                    {ticketData.items.map((t) => (
                      <li key={t.id}>
                        <button
                          type="button"
                          className={`ticket-card-btn ${
                            selectedTicket?.id === t.id ? 'selected' : ''
                          }`}
                          aria-pressed={selectedTicket?.id === t.id}
                          onClick={() => setSelectedTicket(t)}
                        >
                          <div className="ticket-card-top">
                            <span className="mono muted small">#{t.id}</span>
                            <div className="badge-group">
                              <span className={`badge status-${t.status}`}>
                                {t.status.replace('_', ' ')}
                              </span>
                              <span className={`badge priority-${t.priority}`}>{t.priority}</span>
                              {t.is_overdue && <span className="badge badge-overdue">OVERDUE</span>}
                            </div>
                          </div>
                          <strong className="ticket-card-title">{t.title}</strong>
                          <div className="ticket-card-meta">
                            <span>{t.category}</span>
                            <span>•</span>
                            <span>{t.created_by_name}</span>
                            <span>•</span>
                            <span>{t.comments.length} comment(s)</span>
                          </div>
                        </button>
                      </li>
                    ))}
                  </ul>
                )}

                {ticketData && ticketData.total_pages > 1 && (
                  <div className="pagination">
                    <button
                      type="button"
                      className="btn btn-outline btn-sm"
                      disabled={page <= 1}
                      onClick={() => setPage((p) => p - 1)}
                    >
                      Previous
                    </button>
                    <span className="small muted">
                      Page {ticketData.page} of {ticketData.total_pages}
                    </span>
                    <button
                      type="button"
                      className="btn btn-outline btn-sm"
                      disabled={page >= ticketData.total_pages}
                      onClick={() => setPage((p) => p + 1)}
                    >
                      Next
                    </button>
                  </div>
                )}
              </section>

              <TicketDetailPanel
                ticket={selectedTicket}
                token={token}
                userRole={user.role}
                onUpdated={handleTicketUpdated}
              />
            </div>
          </>
        )}

        {activeTab === 'kb' && <KbSearchPanel token={token} />}
        {activeTab === 'observability' && user.role === 'agent' && (
          <ObservabilityPanel token={token} />
        )}
      </main>

      <footer className="app-footer muted small">
        SupportDesk AI • Spec-Driven Full-Stack Capstone • Synthetic Training Data Only
      </footer>

      {showCreateModal && (
        <CreateTicketModal
          token={token}
          onClose={() => setShowCreateModal(false)}
          onCreated={handleTicketCreated}
        />
      )}
    </div>
  );
};

export default App;

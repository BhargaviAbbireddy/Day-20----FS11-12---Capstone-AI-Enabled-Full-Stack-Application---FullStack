import React, { useState } from 'react';
import { api } from '../api';
import type { KBSearchResult } from '../types';

interface KbSearchPanelProps {
  token: string;
}

const QUICK_QUERIES = [
  'VPN disconnects every 10 minutes on Windows',
  'Okta MFA reset account locked',
  'Docker port 8000 conflict on WSL2',
  'Cafeteria espresso machine recipe',
];

export const KbSearchPanel: React.FC<KbSearchPanelProps> = ({ token }) => {
  const [query, setQuery] = useState('');
  const [result, setResult] = useState<KBSearchResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runSearch = async (text: string) => {
    if (text.trim().length < 3) return;
    setError(null);
    setLoading(true);
    try {
      const data = await api.kbSearch(token, text.trim(), 3);
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Knowledge search failed');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    runSearch(query);
  };

  return (
    <section className="panel" aria-labelledby="kb-heading">
      <div className="panel-header">
        <div>
          <h2 id="kb-heading">AI Knowledge Base Search (RAG)</h2>
          <p className="muted small">
            Search verified runbooks &amp; resolved tickets with similarity scores and grounded citations.
          </p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="search-bar-row">
        <label htmlFor="kb-query-input" className="sr-only">
          Search knowledge base
        </label>
        <input
          id="kb-query-input"
          type="text"
          minLength={3}
          required
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Ask about VPN drops, MFA lockouts, Docker errors, or projector setup..."
        />
        <button type="submit" className="btn btn-primary" disabled={loading}>
          {loading ? 'Searching...' : 'Search KB'}
        </button>
      </form>

      <div className="chip-row">
        <span className="muted small">Try sample query:</span>
        {QUICK_QUERIES.map((q) => (
          <button
            key={q}
            type="button"
            className="chip-btn"
            onClick={() => {
              setQuery(q);
              runSearch(q);
            }}
          >
            {q}
          </button>
        ))}
      </div>

      {error && (
        <div className="alert error" role="alert">
          {error}
        </div>
      )}

      {result && (
        <div className="kb-results">
          <div className="kb-status-row">
            <strong>{result.message}</strong>
            <span className="pill">{result.latency_ms} ms</span>
            {result.index_source && (
              <span className={`pill ${result.cache_hit ? 'pill-success' : 'pill-info'}`}>
                Index: {result.index_source}
              </span>
            )}
          </div>

          {!result.found ? (
            <div className="empty-box">
              No KB article exceeded the similarity threshold. Out-of-scope queries return an explicit fallback instead of hallucinating.
            </div>
          ) : (
            <div className="kb-cards">
              {result.hits.map((hit) => (
                <article key={hit.id} className="kb-card">
                  <div className="kb-card-head">
                    <span className="mono pill pill-info">{hit.id}</span>
                    <span className="pill">{hit.category}</span>
                    <span className="pill pill-success">
                      Match {Math.round(hit.score * 100)}%
                    </span>
                  </div>
                  <h3>{hit.title}</h3>
                  <p>{hit.solution}</p>
                </article>
              ))}
            </div>
          )}
        </div>
      )}
    </section>
  );
};

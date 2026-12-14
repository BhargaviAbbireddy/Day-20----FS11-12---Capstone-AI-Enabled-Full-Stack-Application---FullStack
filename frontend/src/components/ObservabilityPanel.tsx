import React, { useEffect, useState } from 'react';
import { api } from '../api';
import type { MetricsSummary } from '../types';

interface ObservabilityPanelProps {
  token: string;
}

export const ObservabilityPanel: React.FC<ObservabilityPanelProps> = ({ token }) => {
  const [metrics, setMetrics] = useState<MetricsSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadMetrics = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.metrics(token);
      setMetrics(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load telemetry');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMetrics();
  }, [token]);

  if (loading) return <div className="panel">Loading observability telemetry...</div>;
  if (error) return <div className="alert error">{error}</div>;
  if (!metrics) return null;

  return (
    <section className="panel" aria-labelledby="obs-heading">
      <div className="panel-header">
        <div>
          <h2 id="obs-heading">Observability, Latency &amp; LLM Cost Telemetry</h2>
          <p className="muted small">
            Live OpenTelemetry request timing, token accounting, PII redactions, and fallback resilience.
          </p>
        </div>
        <button type="button" className="btn btn-outline btn-sm" onClick={loadMetrics}>
          Refresh Metrics
        </button>
      </div>

      <div className="kpi-grid">
        <div className="kpi-card">
          <span className="kpi-label">API Requests (Errors)</span>
          <strong className="kpi-value">
            {metrics.total_requests} ({metrics.error_requests})
          </strong>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">API Latency p50 / p95</span>
          <strong className="kpi-value accent-blue">
            {metrics.api_p50_ms} / {metrics.api_p95_ms} ms
          </strong>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">AI Calls (Fallback Rate)</span>
          <strong className="kpi-value accent-amber">
            {metrics.total_ai_calls} ({metrics.fallback_rate_pct}%)
          </strong>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Total Tokens (In / Out)</span>
          <strong className="kpi-value">
            {metrics.total_input_tokens} / {metrics.total_output_tokens}
          </strong>
        </div>
        <div className="kpi-card">
          <span className="kpi-label">Estimated LLM Cost</span>
          <strong className="kpi-value accent-green">
            ${metrics.total_estimated_cost_usd.toFixed(5)}
          </strong>
        </div>
      </div>

      <h3 className="section-subhead">Recent AI Telemetry Events</h3>
      <div className="table-wrap">
        <table className="data-table">
          <caption className="sr-only">Recent AI invocation telemetry events</caption>
          <thead>
            <tr>
              <th scope="col">ID</th>
              <th scope="col">Endpoint</th>
              <th scope="col">Model / Engine</th>
              <th scope="col">Fallback</th>
              <th scope="col">Latency</th>
              <th scope="col">Tokens (In/Out)</th>
              <th scope="col">PII Masked</th>
              <th scope="col">Cost (USD)</th>
            </tr>
          </thead>
          <tbody>
            {metrics.recent_ai_logs.map((row) => (
              <tr key={row.id}>
                <td className="mono">#{row.id}</td>
                <td className="mono">{row.endpoint}</td>
                <td>{row.model_used}</td>
                <td>
                  <span className={`pill ${row.fallback_used ? 'pill-warn' : 'pill-success'}`}>
                    {row.fallback_used ? 'Fallback' : 'Live LLM'}
                  </span>
                </td>
                <td>{row.latency_ms} ms</td>
                <td>
                  {row.input_tokens} / {row.output_tokens}
                </td>
                <td>{row.masked_pii_count}</td>
                <td className="mono">${row.estimated_cost_usd.toFixed(5)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
};

import React from 'react';
import type { TicketListResponse } from '../types';

interface KpiStripProps {
  summary: TicketListResponse['summary'];
}

export const KpiStrip: React.FC<KpiStripProps> = ({ summary }) => {
  return (
    <section className="kpi-grid" aria-label="Ticket summary metrics">
      <div className="kpi-card">
        <span className="kpi-label">Total Visible</span>
        <strong className="kpi-value">{summary.total}</strong>
      </div>
      <div className="kpi-card">
        <span className="kpi-label">Open Queue</span>
        <strong className="kpi-value accent-blue">{summary.open}</strong>
      </div>
      <div className="kpi-card">
        <span className="kpi-label">In Progress</span>
        <strong className="kpi-value accent-amber">{summary.in_progress}</strong>
      </div>
      <div className="kpi-card">
        <span className="kpi-label">Overdue SLA</span>
        <strong className={`kpi-value ${summary.overdue > 0 ? 'accent-red' : 'accent-green'}`}>
          {summary.overdue}
        </strong>
      </div>
      <div className="kpi-card">
        <span className="kpi-label">Resolved / Closed</span>
        <strong className="kpi-value accent-green">{summary.resolved + summary.closed}</strong>
      </div>
    </section>
  );
};

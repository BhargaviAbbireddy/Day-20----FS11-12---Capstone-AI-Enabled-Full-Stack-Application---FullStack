export type Role = 'employee' | 'agent';
export type TicketCategory = 'hardware' | 'software' | 'network' | 'access' | 'facilities' | 'other';
export type TicketPriority = 'low' | 'medium' | 'high' | 'critical';
export type TicketStatus = 'open' | 'in_progress' | 'resolved' | 'closed';

export interface UserPublic {
  id: number;
  name: string;
  email: string;
  role: Role;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: UserPublic;
}

export interface CommentOut {
  id: number;
  ticket_id: number;
  author_id: number;
  author_name: string;
  author_role: Role;
  body: string;
  created_at: string;
}

export interface TicketOut {
  id: number;
  title: string;
  description: string;
  category: TicketCategory;
  priority: TicketPriority;
  status: TicketStatus;
  sla_due_at: string;
  is_overdue: boolean;
  ai_suggested_category: TicketCategory | null;
  ai_suggested_priority: TicketPriority | null;
  ai_confidence: number | null;
  ai_overridden: boolean;
  created_by: number;
  created_by_name: string;
  created_at: string;
  updated_at: string;
  comments: CommentOut[];
}

export interface TicketListResponse {
  items: TicketOut[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  summary: {
    total: number;
    open: number;
    in_progress: number;
    resolved: number;
    closed: number;
    overdue: number;
  };
}

export interface AITriageResult {
  category: TicketCategory;
  priority: TicketPriority;
  confidence: number;
  reasoning: string;
  suggested_reply: string;
  masked_pii_count: number;
  masked_preview: string;
  model_used: string;
  fallback_used: boolean;
  latency_ms: number;
  input_tokens: number;
  output_tokens: number;
  estimated_cost_usd: number;
}

export interface KBHit {
  id: string;
  title: string;
  category: string;
  solution: string;
  score: number;
  source_type: string;
}

export interface KBSearchResult {
  query: string;
  found: boolean;
  message: string;
  hits: KBHit[];
  latency_ms: number;
  cache_hit?: boolean;
  index_source?: string;
}

export interface AITelemetryItem {
  id: number;
  endpoint: string;
  model_used: string;
  fallback_used: boolean;
  latency_ms: number;
  input_tokens: number;
  output_tokens: number;
  estimated_cost_usd: number;
  masked_pii_count: number;
  created_at: string;
}

export interface MetricsSummary {
  total_requests: number;
  error_requests: number;
  api_p50_ms: number;
  api_p95_ms: number;
  total_ai_calls: number;
  fallback_calls: number;
  fallback_rate_pct: number;
  total_input_tokens: number;
  total_output_tokens: number;
  total_estimated_cost_usd: number;
  ai_p95_ms: number;
  recent_ai_logs: AITelemetryItem[];
}

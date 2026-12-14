import type {
  AITriageResult,
  CommentOut,
  KBSearchResult,
  MetricsSummary,
  TicketCategory,
  TicketListResponse,
  TicketOut,
  TicketPriority,
  TicketStatus,
  TokenResponse,
  UserPublic,
} from './types';

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? '';

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null
): Promise<T> {
  const headers = new Headers(options.headers);
  if (!headers.has('Content-Type') && options.body) {
    headers.set('Content-Type', 'application/json');
  }
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const data = await response.json();
      message = data.detail || data.title || message;
    } catch {
      // keep fallback message
    }
    throw new ApiError(response.status, message);
  }
  return (await response.json()) as T;
}

export const api = {
  login: (email: string, password: string) =>
    request<TokenResponse>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),

  register: (name: string, email: string, password: string) =>
    request<TokenResponse>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify({ name, email, password, role: 'employee' }),
    }),

  me: (token: string) => request<UserPublic>('/api/auth/me', {}, token),

  listTickets: (
    token: string,
    params: {
      page?: number;
      page_size?: number;
      status?: string;
      priority?: string;
      overdue?: boolean;
      search?: string;
    }
  ) => {
    const query = new URLSearchParams();
    if (params.page) query.set('page', String(params.page));
    if (params.page_size) query.set('page_size', String(params.page_size));
    if (params.status) query.set('status', params.status);
    if (params.priority) query.set('priority', params.priority);
    if (params.overdue) query.set('overdue', 'true');
    if (params.search?.trim()) query.set('search', params.search.trim());
    return request<TicketListResponse>(`/api/tickets?${query.toString()}`, {}, token);
  },

  createTicket: (
    token: string,
    payload: {
      title: string;
      description: string;
      category: TicketCategory;
      priority: TicketPriority;
      ai_suggested_category?: TicketCategory | null;
      ai_suggested_priority?: TicketPriority | null;
      ai_confidence?: number | null;
      ai_overridden?: boolean;
    }
  ) =>
    request<TicketOut>(
      '/api/tickets',
      { method: 'POST', body: JSON.stringify(payload) },
      token
    ),

  updateTicket: (
    token: string,
    ticketId: number,
    payload: { status?: TicketStatus; priority?: TicketPriority; category?: TicketCategory }
  ) =>
    request<TicketOut>(
      `/api/tickets/${ticketId}`,
      { method: 'PATCH', body: JSON.stringify(payload) },
      token
    ),

  addComment: (token: string, ticketId: number, body: string) =>
    request<CommentOut>(
      `/api/tickets/${ticketId}/comments`,
      { method: 'POST', body: JSON.stringify({ body }) },
      token
    ),

  aiTriage: (token: string, title: string, description: string) =>
    request<AITriageResult>(
      '/api/ai/triage',
      { method: 'POST', body: JSON.stringify({ title, description }) },
      token
    ),

  kbSearch: (token: string, query: string, top_k = 3) =>
    request<KBSearchResult>(
      '/api/ai/kb-search',
      { method: 'POST', body: JSON.stringify({ query, top_k }) },
      token
    ),

  metrics: (token: string) => request<MetricsSummary>('/api/metrics', {}, token),
};

import { Scope, Assessment, Job, Finding, EngineItem, AuditLog, User } from '../types';

const configuredApiUrl = import.meta.env.VITE_API_URL?.trim();
const API_BASE = configuredApiUrl
  ? `${configuredApiUrl.replace(/\/+$/, '')}/api/v1`
  : '/api/v1';

async function fetchJSON<T>(url: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem('aegis_token');
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${url}`, { ...options, headers });
  if (!res.ok) {
    if (res.status === 401) {
      localStorage.removeItem('aegis_token');
      window.dispatchEvent(new Event('aegis:unauthorized'));
    }
    const err = await res.json().catch(() => ({ detail: `API Request Failed (${res.status})` }));
    throw new Error(err.detail || `API Request Failed (${res.status})`);
  }
  return res.json();
}

export const api = {
  // Auth
  login: async (username: string, password: string): Promise<{ access_token: string; token_type: string; user: User }> => {
    const formData = new URLSearchParams();
    formData.append('username', username);
    formData.append('password', password);
    const res = await fetch(`${API_BASE}/auth/login`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: 'Invalid username or password' }));
      throw new Error(err.detail || 'Login failed');
    }
    const data = await res.json();
    localStorage.setItem('aegis_token', data.access_token);
    return data;
  },
  getMe: () => fetchJSON<User>('/auth/me'),
  logout: () => {
    localStorage.removeItem('aegis_token');
  },

  // Scopes
  getScopes: () => fetchJSON<Scope[]>('/scope/'),
  createScope: (data: Partial<Scope>) => fetchJSON<Scope>('/scope/', { method: 'POST', body: JSON.stringify(data) }),
  validateScope: (scope_id: number, target: string, port?: number, protocol?: string) =>
    fetchJSON<{ is_allowed: boolean; reason: string }>('/scope/validate', {
      method: 'POST',
      body: JSON.stringify({ scope_id, target, port, protocol }),
    }),

  // Assessments
  getAssessments: () => fetchJSON<Assessment[]>('/assessments/'),
  createAssessment: (data: { title: string; description?: string; target: string; engine: string; scope_id: number }) =>
    fetchJSON<Assessment>('/assessments/', { method: 'POST', body: JSON.stringify(data) }),

  // Jobs
  getJobs: () => fetchJSON<Job[]>('/jobs/'),
  launchJob: (assessment_id: number, parameters: Record<string, unknown> = {}) =>
    fetchJSON<Job>('/jobs/launch', { method: 'POST', body: JSON.stringify({ assessment_id, parameters }) }),

  // Findings
  getFindings: (assessment_id?: number) =>
    fetchJSON<Finding[]>(`/findings/${assessment_id ? `?assessment_id=${assessment_id}` : ''}`),

  // Reports
  generateReport: (assessment_id: number, format = 'markdown') =>
    fetchJSON<{ content: string }>('/reports/generate', {
      method: 'POST',
      body: JSON.stringify({ assessment_id, format }),
    }),

  // Engines Matrix
  getEngineMatrix: () => fetchJSON<EngineItem[]>('/engines/'),

  // Audit Logs
  getAuditLogs: () => fetchJSON<AuditLog[]>('/audit/'),
};

/**
 * The single door to the backend.
 *
 * Nothing else in the app calls fetch(). That keeps three guarantees in one
 * place: the Bearer header, the error envelope, and silent token refresh.
 *
 * Tokens live in memory + sessionStorage, never localStorage — a token that
 * survives the tab outlives the reason it was issued.
 */

import type {
  AnonymousQuestion,
  AskResponse,
  ClassStudent,
  Detail,
  GlossaryItem,
  Language,
  LectureDetail,
  LectureListItem,
  LoginResponse,
  MomentsResponse,
  NotesResponse,
  SignedAsset,
  StatusResponse,
  StudentProfile,
  User,
  VisualExplanation,
} from '@/types/api.generated';
import { clearSession, getAccessToken, getRefreshToken, setSession } from '@/lib/auth';

const BASE = '/api/v1';

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly requestId?: string,
  ) {
    super(message);
    this.name = 'ApiError';
  }

  /** A refusal is a 200, so this only ever means a real failure. */
  get isAuth() {
    return this.status === 401;
  }
  get isNotReady() {
    return this.status === 422;
  }
  get isMissing() {
    return this.status === 404;
  }
}

async function toApiError(res: Response): Promise<ApiError> {
  let code = 'UNKNOWN';
  let message = 'Something went wrong.';
  let requestId: string | undefined;
  try {
    const body = await res.json();
    if (body?.error) {
      code = body.error.code ?? code;
      message = body.error.message ?? message;
      requestId = body.error.requestId;
    }
  } catch {
    /* a non-JSON body is itself the failure; keep the defaults */
  }
  return new ApiError(res.status, code, message, requestId);
}

let refreshInFlight: Promise<boolean> | null = null;

/** Single-flight refresh: ten parallel 401s must not fire ten refreshes. */
async function refreshOnce(): Promise<boolean> {
  if (refreshInFlight) return refreshInFlight;
  const token = getRefreshToken();
  if (!token) return false;

  refreshInFlight = (async () => {
    try {
      const res = await fetch(`${BASE}/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refreshToken: token }),
      });
      if (!res.ok) {
        clearSession();
        return false;
      }
      const data = await res.json();
      setSession({ accessToken: data.accessToken, refreshToken: data.refreshToken });
      return true;
    } catch {
      clearSession();
      return false;
    } finally {
      refreshInFlight = null;
    }
  })();

  return refreshInFlight;
}

interface RequestOptions {
  method?: string;
  body?: unknown;
  formData?: FormData;
  signal?: AbortSignal;
  /** Internal: prevents an infinite refresh loop. */
  retried?: boolean;
}

async function request<T>(path: string, opts: RequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = {};
  const token = getAccessToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (opts.body !== undefined) headers['Content-Type'] = 'application/json';

  const res = await fetch(`${BASE}${path}`, {
    method: opts.method ?? 'GET',
    headers,
    body: opts.formData ?? (opts.body !== undefined ? JSON.stringify(opts.body) : undefined),
    signal: opts.signal,
  });

  if (res.status === 401 && !opts.retried && getRefreshToken()) {
    if (await refreshOnce()) return request<T>(path, { ...opts, retried: true });
  }

  if (!res.ok) throw await toApiError(res);
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  // ─── auth ───────────────────────────────────────────────────────────────
  login: (email: string, password: string) =>
    request<LoginResponse>('/auth/login', { method: 'POST', body: { email, password } }),

  logout: (refreshToken: string | null) =>
    request<{ ok: boolean }>('/auth/logout', { method: 'POST', body: { refreshToken } }),

  me: () => request<User>('/auth/me'),

  // ─── lectures ───────────────────────────────────────────────────────────
  listLectures: (params: { status?: string; limit?: number } = {}) => {
    const q = new URLSearchParams();
    if (params.status) q.set('status', params.status);
    if (params.limit) q.set('limit', String(params.limit));
    const suffix = q.toString() ? `?${q}` : '';
    return request<{ items: LectureListItem[]; nextCursor: string | null }>(`/lectures${suffix}`);
  },

  getLecture: (id: string) => request<LectureDetail>(`/lectures/${id}`),

  /** The one action a teacher performs. Returns in under 3 seconds. */
  createLecture: (form: FormData) =>
    request<{ id: string; title: string; processingStatus: string; statusUrl: string }>(
      '/lectures',
      { method: 'POST', formData: form },
    ),

  deleteLecture: (id: string) => request<void>(`/lectures/${id}`, { method: 'DELETE' }),

  // ─── status ─────────────────────────────────────────────────────────────
  getStatus: (id: string, signal?: AbortSignal) =>
    request<StatusResponse>(`/lectures/${id}/status`, { signal }),

  /** Recovery, not approval: it re-attempts a failed stage, nothing more. */
  retry: (id: string) =>
    request<{ lectureId: string; resumed: boolean }>(`/lectures/${id}/retry`, { method: 'POST' }),

  // ─── content ────────────────────────────────────────────────────────────
  getMoments: (id: string, lang: Language) =>
    request<MomentsResponse>(`/lectures/${id}/moments?lang=${lang}`),

  /** Persona is resolved server-side — deliberately not a parameter here. */
  getNotes: (id: string, lang: Language, detail: Detail) =>
    request<NotesResponse>(`/lectures/${id}/notes?lang=${lang}&detail=${detail}`),

  getGlossary: (id: string, lang: Language) =>
    request<{ lectureId: string; language: Language; items: GlossaryItem[] }>(
      `/lectures/${id}/glossary?lang=${lang}`,
    ),

  explainVisual: (id: string, assetId: string, lang: Language, detail: Detail) =>
    request<VisualExplanation>(
      `/lectures/${id}/explain-visual/${assetId}?lang=${lang}&detail=${detail}`,
    ),

  assetUrl: (id: string, assetId: string) =>
    request<SignedAsset>(`/lectures/${id}/assets/${assetId}/url`),

  // ─── ask ────────────────────────────────────────────────────────────────
  /** Stateless: no history is sent. A rendered thread is display, not context. */
  ask: (id: string, body: { question: string; language: Language; detail: Detail; intent?: string }) =>
    request<AskResponse>(`/lectures/${id}/ask`, { method: 'POST', body }),

  listQuestions: (id: string) =>
    request<{ items: AnonymousQuestion[] }>(`/lectures/${id}/questions`),

  // ─── class + student ────────────────────────────────────────────────────
  classSheet: (classCode: string) =>
    request<{ classCode: string; items: ClassStudent[] }>(`/classes/${classCode}/students`),

  myProfile: () => request<StudentProfile>('/students/me/profile'),

  submitAssessment: (answers: number[]) =>
    request<{ thinkingBand: string; commBand: string; updatedAt: string }>(
      '/students/me/assessment',
      { method: 'POST', body: { answers } },
    ),

  health: () => request<Record<string, unknown>>('/health'),
};

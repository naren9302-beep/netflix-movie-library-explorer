const API_ROOT = ''

/**
 * Small fetch wrapper used by every API helper.
 * Vite proxies these relative paths to the FastAPI backend during local dev.
 */
async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_ROOT}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
  })

  const text = await res.text()
  const body = text ? JSON.parse(text) : null

  if (!res.ok) {
    const detail = body?.detail ?? res.statusText
    throw new Error(typeof detail === 'string' ? detail : JSON.stringify(detail))
  }

  return body as T
}

export type MovieSource = 'drive' | 'manual'

export interface MovieDTO {
  id: string
  title: string
  release_year: number | null
  genres: string[]
  rating: number | null
  source: MovieSource
  extra: Record<string, unknown>
}

export interface DashboardStats {
  total_movie_count: number
  average_rating: number | null
  movies_with_rating: number
  manual_movie_count: number
  top_genres: Array<{ name: string; count: number }>
  movies_by_year: Array<{ year: number; count: number; movie_ids: string[] }>
}

export interface PaginatedMovies {
  items: MovieDTO[]
  total: number
  offset: number
  limit: number
}

export interface AuthStatus {
  authenticated: boolean
  message: string
}

export interface SyncResult {
  mode: string
  files_processed: string[]
  titles_imported: number
  warnings: string[]
}

export const api = {
  // Runtime and ingestion metadata used by the page header.
  health: () => fetchJson<{ ok: boolean }>('/health'),
  authStatus: () => fetchJson<AuthStatus>('/api/auth/status'),
  dashboardStats: () => fetchJson<DashboardStats>('/api/dashboard/stats'),
  lastSync: () => fetchJson<SyncResult | { detail?: string }>('/api/sync/last'),

  // Catalogue reads. These endpoints never query a database; the backend reads its in-memory repository.
  searchMovies: (title: string) =>
    fetchJson<MovieDTO[]>('/api/movies/search?' + new URLSearchParams({ title }).toString()),
  filterMovies: (params: { genre?: string; min_rating?: number; year?: number }) => {
    const q = new URLSearchParams()
    if (params.genre) q.set('genre', params.genre)
    if (params.min_rating != null) q.set('min_rating', String(params.min_rating))
    if (params.year != null) q.set('year', String(params.year))
    return fetchJson<MovieDTO[]>('/api/movies/filter?' + q.toString())
  },
  topRated: (limit: number, offset: number) =>
    fetchJson<PaginatedMovies>(
      '/api/movies/top-rated?' +
        new URLSearchParams({
          limit: String(limit),
          offset: String(offset),
        }).toString(),
    ),
  moviesByIds: (ids: string[]) =>
    fetchJson<PaginatedMovies>(
      '/api/movies?' +
        ids.map((id) => `ids=${encodeURIComponent(id)}`).join('&') +
        '&limit=500&offset=0',
    ),
  movieDetail: (id: string) => fetchJson<MovieDTO>(`/api/movies/${id}`),

  // Mutations affect only backend memory. Manual movies are intentionally not written back to Google Drive.
  createMovie: (payload: {
    title: string
    release_year?: number | null
    genres?: string[]
    rating?: number | null
  }) =>
    fetchJson<MovieDTO>('/api/movies', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  syncDrive: () =>
    fetchJson<SyncResult>('/api/sync/drive', {
      method: 'POST',
    }),
  bootstrapSamples: (force: boolean) =>
    fetchJson<SyncResult>('/api/bootstrap/samples?' + new URLSearchParams({ force: String(force) }), {
      method: 'POST',
    }),
}

export function backendOrigin(): string {
  // OAuth needs an absolute backend URL because Google redirects outside the Vite proxy.
  return import.meta.env.VITE_BACKEND_ORIGIN ?? 'http://127.0.0.1:8000'
}

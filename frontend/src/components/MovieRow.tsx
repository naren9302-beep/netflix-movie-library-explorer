import type { MovieDTO } from '../api'
import { formatGenres } from '../utils/forms'

interface MovieRowProps {
  movie: MovieDTO
  onOpen: (id: string) => void
  showSource?: boolean
  compact?: boolean
}

/**
 * Shared clickable movie row used by search, filter, year, and ranking views.
 * Keeping this in one place makes each list component focus on its data source.
 */
export function MovieRow({ movie, onOpen, showSource = false, compact = false }: MovieRowProps) {
  return (
    <button type="button" className="movie-row-link" onClick={() => onOpen(movie.id)}>
      <div>
        <strong>{movie.title}</strong>
        <div className="muted micro">
          {compact
            ? `${movie.release_year ?? '-'} · ★ ${movie.rating ?? '?'}`
            : `${formatGenres(movie.genres)} · ★ ${movie.rating ?? '?'}`}
        </div>
      </div>
      {showSource ? <span className={`chip ${movie.source}`}>{movie.source}</span> : null}
    </button>
  )
}

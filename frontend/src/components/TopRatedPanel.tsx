import type { MovieDTO } from '../api'

interface TopRatedPanelProps {
  movies: MovieDTO[]
  total: number | null
  busy: boolean
  onLoadMore: () => void
  onOpenMovie: (id: string) => void
}

export function TopRatedPanel({ movies, total, busy, onLoadMore, onOpenMovie }: TopRatedPanelProps) {
  const allLoaded = total !== null && movies.length >= total

  return (
    <section className="panel">
      <div className="panel-head">
        <h2>Top-rated leaderboard</h2>
        <p className="muted micro">Each tap reveals the next ordered slice straight from `/api/movies/top-rated`.</p>
      </div>
      <button type="button" className="ghost" disabled={busy || allLoaded} onClick={onLoadMore}>
        {busy ? 'Fetching...' : allLoaded ? 'Fully revealed' : 'Reveal next 5'}
      </button>
      <div className="muted micro">
        Showing {movies.length} / {total === null ? '...' : total}
      </div>
      <ol className="ranked">
        {movies.map((movie, idx) => (
          <li key={`${movie.id}-${idx}`}>
            <button type="button" className="movie-row-link" onClick={() => onOpenMovie(movie.id)}>
              <div>
                <span className="index">{idx + 1}</span>
                <strong>{movie.title}</strong>
              </div>
              <div className="muted">★ {movie.rating ?? '?'}</div>
            </button>
          </li>
        ))}
      </ol>
    </section>
  )
}

import type { DashboardStats, MovieDTO } from '../api'

interface YearAccordionProps {
  years: DashboardStats['movies_by_year']
  cache: Record<string, MovieDTO[]>
  loadingYear: string | null
  onToggleYear: (year: number, ids: string[]) => void
  onOpenMovie: (id: string) => void
}

export function YearAccordion({ years, cache, loadingYear, onToggleYear, onOpenMovie }: YearAccordionProps) {
  return (
    <section className="panel span-3">
      <div className="panel-head">
        <h2>Movies categorized by release year</h2>
        <p className="muted micro">Expand to hydrate concrete titles via batched IDs.</p>
      </div>
      <div className="accordion">
        {years.map(({ year, count, movie_ids }) => {
          const key = `${year}`
          const loadedMovies = cache[key]

          return (
            <div key={year} className="accordion-card">
              <button
                type="button"
                className="accordion-toggle"
                onClick={() => onToggleYear(year, movie_ids)}
                disabled={loadingYear === key}
              >
                <strong>{year}</strong>
                <span className="muted">{count} movies</span>
              </button>
              {loadedMovies ? (
                <ul className="inline-list card-list tight inner">
                  {loadedMovies.map((movie) => (
                    <li key={movie.id}>
                      <button type="button" className="movie-row-link" onClick={() => onOpenMovie(movie.id)}>
                        {movie.title} <span className="muted">· ★ {movie.rating ?? '?'}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              ) : null}
            </div>
          )
        })}
      </div>
    </section>
  )
}

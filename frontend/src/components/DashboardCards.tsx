import type { DashboardStats } from '../api'

interface DashboardCardsProps {
  stats: DashboardStats | null
}

export function DashboardCards({ stats }: DashboardCardsProps) {
  if (!stats) {
    return <section className="dashboard-grid muted">Hydrating aggregates...</section>
  }

  return (
    <section className="dashboard-grid">
      <article className="stat-card accent">
        <p className="label">Movies indexed</p>
        <strong className="stat-number">{stats.total_movie_count}</strong>
      </article>
      <article className="stat-card">
        <p className="label">Average rating</p>
        <strong className="stat-number">{stats.average_rating ?? 'n/a'}</strong>
        <p className="muted micro">{stats.movies_with_rating} rated titles</p>
      </article>
      <article className="stat-card">
        <p className="label">Manually curated adds</p>
        <strong className="stat-number">{stats.manual_movie_count}</strong>
      </article>
      <article className="stat-card span-3">
        <p className="label">Top 5 genres (by volume)</p>
        <div className="pill-row">
          {stats.top_genres.map((genre) => (
            <span key={genre.name} className="pill">
              {genre.name} · <strong>{genre.count}</strong>
            </span>
          ))}
        </div>
      </article>
    </section>
  )
}

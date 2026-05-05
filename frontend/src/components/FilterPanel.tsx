import { useState, type FormEvent } from 'react'
import type { MovieDTO } from '../api'
import { optionalNumber } from '../utils/forms'
import { MovieRow } from './MovieRow'

export interface MovieFilterValues {
  genre?: string
  min_rating?: number
  year?: number
}

interface FilterPanelProps {
  results: MovieDTO[]
  busy: boolean
  onFilter: (values: MovieFilterValues) => Promise<void>
  onOpenMovie: (id: string) => void
}

export function FilterPanel({ results, busy, onFilter, onOpenMovie }: FilterPanelProps) {
  const [genre, setGenre] = useState('')
  const [minRating, setMinRating] = useState('')
  const [year, setYear] = useState('')

  const submit = async (evt: FormEvent) => {
    evt.preventDefault()
    await onFilter({
      genre: genre.trim() || undefined,
      min_rating: optionalNumber(minRating),
      year: optionalNumber(year),
    })
  }

  return (
    <section className="panel accent-border">
      <div className="panel-head">
        <h2>Technical filters {'->'} API-backed</h2>
        <p className="muted micro">Hits GET /api/movies/filter mirroring integrations.</p>
      </div>
      <form onSubmit={submit} className="filter-grid">
        <label>
          Genre substring
          <input value={genre} onChange={(event) => setGenre(event.target.value)} placeholder="sci" />
        </label>
        <label>
          Min rating
          <input
            inputMode="decimal"
            value={minRating}
            onChange={(event) => setMinRating(event.target.value)}
            placeholder="7.5"
          />
        </label>
        <label>
          Year
          <input inputMode="numeric" value={year} onChange={(event) => setYear(event.target.value)} placeholder="2019" />
        </label>
        <button type="submit" className="primary" disabled={busy}>
          Fetch filtered catalogue
        </button>
      </form>
      <ul className="card-list tight">
        {results.map((movie) => (
          <li key={movie.id}>
            <MovieRow movie={movie} onOpen={onOpenMovie} compact />
          </li>
        ))}
      </ul>
    </section>
  )
}

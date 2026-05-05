import { useState, type FormEvent } from 'react'
import type { MovieDTO } from '../api'
import { MovieRow } from './MovieRow'

interface SearchPanelProps {
  results: MovieDTO[]
  busy: boolean
  onSearch: (title: string) => Promise<void>
  onOpenMovie: (id: string) => void
}

export function SearchPanel({ results, busy, onSearch, onOpenMovie }: SearchPanelProps) {
  const [query, setQuery] = useState('')

  const submit = async (evt: FormEvent) => {
    evt.preventDefault()
    if (!query.trim()) return
    await onSearch(query.trim())
  }

  return (
    <section className="panel">
      <div className="panel-head">
        <h2>Search by title</h2>
        <p className="muted micro">Substring match against normalized Drive + manual catalogue.</p>
      </div>
      <form onSubmit={submit} className="stack-form">
        <input
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="e.g. Silent Frequency"
          minLength={2}
        />
        <button type="submit" disabled={busy}>
          {busy ? 'Searching...' : 'Search'}
        </button>
      </form>

      <ul className="card-list tight">
        {results.map((movie) => (
          <li key={movie.id}>
            <MovieRow movie={movie} onOpen={onOpenMovie} showSource />
          </li>
        ))}
      </ul>
    </section>
  )
}

import { useState, type FormEvent } from 'react'
import { clampRating, optionalNumberOrNull, parseCommaList } from '../utils/forms'

export interface CreateMovieValues {
  title: string
  release_year: number | null
  genres: string[]
  rating: number | null
}

interface AddMovieFormProps {
  busy: boolean
  onCreate: (values: CreateMovieValues) => Promise<void>
}

export function AddMovieForm({ busy, onCreate }: AddMovieFormProps) {
  const [title, setTitle] = useState('')
  const [year, setYear] = useState('')
  const [genres, setGenres] = useState('')
  const [rating, setRating] = useState('')

  const reset = () => {
    setTitle('')
    setYear('')
    setGenres('')
    setRating('')
  }

  const submit = async (evt: FormEvent) => {
    evt.preventDefault()
    await onCreate({
      title: title.trim(),
      release_year: optionalNumberOrNull(year),
      genres: parseCommaList(genres),
      rating: clampRating(optionalNumberOrNull(rating)),
    })
    reset()
  }

  return (
    <section className="panel accent-border span-3">
      <div className="panel-head">
        <h2>Add movie (does not mutate Google Drive)</h2>
      </div>
      <form onSubmit={submit} className="creator-grid">
        <label className="span-2">
          Title
          <input required value={title} onChange={(event) => setTitle(event.target.value)} />
        </label>
        <label>
          Release year (optional)
          <input inputMode="numeric" value={year} onChange={(event) => setYear(event.target.value)} />
        </label>
        <label>
          Rating /10 (optional)
          <input inputMode="decimal" value={rating} onChange={(event) => setRating(event.target.value)} />
        </label>
        <label className="span-2">
          Genres (comma separated)
          <input value={genres} onChange={(event) => setGenres(event.target.value)} placeholder="Thriller, Sci-Fi" />
        </label>
        <button className="primary" type="submit" disabled={busy}>
          Persist in-memory catalogue
        </button>
      </form>
    </section>
  )
}

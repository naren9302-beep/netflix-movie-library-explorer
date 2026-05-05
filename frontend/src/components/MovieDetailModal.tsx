import type { MovieDTO } from '../api'

interface MovieDetailModalProps {
  movie: MovieDTO | null
  onClose: () => void
}

export function MovieDetailModal({ movie, onClose }: MovieDetailModalProps) {
  if (!movie) return null

  return (
    <dialog open className="detail-modal">
      <div className="modal-sheet">
        <header>
          <div>
            <p className="eyebrow">Metadata</p>
            <h2>{movie.title}</h2>
          </div>
          <button type="button" className="ghost" onClick={onClose}>
            Close
          </button>
        </header>
        <dl className="detail-grid">
          <div>
            <dt>Source</dt>
            <dd>{movie.source}</dd>
          </div>
          <div>
            <dt>Release year</dt>
            <dd>{movie.release_year ?? 'Unknown'}</dd>
          </div>
          <div>
            <dt>Genres</dt>
            <dd>{movie.genres.length ? movie.genres.join(', ') : 'Not specified'}</dd>
          </div>
          <div>
            <dt>Rating</dt>
            <dd>{movie.rating ?? 'Not recorded'}</dd>
          </div>
          <div className="span-2">
            <dt>Raw extras</dt>
            <dd>
              <pre className="extras">{JSON.stringify(movie.extra, null, 2)}</pre>
            </dd>
          </div>
          <div className="muted micro span-2">
            Stable id `{movie.id}` - regenerated from deterministic Drive hash or random uuid for inserts.
          </div>
        </dl>
      </div>
    </dialog>
  )
}

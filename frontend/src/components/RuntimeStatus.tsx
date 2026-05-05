import type { AuthStatus, SyncResult } from '../api'

interface RuntimeStatusProps {
  auth: AuthStatus | null
  sync: SyncResult | { detail?: string } | null
}

export function RuntimeStatus({ auth, sync }: RuntimeStatusProps) {
  // Sample data mode is a valid local/demo state. In that mode OAuth is not
  // required, so we avoid showing a red "missing token" warning.
  const isSampleMode = Boolean(sync && 'mode' in sync && sync.mode === 'sample_data')
  const tokenLabel = isSampleMode ? 'Not required' : auth?.authenticated ? 'Healthy' : 'Missing / expired'
  const tokenClass = isSampleMode || auth?.authenticated ? 'ok' : 'warn'

  return (
    <aside className="status-card">
      <h3>Runtime status</h3>
      {auth ? (
        <dl>
          <div>
            <dt>OAuth token</dt>
            <dd className={tokenClass}>{tokenLabel}</dd>
          </div>
          <div>
            <dt>Explanation</dt>
            <dd className="muted">{auth.message}</dd>
          </div>
        </dl>
      ) : (
        <p className="muted">Loading auth status...</p>
      )}

      {sync && 'titles_imported' in sync ? (
        <div className="sync-box">
          <div className="row">
            <span className="label">Last ingestion</span>
            <strong>{sync.mode}</strong>
          </div>
          <div className="row muted">
            {sync.files_processed?.length ?? 0} artifacts · {sync.titles_imported} titles normalized
          </div>
          {sync.warnings?.length ? (
            <ul className="warning-list">
              {sync.warnings.map((warning, idx) => (
                <li key={idx}>{warning}</li>
              ))}
            </ul>
          ) : null}
        </div>
      ) : (
        <div className="muted micro">Awaiting ingestion metadata.</div>
      )}
    </aside>
  )
}

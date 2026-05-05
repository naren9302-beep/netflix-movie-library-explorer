import { backendOrigin } from '../api'
import type { AuthStatus, SyncResult } from '../api'
import type { BannerKind } from '../utils/oauth'
import { Banner } from './Banner'
import { RuntimeStatus } from './RuntimeStatus'

interface HeroProps {
  auth: AuthStatus | null
  sync: SyncResult | { detail?: string } | null
  busy: boolean
  banner: string | null
  bannerKind: BannerKind
  onRefresh: () => void
  onResyncDrive: () => void
  onReloadSamples: () => void
}

export function Hero({
  auth,
  sync,
  busy,
  banner,
  bannerKind,
  onRefresh,
  onResyncDrive,
  onReloadSamples,
}: HeroProps) {
  const connectGoogle = () => {
    const origin = backendOrigin().replace(/\/$/, '')
    window.location.href = `${origin}/api/auth/start`
  }

  return (
    <header className="hero">
      <div>
        <p className="eyebrow">Internal Tools prototype</p>
        <h1>Movie Library Explorer</h1>
        <p className="lede">
          Drive stays the ingestion source - everything queried here lives strictly in-memory for fast,
          exploratory insights.
        </p>
        <div className="cta-row">
          <button type="button" className="primary" onClick={connectGoogle}>
            Authenticate Drive (OAuth)
          </button>
          <button type="button" disabled={busy} onClick={onRefresh} className="ghost">
            Refresh metrics
          </button>
          <button type="button" disabled={busy} onClick={onResyncDrive} className="ghost">
            Reload from Drive API
          </button>
          <button type="button" disabled={busy} onClick={onReloadSamples} className="ghost">
            Reload bundled samples
          </button>
        </div>
        <div className="muted micro">
          Swagger docs are proxied at{' '}
          <a className="link" href="/docs" target="_blank" rel="noreferrer">
            /docs
          </a>{' '}
          when both servers run locally.
        </div>
        <Banner kind={bannerKind} message={banner} />
      </div>

      <RuntimeStatus auth={auth} sync={sync} />
    </header>
  )
}

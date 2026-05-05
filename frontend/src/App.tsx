import { useCallback, useEffect, useState } from 'react'
import './App.css'
import { api, type AuthStatus, type DashboardStats, type MovieDTO, type PaginatedMovies, type SyncResult } from './api'
import { AddMovieForm, type CreateMovieValues } from './components/AddMovieForm'
import { Banner } from './components/Banner'
import { DashboardCards } from './components/DashboardCards'
import { FilterPanel, type MovieFilterValues } from './components/FilterPanel'
import { Hero } from './components/Hero'
import { MovieDetailModal } from './components/MovieDetailModal'
import { SearchPanel } from './components/SearchPanel'
import { TopRatedPanel } from './components/TopRatedPanel'
import { YearAccordion } from './components/YearAccordion'
import { parseOAuthHashOnce, type BannerKind } from './utils/oauth'

export default function App() {
  const [oauthFlash] = useState(() => parseOAuthHashOnce())
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [auth, setAuth] = useState<AuthStatus | null>(null)
  const [sync, setSync] = useState<SyncResult | { detail?: string } | null>(null)

  const [searchResults, setSearchResults] = useState<MovieDTO[]>([])
  const [filterResults, setFilterResults] = useState<MovieDTO[]>([])
  const [focusMovie, setFocusMovie] = useState<MovieDTO | null>(null)

  const [topRatedAccum, setTopRatedAccum] = useState<MovieDTO[]>([])
  const [topRatedOffset, setTopRatedOffset] = useState(0)
  const [topRatedTotal, setTopRatedTotal] = useState<number | null>(null)

  const [yearCache, setYearCache] = useState<Record<string, MovieDTO[]>>({})
  const [yearLoading, setYearLoading] = useState<string | null>(null)

  const [busy, setBusy] = useState(false)
  const [searchBusy, setSearchBusy] = useState(false)
  const [topBusy, setTopBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [localBanner, setLocalBanner] = useState<string | null>(null)
  const [localBannerKind, setLocalBannerKind] = useState<BannerKind>(null)

  const showBanner = useCallback((message: string, kind: Exclude<BannerKind, null>) => {
    setLocalBanner(message)
    setLocalBannerKind(kind)
    window.setTimeout(() => setLocalBanner(null), 6000)
  }, [])

  /**
   * Pulls the small pieces of metadata that drive the dashboard header.
   * This is reused after mutations because the backend keeps everything in memory.
   */
  const refreshMeta = useCallback(async () => {
    setError(null)
    const dash = await api.dashboardStats()
    setStats(dash)
    setAuth(await api.authStatus())
    setSync(await api.lastSync())
  }, [])

  const loadTopRatedPage = useCallback(
    async (reset: boolean) => {
      setTopBusy(true)
      setError(null)
      try {
        const batchSize = 5
        const nextOffset = reset ? 0 : topRatedOffset
        const resp: PaginatedMovies = await api.topRated(batchSize, nextOffset)
        setTopRatedTotal(resp.total)
        setTopRatedOffset(nextOffset + resp.items.length)
        setTopRatedAccum((prev) =>
          reset ? resp.items : [...prev, ...resp.items.filter((movie) => !prev.some((existing) => existing.id === movie.id))],
        )
      } catch (e: unknown) {
        setError(String(e))
      } finally {
        setTopBusy(false)
      }
    },
    [topRatedOffset],
  )

  useEffect(() => {
    void refreshMeta().catch((e: unknown) => setError(String(e)))
  }, [refreshMeta])

  useEffect(() => {
    void loadTopRatedPage(true).catch(() => undefined)
    // The initial leaderboard load should run only once on mount.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    if (oauthFlash) {
      showBanner(oauthFlash.message, oauthFlash.kind)
    }
  }, [oauthFlash, showBanner])

  const showMovie = async (id: string) => {
    setError(null)
    try {
      setFocusMovie(await api.movieDetail(id))
    } catch (e: unknown) {
      setError(String(e))
    }
  }

  const searchMovies = async (title: string) => {
    setSearchBusy(true)
    setError(null)
    try {
      setSearchResults(await api.searchMovies(title))
    } catch (e: unknown) {
      setError(String(e))
      setSearchResults([])
    } finally {
      setSearchBusy(false)
    }
  }

  const filterMovies = async (values: MovieFilterValues) => {
    setBusy(true)
    setError(null)
    try {
      setFilterResults(await api.filterMovies(values))
    } catch (e: unknown) {
      setError(String(e))
      setFilterResults([])
    } finally {
      setBusy(false)
    }
  }

  const createMovie = async (values: CreateMovieValues) => {
    setBusy(true)
    setError(null)
    try {
      await api.createMovie(values)
      await refreshMeta()
      await loadTopRatedPage(true).catch(() => undefined)
      showBanner('Added movie to in-memory catalogue.', 'success')
    } catch (e: unknown) {
      setError(String(e))
      throw e
    } finally {
      setBusy(false)
    }
  }

  const toggleYear = async (year: number, ids: string[]) => {
    const key = `${year}`
    if (yearCache[key]) {
      setYearCache((prev) => {
        const next = { ...prev }
        delete next[key]
        return next
      })
      return
    }

    setYearLoading(key)
    setError(null)
    try {
      const details = ids.length ? await api.moviesByIds(ids) : { items: [] as MovieDTO[], total: 0 }
      setYearCache((prev) => ({ ...prev, [key]: details.items }))
    } catch (e: unknown) {
      setError(String(e))
    } finally {
      setYearLoading(null)
    }
  }

  const resyncDrive = async () => {
    setBusy(true)
    setError(null)
    try {
      await api.syncDrive()
      await refreshMeta()
      setSync(await api.lastSync())
      await loadTopRatedPage(true).catch(() => undefined)
      showBanner('Drive data reloaded.', 'success')
    } catch (e: unknown) {
      setError(String(e))
    } finally {
      setBusy(false)
    }
  }

  const reloadSamples = async () => {
    setBusy(true)
    setError(null)
    try {
      await api.bootstrapSamples(true)
      await refreshMeta()
      setSync(await api.lastSync())
      await loadTopRatedPage(true).catch(() => undefined)
      showBanner('Bundled Drive mirror reapplied.', 'info')
    } catch (e: unknown) {
      setError(String(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="app-shell">
      <Hero
        auth={auth}
        sync={sync}
        busy={busy}
        banner={localBanner}
        bannerKind={localBannerKind}
        onRefresh={() => void refreshMeta()}
        onResyncDrive={() => void resyncDrive()}
        onReloadSamples={() => void reloadSamples()}
      />

      <Banner kind="error" message={error} />
      <DashboardCards stats={stats} />

      <main className="panel-grid">
        <SearchPanel results={searchResults} busy={searchBusy} onSearch={searchMovies} onOpenMovie={(id) => void showMovie(id)} />
        <FilterPanel results={filterResults} busy={busy} onFilter={filterMovies} onOpenMovie={(id) => void showMovie(id)} />
        <TopRatedPanel
          movies={topRatedAccum}
          total={topRatedTotal}
          busy={topBusy}
          onLoadMore={() => void loadTopRatedPage(false)}
          onOpenMovie={(id) => void showMovie(id)}
        />
        <YearAccordion
          years={stats?.movies_by_year ?? []}
          cache={yearCache}
          loadingYear={yearLoading}
          onToggleYear={(year, ids) => void toggleYear(year, ids)}
          onOpenMovie={(id) => void showMovie(id)}
        />
        <AddMovieForm busy={busy} onCreate={createMovie} />
      </main>

      <MovieDetailModal movie={focusMovie} onClose={() => setFocusMovie(null)} />
    </div>
  )
}

export type BannerKind = 'success' | 'error' | 'info' | null

export interface BannerMessage {
  kind: Exclude<BannerKind, null>
  message: string
}

/**
 * Reads the OAuth redirect hash once after Google sends the browser back.
 * The backend redirects to hash routes so the Vite dev server does not need
 * real frontend routing for success/error pages.
 */
export function parseOAuthHashOnce(): BannerMessage | null {
  const raw = window.location.hash.replace(/^#\/?/, '')
  if (!raw) return null

  const [route, qs] = raw.split('?')
  const params = new URLSearchParams(qs ?? '')

  if (route.startsWith('auth/success')) {
    window.history.replaceState(null, '', '#/')
    return { kind: 'success', message: 'Google authorization completed.' }
  }

  if (route.startsWith('auth/error')) {
    window.history.replaceState(null, '', '#/')
    return { kind: 'error', message: params.get('reason') ?? 'Authorization failed.' }
  }

  return null
}

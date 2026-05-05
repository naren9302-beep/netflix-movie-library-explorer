import type { BannerKind } from '../utils/oauth'

interface BannerProps {
  kind: BannerKind
  message: string | null
}

export function Banner({ kind, message }: BannerProps) {
  if (!message) return null
  return <div className={`banner ${kind ?? ''}`}>{message}</div>
}

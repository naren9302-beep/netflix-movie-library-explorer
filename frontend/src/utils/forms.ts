/**
 * Converts an optional number input string into a number the API can accept.
 * Empty fields become undefined/null at the call site; invalid text is ignored.
 */
export function optionalNumber(value: string): number | undefined {
  if (value.trim() === '') return undefined
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : undefined
}

export function optionalNumberOrNull(value: string): number | null {
  return optionalNumber(value) ?? null
}

export function clampRating(value: number | null): number | null {
  if (value === null) return null
  return Math.min(10, Math.max(0, value))
}

export function parseCommaList(value: string): string[] {
  return value
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
}

export function formatGenres(genres: string[]): string {
  return genres.length ? genres.join(' · ') : 'Uncategorized'
}

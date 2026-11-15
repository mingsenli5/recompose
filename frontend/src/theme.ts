// Light or dark: the device's own setting until the switch at the top is used; then the choice is saved in
// this browser only. Storage can be blocked (e.g. private browsing), so failures are ignored.
export type Theme = 'light' | 'dark'

const STORAGE_KEY = 'recompose.theme'

export function currentTheme(): Theme {
  const set = document.documentElement.dataset.theme
  if (set === 'light' || set === 'dark') return set
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

export function setTheme(theme: Theme): void {
  document.documentElement.dataset.theme = theme
  try {
    localStorage.setItem(STORAGE_KEY, theme)
  } catch {
    // Not saved; the choice still works until the page is closed.
  }
}

// Called once before the page is drawn, so a saved choice shows straight away.
export function loadTheme(): void {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    if (saved === 'light' || saved === 'dark') document.documentElement.dataset.theme = saved
  } catch {
    // The device's own setting is used.
  }
}

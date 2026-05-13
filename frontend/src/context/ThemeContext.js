import { createContext, useContext } from 'react'

export const ThemeContext = createContext({ isDark: false })

export function useTheme() {
  return useContext(ThemeContext)
}

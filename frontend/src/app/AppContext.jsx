import { createContext, useContext } from 'react'

export const AppContext = createContext(null)

export function useAppContext() {
  const context = useContext(AppContext)
  if (!context) throw new Error('App routes must be rendered inside AppLayout')
  return context
}

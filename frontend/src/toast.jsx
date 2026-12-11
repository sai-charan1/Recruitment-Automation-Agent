import { createContext, useCallback, useContext, useState } from 'react'
import { Toasts } from './ui'

const Ctx = createContext(() => {})
export const useToast = () => useContext(Ctx)

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])
  const dismiss = useCallback((id) => setToasts((t) => t.filter((x) => x.id !== id)), [])
  const push = useCallback((text, kind = 'ok') => setToasts((t) => [...t, { id: Math.random().toString(36).slice(2), text, kind }]), [])
  return <Ctx.Provider value={push}>{children}<Toasts toasts={toasts} dismiss={dismiss} /></Ctx.Provider>
}

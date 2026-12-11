import { useEffect } from 'react'
import { AlertTriangle, CheckCircle2, X } from 'lucide-react'

export function Toasts({ toasts, dismiss }) {
  return (
    <div className="pointer-events-none fixed bottom-4 right-4 z-50 flex w-[22rem] max-w-[calc(100vw-2rem)] flex-col gap-2" role="status" aria-live="polite">
      {toasts.map((t) => <Toast key={t.id} toast={t} dismiss={dismiss} />)}
    </div>
  )
}

function Toast({ toast, dismiss }) {
  useEffect(() => {
    const id = setTimeout(() => dismiss(toast.id), toast.kind === 'error' ? 7000 : 3500)
    return () => clearTimeout(id)
  }, [toast, dismiss])
  const error = toast.kind === 'error'
  return (
    <div className={`rise pointer-events-auto flex items-start gap-3 rounded-xl border px-4 py-3 text-sm shadow-card ${error ? 'border-red-200 bg-red-50 text-red-900 dark:border-red-900 dark:bg-red-950 dark:text-red-100' : 'border-emerald-200 bg-emerald-50 text-emerald-900 dark:border-emerald-900 dark:bg-emerald-950 dark:text-emerald-100'}`}>
      {error ? <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" /> : <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />}
      <p className="flex-1">{toast.text}</p>
      <button onClick={() => dismiss(toast.id)} aria-label="Dismiss" className="opacity-60 hover:opacity-100"><X className="h-4 w-4" /></button>
    </div>
  )
}

export function ScoreRing({ value, size = 72 }) {
  const r = (size - 10) / 2
  const c = 2 * Math.PI * r
  const has = value !== null && value !== undefined
  const tone = !has ? 'text-slate-300 dark:text-slate-600' : value >= 70 ? 'text-emerald-500' : value >= 40 ? 'text-amber-500' : 'text-rose-500'
  return (
    <div className="relative shrink-0" style={{ width: size, height: size }} data-testid="score">
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" strokeWidth="6" className="stroke-slate-200 dark:stroke-slate-800" />
        {has && <circle cx={size / 2} cy={size / 2} r={r} fill="none" strokeWidth="6" strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c * (1 - value / 100)} className={`stroke-current transition-all duration-700 ${tone}`} />}
      </svg>
      <div className="absolute inset-0 grid place-items-center text-lg font-bold">{has ? value : '–'}</div>
    </div>
  )
}

export function Coverage({ value }) {
  const pct = Math.round(value * 100)
  return (
    <div className="h-1.5 overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
      <div className="h-full rounded-full bg-brand-600 transition-all duration-500" style={{ width: `${Math.max(pct ? 3 : 0, pct)}%` }} />
    </div>
  )
}

export function Empty({ icon: Icon, title, children }) {
  return (
    <div className="card grid place-items-center gap-2 px-6 py-14 text-center">
      <div className="grid h-12 w-12 place-items-center rounded-2xl bg-brand-50 text-brand-600 dark:bg-slate-800"><Icon className="h-6 w-6" /></div>
      <h3 className="font-semibold">{title}</h3>
      <p className="max-w-sm text-sm text-slate-500 dark:text-slate-400">{children}</p>
    </div>
  )
}

export function Spinner({ className = '' }) {
  return <span className={`inline-block h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent ${className}`} aria-label="Loading" />
}

export const input = 'w-full rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-sm outline-none transition placeholder:text-slate-400 focus:border-brand-500 focus:ring-2 focus:ring-brand-500/20 dark:border-slate-700 dark:bg-slate-900'

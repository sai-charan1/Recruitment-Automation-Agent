import { useEffect, useState } from 'react'
import { BrowserRouter, NavLink, Navigate, Outlet, Route, Routes } from 'react-router-dom'
import { BarChart3, ListChecks, Lock, LogOut, Moon, Sun, Users, Video } from 'lucide-react'
import { api, getToken, setToken } from './api'
import { Spinner, input } from './ui'
import { ToastProvider } from './toast'
import Dashboard from './pages/Dashboard'
import Results from './pages/Results'
import Rubrics from './pages/Rubrics'
import Interview from './pages/Interview'

function useDark() {
  const [dark, setDark] = useState(() => { try { return localStorage.getItem('theme') === 'dark' } catch { return false } })
  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark)
    try { localStorage.setItem('theme', dark ? 'dark' : 'light') } catch { /* ignore */ }
  }, [dark])
  return [dark, setDark]
}

function Login({ onDone }) {
  const [value, setValue] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const submit = async (e) => {
    e.preventDefault()
    setBusy(true); setError('')
    setToken(value.trim())
    try { await api('/api/me'); onDone() } catch { setToken(''); setError('That token was not accepted.') } finally { setBusy(false) }
  }
  return (
    <form onSubmit={submit} className="card rise mx-auto mt-24 w-full max-w-sm space-y-4 p-6">
      <div className="grid h-11 w-11 place-items-center rounded-xl bg-brand-600 text-white"><Lock className="h-5 w-5" /></div>
      <div>
        <h1 className="text-lg font-semibold">Recruiter sign in</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">Enter the recruiter access token set on the server.</p>
      </div>
      <input type="password" autoFocus value={value} onChange={(e) => setValue(e.target.value)} placeholder="Access token" aria-label="Access token" className={input} />
      {error && <p role="alert" className="text-sm text-red-600">{error}</p>}
      <button className="btn-primary w-full" disabled={!value.trim() || busy}>{busy ? <Spinner /> : 'Continue'}</button>
    </form>
  )
}

function RecruiterShell() {
  const [state, setState] = useState('checking') // checking | login | ready
  const [dark, setDark] = useDark()

  const check = async () => {
    try {
      const { required } = await api('/api/auth', { auth: false })
      if (!required) return setState('ready')
      if (!getToken()) return setState('login')
      await api('/api/me'); setState('ready')
    } catch { setToken(''); setState('login') }
  }
  useEffect(() => { check() }, [])

  if (state === 'checking') return <div className="grid min-h-screen place-items-center"><Spinner className="h-6 w-6 text-brand-600" /></div>
  if (state === 'login') return <div className="min-h-screen px-4"><Login onDone={() => setState('ready')} /></div>

  const link = ({ isActive }) => `inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium transition ${isActive ? 'bg-brand-50 text-brand-700 dark:bg-slate-800 dark:text-brand-100' : 'text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800'}`
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/80 backdrop-blur dark:border-slate-800 dark:bg-slate-950/80">
        <div className="mx-auto flex max-w-6xl items-center gap-4 px-4 py-3">
          <div className="flex items-center gap-2.5">
            <div className="grid h-9 w-9 place-items-center rounded-xl bg-brand-600 text-white"><Video className="h-5 w-5" /></div>
            <div className="hidden leading-tight sm:block"><div className="text-sm font-semibold">Async Interviews</div><div className="text-xs text-slate-500">Record, transcribe, score</div></div>
          </div>
          <nav className="ml-2 flex flex-1 gap-1">
            <NavLink to="/" end className={link}><Users className="h-4 w-4" />Candidates</NavLink>
            <NavLink to="/results" className={link}><BarChart3 className="h-4 w-4" />Results</NavLink>
            <NavLink to="/rubrics" className={link}><ListChecks className="h-4 w-4" />Rubrics</NavLink>
          </nav>
          <button className="btn-ghost !px-2.5" onClick={() => setDark(!dark)} aria-label="Toggle dark mode">{dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}</button>
          {getToken() && <button className="btn-ghost !px-2.5" aria-label="Sign out" onClick={() => { setToken(''); setState('login') }}><LogOut className="h-4 w-4" /></button>}
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-8"><Outlet /></main>
    </div>
  )
}

export default function App() {
  return (
    <ToastProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/candidate/:token" element={<Interview />} />
          <Route element={<RecruiterShell />}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/results" element={<Results />} />
            <Route path="/rubrics" element={<Rubrics />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </ToastProvider>
  )
}

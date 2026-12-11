import { useCallback, useEffect, useState } from 'react'
import { Check, Copy, ExternalLink, FileText, Plus, Users } from 'lucide-react'
import { api } from '../api'
import { Empty, Spinner, input } from '../ui'
import { useToast } from '../toast'

function CopyButton({ text }) {
  const [done, setDone] = useState(false)
  const toast = useToast()
  const copy = async () => {
    try { await navigator.clipboard.writeText(text); setDone(true); setTimeout(() => setDone(false), 1500) } catch { toast('Copy failed. Select the link and copy it manually.', 'error') }
  }
  return <button onClick={copy} className="btn-ghost !px-2.5 !py-1.5" aria-label="Copy interview link">{done ? <Check className="h-4 w-4 text-emerald-600" /> : <Copy className="h-4 w-4" />}</button>
}

export default function Dashboard() {
  const toast = useToast()
  const [rows, setRows] = useState(null)
  const [form, setForm] = useState({ name: '', role: '', limit: 3 })
  const [resume, setResume] = useState(null)
  const [created, setCreated] = useState(null)
  const [busy, setBusy] = useState(false)

  const load = useCallback(() => api('/api/candidates').then((d) => setRows(d.candidates)).catch((e) => { setRows([]); toast(e.message, 'error') }), [toast])
  useEffect(() => { load() }, [load])

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    const fd = new FormData()
    fd.append('name', form.name); fd.append('role', form.role); fd.append('limit', form.limit)
    if (resume) fd.append('resume', resume)
    try {
      const c = await api('/api/candidates', { method: 'POST', form: fd })
      setCreated(c); setForm({ ...form, name: '', role: '' }); setResume(null); e.target.reset(); load()
    } catch (err) { toast(err.message, 'error') } finally { setBusy(false) }
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Candidates</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">Create an interview link, send it, and review answers under Results.</p>
      </div>

      <form onSubmit={submit} className="card space-y-4 p-5">
        <h2 className="font-semibold">New interview</h2>
        <div className="grid gap-3 md:grid-cols-[1fr_1fr_9rem]">
          <input required className={input} placeholder="Candidate Name" aria-label="Candidate name" maxLength={120} value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <input required className={input} placeholder="Role" aria-label="Role" maxLength={120} value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })} />
          <select className={input} aria-label="Number of questions" value={form.limit} onChange={(e) => setForm({ ...form, limit: Number(e.target.value) })}>
            {[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n} question{n > 1 ? 's' : ''}</option>)}
          </select>
        </div>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <label className="text-sm text-slate-500 dark:text-slate-400">Resume (optional, up to 5 MB) <input type="file" className="ml-2 text-sm" onChange={(e) => setResume(e.target.files[0] || null)} /></label>
          <button className="btn-primary" disabled={busy || !form.name.trim() || !form.role.trim()}>{busy ? <Spinner /> : <Plus className="h-4 w-4" />}Create interview</button>
        </div>
        {created && (
          <div data-testid="created-link" className="rise flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-900 dark:border-emerald-900 dark:bg-emerald-950 dark:text-emerald-100">
            <span className="shrink-0 font-medium">Link for {created.name}:</span>
            <a className="truncate underline" href={created.interview_link}>{created.interview_link}</a>
            <CopyButton text={created.interview_link} />
          </div>
        )}
      </form>

      {rows === null ? (
        <div className="grid place-items-center py-16"><Spinner className="h-6 w-6 text-brand-600" /></div>
      ) : rows.length === 0 ? (
        <Empty icon={Users} title="No candidates yet">Create your first interview above. Each candidate gets a private link that shows only their own questions.</Empty>
      ) : (
        <div className="card overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500 dark:bg-slate-800/60">
              <tr><th className="px-4 py-3">Candidate</th><th className="px-4 py-3">Role</th><th className="hidden px-4 py-3 sm:table-cell">Answers</th><th className="hidden px-4 py-3 md:table-cell">Resume</th><th className="px-4 py-3 text-right">Link</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {rows.map((c) => (
                <tr key={c.token}>
                  <td className="px-4 py-3 font-medium">{c.name}</td>
                  <td className="px-4 py-3 text-slate-600 dark:text-slate-300">{c.role}</td>
                  <td className="hidden px-4 py-3 sm:table-cell">{c.answer_count} / {c.q_limit}</td>
                  <td className="hidden px-4 py-3 md:table-cell">{c.resume_filename ? <span className="chip"><FileText className="h-3 w-3" />on file</span> : <span className="text-slate-400">none</span>}</td>
                  <td className="px-4 py-3"><div className="flex justify-end gap-1"><CopyButton text={c.interview_link} /><a className="btn-ghost !px-2.5 !py-1.5" href={c.interview_link} target="_blank" rel="noreferrer" aria-label="Open interview"><ExternalLink className="h-4 w-4" /></a></div></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

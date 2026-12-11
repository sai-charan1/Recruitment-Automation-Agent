import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { ListChecks, Plus, Trash2 } from 'lucide-react'
import { api } from '../api'
import { Empty, Spinner, input } from '../ui'
import { useToast } from '../toast'

export default function Rubrics() {
  const toast = useToast()
  const [params, setParams] = useSearchParams()
  const token = params.get('token') || ''
  const [cands, setCands] = useState(null)
  const [criteria, setCriteria] = useState([])
  const [saving, setSaving] = useState(false)

  useEffect(() => { api('/api/candidates').then((d) => setCands(d.candidates)).catch((e) => { setCands([]); toast(e.message, 'error') }) }, [toast])
  useEffect(() => {
    if (!token) return setCriteria([])
    api(`/api/rubric/${token}`).then((d) => setCriteria(d.criteria.map((c) => ({ ...c, keywords: (c.keywords || []).join(', ') })))).catch((e) => toast(e.message, 'error'))
  }, [token, toast])

  const update = (i, patch) => setCriteria((cs) => cs.map((c, j) => (j === i ? { ...c, ...patch } : c)))
  const save = async () => {
    const body = criteria.filter((c) => c.text.trim()).map((c) => ({
      text: c.text.trim(),
      weight: Number(c.weight) || 1,
      keywords: String(c.keywords || '').split(',').map((k) => k.trim()).filter(Boolean),
    }))
    setSaving(true)
    try { await api('/api/rubric', { method: 'POST', json: { token, criteria: body } }); toast('Rubric saved. Results now use it.') } catch (e) { toast(e.message, 'error') } finally { setSaving(false) }
  }

  if (cands === null) return <div className="grid place-items-center py-24"><Spinner className="h-6 w-6 text-brand-600" /></div>
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Rubrics</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">Each criterion is scored by the share of its keywords the candidate mentions.</p>
      </div>
      <select className={`${input} max-w-sm`} aria-label="Candidate" value={token} onChange={(e) => setParams(e.target.value ? { token: e.target.value } : {})}>
        <option value="">Select a candidate</option>
        {cands.map((c) => <option key={c.token} value={c.token}>{c.name} ({c.role})</option>)}
      </select>
      {!token ? <Empty icon={ListChecks} title="Pick a candidate">Choose someone above to view or change the criteria they are scored against.</Empty> : (
        <div className="card space-y-3 p-5">
          <div className="hidden grid-cols-12 gap-2 text-xs font-medium uppercase tracking-wide text-slate-400 md:grid"><div className="col-span-4">Criterion</div><div className="col-span-6">Keywords, comma separated</div><div className="col-span-1">Weight</div></div>
          {criteria.map((c, i) => (
            <div key={i} className="grid gap-2 md:grid-cols-12">
              <input className={`${input} md:col-span-4`} aria-label="Criterion" value={c.text} onChange={(e) => update(i, { text: e.target.value })} placeholder="Criterion" />
              <input className={`${input} md:col-span-6`} aria-label="Keywords" value={c.keywords} onChange={(e) => update(i, { keywords: e.target.value })} placeholder="python, fastapi" />
              <input type="number" min="1" max="10" className={`${input} md:col-span-1`} aria-label="Weight" value={c.weight} onChange={(e) => update(i, { weight: e.target.value })} />
              <button className="btn-ghost !px-2 text-red-600 md:col-span-1" aria-label="Remove criterion" onClick={() => setCriteria((cs) => cs.filter((_, j) => j !== i))}><Trash2 className="h-4 w-4" /></button>
            </div>
          ))}
          <div className="flex items-center gap-3 pt-2">
            <button className="btn-ghost border border-slate-200 dark:border-slate-700" onClick={() => setCriteria([...criteria, { text: '', weight: 1, keywords: '' }])}><Plus className="h-4 w-4" />Add criterion</button>
            <button className="btn-primary" onClick={save} disabled={saving}>{saving ? <Spinner /> : 'Save rubric'}</button>
          </div>
        </div>
      )}
    </div>
  )
}

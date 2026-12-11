import { useEffect, useState } from 'react'
import { BarChart3, ListChecks, PlayCircle } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api, mediaUrl } from '../api'
import { Coverage, Empty, ScoreRing, Spinner } from '../ui'
import { useToast } from '../toast'

export default function Results() {
  const toast = useToast()
  const [rows, setRows] = useState(null)
  useEffect(() => { api('/api/results').then((d) => setRows(d.candidates)).catch((e) => { setRows([]); toast(e.message, 'error') }) }, [toast])

  if (rows === null) return <div className="grid place-items-center py-24"><Spinner className="h-6 w-6 text-brand-600" /></div>
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Results</h1>
        <p className="max-w-2xl text-sm text-slate-500 dark:text-slate-400">Scores show how much of each rubric's keyword list a candidate mentioned. They flag what was covered, not how good the answers are, so read the transcripts before deciding.</p>
      </div>
      {rows.length === 0 && <Empty icon={BarChart3} title="No results yet">Results appear here once a candidate answers a question.</Empty>}
      {rows.map((r) => (
        <section key={r.token} className="card rise p-5" aria-label={r.name}>
          <div className="flex items-start justify-between gap-4">
            <div>
              <h2 className="text-lg font-semibold">{r.name}</h2>
              <p className="text-sm text-slate-500">{r.role} · {r.answers.length} of {r.expected_answers} answered</p>
            </div>
            <ScoreRing value={r.total_score} />
          </div>
          <div className="mt-5 grid gap-8 md:grid-cols-2">
            <div>
              <h3 className="mb-3 text-sm font-semibold">Rubric coverage</h3>
              <div className="space-y-3">
                {r.criteria.map((c) => (
                  <div key={c.criterion}>
                    <div className="mb-1 flex justify-between text-sm"><span>{c.criterion} <span className="text-slate-400">· weight {c.weight}</span></span><span className="font-medium">{Math.round(c.coverage * 100)}%</span></div>
                    <Coverage value={c.coverage} />
                    {c.missing.length > 0 && <p className="mt-1 text-xs text-slate-500">Not mentioned: {c.missing.join(', ')}</p>}
                  </div>
                ))}
              </div>
            </div>
            <div>
              <h3 className="mb-3 text-sm font-semibold">Answers</h3>
              {r.answers.length === 0 && <p className="text-sm text-slate-500">Interview not started.</p>}
              <ol className="space-y-4">
                {r.answers.map((a, i) => (
                  <li key={i} className="text-sm">
                    <div className="text-xs font-medium uppercase tracking-wide text-slate-400">{a.source === 'typed' ? 'Typed' : 'Video'} · {a.q_text}</div>
                    <p className="mt-1 whitespace-pre-wrap">{a.transcript || (a.transcription_error ? '(no transcript, see server log)' : '(no transcript)')}</p>
                    <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                      {a.matched.map((m) => <span key={m} className="chip !border-brand-100 !bg-brand-50 !text-brand-700 dark:!bg-slate-800 dark:!text-brand-100">{m}</span>)}
                      {a.media_url && <a className="inline-flex items-center gap-1 text-xs font-medium text-brand-600 hover:underline" href={mediaUrl(a.media_url)} target="_blank" rel="noreferrer"><PlayCircle className="h-3.5 w-3.5" />Watch</a>}
                    </div>
                  </li>
                ))}
              </ol>
            </div>
          </div>
          <div className="mt-5 flex gap-2 border-t border-slate-100 pt-4 dark:border-slate-800">
            <Link className="btn-ghost !py-1.5" to={`/rubrics?token=${r.token}`}><ListChecks className="h-4 w-4" />Edit rubric</Link>
          </div>
        </section>
      ))}
    </div>
  )
}

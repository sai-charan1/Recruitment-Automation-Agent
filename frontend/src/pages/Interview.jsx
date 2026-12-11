import { useEffect, useRef, useState } from 'react'
import { useParams } from 'react-router-dom'
import { CheckCircle2, Circle, Keyboard, Mic, Square, Video, VideoOff } from 'lucide-react'
import { api } from '../api'
import { Spinner, input } from '../ui'

export default function Interview() {
  const { token } = useParams()
  const [info, setInfo] = useState(null) // {name, role, questions, answered}
  const [loadError, setLoadError] = useState('')
  const [index, setIndex] = useState(0)
  const [saved, setSaved] = useState({}) // question -> text
  const [recording, setRecording] = useState(false)
  const [busy, setBusy] = useState(false)
  const [typed, setTyped] = useState('')
  const [camError, setCamError] = useState('')
  const [error, setError] = useState('')
  const [done, setDone] = useState(false)
  const [camReady, setCamReady] = useState(false)
  const videoRef = useRef(null)
  const recorderRef = useRef(null)
  const streamRef = useRef(null)
  const chunksRef = useRef([])

  useEffect(() => {
    api(`/api/interview/${token}`, { auth: false })
      .then((d) => setInfo(d))
      .catch((e) => setLoadError(e.status === 404 ? 'This interview link is not valid. Ask the recruiter for a new one.' : e.message))
  }, [token])

  useEffect(() => {
    let cancelled = false
    navigator.mediaDevices?.getUserMedia({ video: true, audio: true }).then((stream) => {
      if (cancelled) return stream.getTracks().forEach((t) => t.stop())
      streamRef.current = stream
      if (videoRef.current) videoRef.current.srcObject = stream
      const rec = new MediaRecorder(stream)
      rec.ondataavailable = (e) => e.data?.size && chunksRef.current.push(e.data)
      recorderRef.current = rec
      setCamReady(true)
    }).catch(() => !cancelled && setCamError('Camera or microphone is not available. You can type your answers instead.'))
    if (!navigator.mediaDevices) setCamError('Camera or microphone is not available. You can type your answers instead.')
    return () => { cancelled = true; streamRef.current?.getTracks().forEach((t) => t.stop()) }
  }, [])

  // The question card is re-created for every question, so re-attach the live camera stream to the new <video>.
  useEffect(() => {
    if (videoRef.current && streamRef.current) videoRef.current.srcObject = streamRef.current
  }, [index, camReady, info])

  if (loadError) return <Shell><div className="card p-8 text-center"><VideoOff className="mx-auto mb-3 h-8 w-8 text-slate-400" /><p>{loadError}</p></div></Shell>
  if (!info) return <Shell><div className="grid place-items-center py-24"><Spinner className="h-6 w-6 text-brand-600" /></div></Shell>
  if (done) {
    return (
      <Shell>
        <div className="card rise p-10 text-center">
          <CheckCircle2 className="mx-auto mb-3 h-12 w-12 text-emerald-500" />
          <h1 className="text-2xl font-bold">Thank you!</h1>
          <p className="mt-2 text-slate-500 dark:text-slate-400">Your interview is complete, {info.name.split(' ')[0]}. The recruiter will be in touch.</p>
        </div>
      </Shell>
    )
  }

  const q = info.questions[index]
  const answer = saved[q]
  const last = index + 1 === info.questions.length

  const startRecording = () => {
    chunksRef.current = []; setError('')
    recorderRef.current?.start(); setRecording(true)
  }
  const stopRecording = async () => {
    const rec = recorderRef.current
    setRecording(false); setBusy(true)
    await new Promise((resolve) => { rec.addEventListener('stop', resolve, { once: true }); rec.stop() })
    const fd = new FormData()
    fd.append('file', new Blob(chunksRef.current, { type: 'video/webm' }), 'answer.webm')
    fd.append('token', token); fd.append('question', q)
    try {
      const d = await api('/api/answer', { method: 'POST', form: fd, auth: false })
      setSaved((s) => ({ ...s, [q]: d.transcript || '(recording saved, no transcript available)' }))
    } catch (e) { setError(e.message) } finally { setBusy(false) }
  }
  const submitTyped = async () => {
    setBusy(true); setError('')
    try {
      const d = await api('/api/answer-text', { method: 'POST', json: { token, question: q, text: typed }, auth: false })
      setSaved((s) => ({ ...s, [q]: d.transcript })); setTyped('')
    } catch (e) { setError(e.message) } finally { setBusy(false) }
  }
  const next = () => (last ? setDone(true) : setIndex(index + 1))

  return (
    <Shell>
      <div className="mb-6">
        <p className="text-sm text-slate-500 dark:text-slate-400">Interview for {info.role}</p>
        <h1 className="text-2xl font-bold tracking-tight">Hi {info.name.split(' ')[0]}, let's begin</h1>
      </div>
      <ol className="mb-6 flex items-center gap-2" aria-label="Progress">
        {info.questions.map((qq, i) => (
          <li key={qq} className={`h-1.5 flex-1 rounded-full transition-colors ${saved[qq] ? 'bg-emerald-500' : i === index ? 'bg-brand-600' : 'bg-slate-200 dark:bg-slate-800'}`} />
        ))}
      </ol>

      <div className="card rise space-y-5 p-5 sm:p-6" key={index}>
        <div>
          <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-brand-600">Question {index + 1} of {info.questions.length}</div>
          <p className="text-lg font-medium leading-snug">{q}</p>
        </div>

        <div className="relative overflow-hidden rounded-xl bg-slate-900">
          <video ref={videoRef} autoPlay playsInline muted className="aspect-video w-full object-cover" />
          {!camReady && <div className="absolute inset-0 grid place-items-center text-slate-400"><VideoOff className="h-8 w-8" /></div>}
          {recording && <span className="absolute left-3 top-3 inline-flex items-center gap-1.5 rounded-full bg-red-600 px-2.5 py-1 text-xs font-semibold text-white"><span className="h-2 w-2 animate-pulse rounded-full bg-white" />REC</span>}
        </div>

        {camError ? <p className="flex items-center gap-2 text-sm text-amber-700 dark:text-amber-400"><Mic className="h-4 w-4" />{camError}</p> : (
          <div className="flex gap-3">
            {!recording
              ? <button className="btn-primary" onClick={startRecording} disabled={busy || !camReady}><Video className="h-4 w-4" />{answer ? 'Record again' : 'Start Recording'}</button>
              : <button className="btn bg-red-600 text-white hover:bg-red-700" onClick={stopRecording}><Square className="h-4 w-4" />Stop Recording</button>}
          </div>
        )}

        <div>
          <label className="mb-1.5 flex items-center gap-1.5 text-sm font-medium text-slate-600 dark:text-slate-300"><Keyboard className="h-4 w-4" />{camError ? 'Type your answer' : 'Or type your answer'}</label>
          <textarea value={typed} onChange={(e) => setTyped(e.target.value)} maxLength={5000} rows={4} className={input} placeholder="Type your answer here" aria-label="Typed answer" />
          <button className="btn mt-2 bg-slate-900 text-white hover:bg-slate-700 dark:bg-slate-100 dark:text-slate-900" onClick={submitTyped} disabled={busy || !typed.trim()}>{busy ? <Spinner /> : null}Submit typed answer</button>
        </div>

        {error && <p role="alert" className="text-sm text-red-600">{error}</p>}
        <div className={`rounded-xl p-3 text-sm ${answer ? 'bg-emerald-50 text-emerald-900 dark:bg-emerald-950 dark:text-emerald-100' : 'bg-slate-100 text-slate-500 dark:bg-slate-800'}`}>
          {answer ? <><span className="font-semibold">Saved answer:</span> {answer}</> : <span className="inline-flex items-center gap-1.5"><Circle className="h-3.5 w-3.5" />No answer yet. You can move on without answering, but a saved answer helps the recruiter.</span>}
        </div>

        <div className="flex justify-end">
          <button className="btn-primary" onClick={next} disabled={recording || busy}>{last ? 'End Interview' : 'Next Question'}</button>
        </div>
      </div>
    </Shell>
  )
}

function Shell({ children }) {
  return <div className="min-h-screen px-4 py-8"><div className="mx-auto max-w-2xl">{children}</div></div>
}

import React, { useEffect, useState } from "react";
import { API_BASE } from "../api";

function Bar({ value }) {
  return (
    <div className="h-2 bg-gray-200 rounded">
      <div className="h-2 rounded bg-indigo-600" style={{ width: `${Math.round(value * 100)}%` }} />
    </div>
  );
}

export default function ResultsPage() {
  const [rows, setRows] = useState(null);

  useEffect(() => {
    fetch(`${API_BASE}/results`)
      .then((r) => r.json())
      .then((j) => setRows(j.candidates || []))
      .catch(() => setRows([]));
  }, []);

  if (rows === null) return <p className="text-gray-500">Loading...</p>;

  return (
    <div>
      <h2 className="text-2xl font-bold mb-1">Results</h2>
      <p className="text-sm text-gray-500 mb-4">
        Scores are keyword coverage against each candidate's rubric. They show which terms were mentioned, not how good the answers are.
      </p>
      {rows.length === 0 && <div className="text-gray-500">No candidates yet.</div>}
      <div className="space-y-5">
        {rows.map((r) => (
          <div key={r.token} className="bg-white rounded-xl shadow p-5">
            <div className="flex justify-between items-start">
              <div>
                <div className="text-lg font-semibold">{r.name}</div>
                <div className="text-sm text-gray-500">{r.role}</div>
              </div>
              <div className="text-right">
                <div className="text-3xl font-bold text-indigo-700">{r.total_score ?? "-"}</div>
                <div className="text-xs text-gray-500">{r.answers.length} answer(s)</div>
              </div>
            </div>

            <div className="grid md:grid-cols-2 gap-6 mt-4">
              <div>
                <h4 className="font-semibold mb-2">Rubric coverage</h4>
                {(r.criteria || []).map((c) => (
                  <div key={c.criterion} className="mb-3">
                    <div className="flex justify-between text-sm">
                      <span>{c.criterion} <span className="text-gray-400">(weight {c.weight})</span></span>
                      <span>{Math.round(c.coverage * 100)}%</span>
                    </div>
                    <Bar value={c.coverage} />
                    {c.missing.length > 0 && <div className="text-xs text-gray-500 mt-1">Not mentioned: {c.missing.join(", ")}</div>}
                  </div>
                ))}
              </div>
              <div>
                <h4 className="font-semibold mb-2">Answers</h4>
                {r.answers.length === 0 && <div className="text-sm text-gray-500">Interview not started.</div>}
                <ol className="list-decimal pl-5 space-y-3">
                  {r.answers.map((a, i) => (
                    <li key={i} className="text-sm">
                      <div className="text-xs text-gray-500">{a.q_text}</div>
                      <div className="whitespace-pre-wrap mt-1">
                        {a.transcript || (a.transcription_error ? "(no transcript, see server log)" : "(no transcript)")}
                      </div>
                      {a.matched.length > 0 && <div className="text-xs text-indigo-700 mt-1">Matched: {a.matched.join(", ")}</div>}
                      {a.media_url && <a className="text-indigo-600 text-xs underline" href={`${API_BASE}${a.media_url}`} target="_blank" rel="noreferrer">View video</a>}
                    </li>
                  ))}
                </ol>
              </div>
            </div>
            <div className="mt-4 text-sm">
              <a className="text-indigo-600 underline mr-4" href={r.interview_link} target="_blank" rel="noreferrer">Open interview link</a>
              <a className="text-green-700 underline" href={`/rubrics?token=${r.token}`}>Edit rubric</a>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

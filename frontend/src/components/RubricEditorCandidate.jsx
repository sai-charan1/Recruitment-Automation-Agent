import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { API_BASE } from "../api";

export default function RubricEditorCandidate({ token: tokenProp }) {
  const [params] = useSearchParams();
  const token = tokenProp || params.get("token");
  const [criteria, setCriteria] = useState([]);
  const [status, setStatus] = useState("");

  useEffect(() => {
    if (!token) return;
    fetch(`${API_BASE}/rubric/${token}`)
      .then((r) => r.json())
      .then((d) => setCriteria((d.criteria || []).map((c) => ({ ...c, keywords: (c.keywords || []).join(", ") }))));
  }, [token]);

  const update = (i, patch) => setCriteria((cs) => cs.map((c, j) => (j === i ? { ...c, ...patch } : c)));

  const save = async () => {
    const body = criteria
      .filter((c) => c.text.trim())
      .map((c) => ({
        text: c.text.trim(),
        weight: Number(c.weight) || 1,
        keywords: String(c.keywords || "").split(",").map((k) => k.trim()).filter(Boolean),
      }));
    const res = await fetch(`${API_BASE}/rubric`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token, criteria: body }),
    });
    setStatus(res.ok ? "Rubric saved. Results now use it." : "Could not save the rubric.");
  };

  if (!token) return <p className="text-gray-500">Pick a candidate from Results to edit their rubric.</p>;

  return (
    <div className="bg-white rounded-xl shadow p-5">
      <h2 className="text-xl font-bold mb-1">Rubric</h2>
      <p className="text-sm text-gray-500 mb-4">Each criterion is scored by how many of its keywords the candidate mentions.</p>
      <div className="grid grid-cols-12 gap-2 text-xs text-gray-500 mb-1">
        <div className="col-span-4">Criterion</div><div className="col-span-6">Keywords (comma separated)</div><div className="col-span-1">Weight</div>
      </div>
      {criteria.map((c, i) => (
        <div key={i} className="grid grid-cols-12 gap-2 mb-2">
          <input className="border p-2 rounded col-span-4" value={c.text} onChange={(e) => update(i, { text: e.target.value })} placeholder="Criterion" />
          <input className="border p-2 rounded col-span-6" value={c.keywords} onChange={(e) => update(i, { keywords: e.target.value })} placeholder="python, fastapi" />
          <input type="number" min="1" className="border p-2 rounded col-span-1" value={c.weight} onChange={(e) => update(i, { weight: e.target.value })} />
          <button className="text-red-600 text-sm col-span-1" onClick={() => setCriteria((cs) => cs.filter((_, j) => j !== i))}>Remove</button>
        </div>
      ))}
      <div className="flex items-center gap-3 mt-3">
        <button onClick={() => setCriteria([...criteria, { text: "", weight: 1, keywords: "" }])} className="bg-gray-200 px-3 py-2 rounded">+ Add criterion</button>
        <button onClick={save} className="bg-indigo-600 text-white px-4 py-2 rounded">Save rubric</button>
        {status && <span className="text-sm text-gray-600">{status}</span>}
      </div>
    </div>
  );
}

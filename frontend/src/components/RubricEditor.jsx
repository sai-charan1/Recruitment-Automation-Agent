import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { API_BASE } from "../api";
import RubricEditorCandidate from "./RubricEditorCandidate";

export default function RubricEditor() {
  const [params, setParams] = useSearchParams();
  const [cands, setCands] = useState({});
  const token = params.get("token");

  useEffect(() => {
    fetch(`${API_BASE}/candidates`).then((r) => r.json()).then(setCands).catch(() => {});
  }, []);

  return (
    <div className="space-y-4">
      <h2 className="text-2xl font-bold">Rubrics</h2>
      <select className="border p-2 rounded bg-white" value={token || ""} onChange={(e) => setParams(e.target.value ? { token: e.target.value } : {})}>
        <option value="">Select a candidate</option>
        {Object.entries(cands).map(([t, c]) => (<option key={t} value={t}>{c.name} ({c.role})</option>))}
      </select>
      <RubricEditorCandidate key={token || "none"} />
    </div>
  );
}

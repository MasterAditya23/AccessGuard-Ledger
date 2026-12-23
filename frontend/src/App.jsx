import { useEffect, useState } from "react";
import "./index.css";
import AccessMap3D from "./components/AccessMap3D";

const API = "http://127.0.0.1:8000/api";

export default function App() {
  const [findings, setFindings] = useState([]);
  const [ledger, setLedger] = useState([]);
  const [verification, setVerification] = useState(null);
  const [connected, setConnected] = useState(true);

  async function load() {
    try {
      const scan = await fetch(`${API}/scan`).then((r) => r.json());
      const entries = await fetch(`${API}/ledger`).then((r) => r.json());
      setFindings(scan.findings);
      setLedger(entries);
      setConnected(true);
    } catch {
      setConnected(false);
    }
  }

  async function verify() {
    const result = await fetch(`${API}/ledger/verify`, { method: "POST" }).then((r) => r.json());
    setVerification(result);
  }

  useEffect(() => { load(); }, []);

  const integrityOk = verification && verification.status === "VERIFIED";

  return (
    <div className="app">
      <header className="header">
        <div className="brand">
          <div className="logo">AG</div>
          <div>
            <h1 className="title">AccessGuard Ledger</h1>
            <div className="subtitle">Hidden access detection with tamper-evident audit history</div>
          </div>
        </div>
        <button className="btn" onClick={load}>Refresh</button>
      </header>

      {connected ? (
        <div className="status-bar status-ok">Connected to backend</div>
      ) : (
        <div className="status-bar status-bad">Backend not reachable. Start it with: uvicorn app.main:app --reload</div>
      )}

      <div className="stats">
        <div className="stat"><div className="stat-label">Open findings</div><div className="stat-value bad">{findings.length}</div></div>
        <div className="stat"><div className="stat-label">Ledger entries</div><div className="stat-value">{ledger.length}</div></div>
        <div className="stat">
          <div className="stat-label">Ledger integrity</div>
          <div className={`stat-value ${integrityOk ? "ok" : ""}`}>{verification ? verification.status : "Not checked"}</div>
        </div>
      </div>

      <div className="section-title">
        <span>Access map</span>
        <span className="hint">Drag to rotate. Red lines are risky access paths.</span>
      </div>
      <AccessMap3D findings={findings} />

      <div className="section-title"><span>Findings</span></div>
      {findings.length === 0 && <div className="empty">No violations found.</div>}
      {findings.map((f, i) => (
        <div key={i} className="card">
          <span className="badge">{f.severity.toUpperCase()}</span>
          <strong>{f.explanation}</strong>
          <div className="path">{f.path.join(" -> ")}</div>
        </div>
      ))}

      <div className="section-title">
        <span>Audit ledger</span>
        <button className="btn" onClick={verify}>Verify integrity</button>
      </div>
      {ledger.map((e) => (
        <div key={e.sequence} className="ledger-row">
          <strong>#{e.sequence}  {e.action}</strong>
          <div className="hash">{e.entry_hash}</div>
        </div>
      ))}
    </div>
  );
}


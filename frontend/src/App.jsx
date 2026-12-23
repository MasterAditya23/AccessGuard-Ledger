import { useEffect, useState } from "react";
import "./index.css";
import AccessMap3D from "./components/AccessMap3D";
import { label } from "./labels";

const API = "http://127.0.0.1:8000/api";

function Glass({ className = "", children, ...rest }) {
  function track(e) {
    const r = e.currentTarget.getBoundingClientRect();
    e.currentTarget.style.setProperty("--mx", `${e.clientX - r.left}px`);
    e.currentTarget.style.setProperty("--my", `${e.clientY - r.top}px`);
  }
  return (
    <div className={`glass ${className}`} onPointerMove={track} {...rest}>
      {children}
    </div>
  );
}

export default function App() {
  const [findings, setFindings] = useState([]);
  const [ledger, setLedger] = useState([]);
  const [verification, setVerification] = useState(null);
  const [connected, setConnected] = useState(true);
  const [busy, setBusy] = useState(false);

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
    setBusy(true);
    try {
      const result = await fetch(`${API}/ledger/verify`, { method: "POST" }).then((r) => r.json());
      setVerification(result);
    } catch {
      setVerification({ status: "UNAVAILABLE", reason: "Backend not reachable" });
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    load();
    function move(e) {
      const root = document.documentElement;
      root.style.setProperty("--px", (e.clientX / window.innerWidth - 0.5).toFixed(3));
      root.style.setProperty("--py", (e.clientY / window.innerHeight - 0.5).toFixed(3));
    }
    window.addEventListener("pointermove", move);
    return () => window.removeEventListener("pointermove", move);
  }, []);

  const verified = verification?.status === "VERIFIED";
  const failed = verification && !verified;

  return (
    <>
      <div className="backdrop" aria-hidden="true">
        <span className="blob b1" />
        <span className="blob b2" />
        <span className="blob b3" />
      </div>

      <div className="app" style={{ maxWidth: 1240, margin: "0 auto", padding: "24px 28px 80px" }}>
        <Glass className="topbar rise">
          <div className="brand">
            <span className="logo">AG</span>
            AccessGuard
          </div>
          <div className="nav-links">
            <a href="#map">Access map</a>
            <a href="#findings">Findings</a>
            <a href="#ledger">Audit ledger</a>
          </div>
          <div className="right">
            <span className={`status ${connected ? "on" : "off"}`}>
              <span className="pulse" />
              {connected ? "Backend online" : "Backend offline"}
            </span>
          </div>
        </Glass>

        <section className="hero rise d1">
          <div>
            <div className="eyebrow">Access governance</div>
            <h1>See every access.<br />Trust every record.</h1>
            <p>
              Finds permissions nobody granted directly, shows the exact chain that gives them,
              and proves the audit history has not been changed.
            </p>
          </div>
          <button className="btn btn-ghost" onClick={load}>Refresh data</button>
        </section>

        {!connected && (
          <div className="notice">
            Backend not reachable. In the backend terminal run: uvicorn app.main:app --reload
          </div>
        )}

        <section className="grid rise d2">
          <Glass className="span-4">
            <div className="stat">
              <div className="stat-label">Open findings</div>
              <div className={`stat-value ${findings.length ? "risk" : ""}`}>{findings.length}</div>
              <div className="stat-note">Access that breaks policy</div>
            </div>
          </Glass>

          <Glass className="span-4">
            <div className="stat">
              <div className="stat-label">Audit entries</div>
              <div className="stat-value">{ledger.length}</div>
              <div className="stat-note">Recorded security actions</div>
            </div>
          </Glass>

          <Glass className="span-4">
            <div className="stat">
              <div className="stat-label">Ledger integrity</div>
              <div className={`stat-value text ${verified ? "ok" : failed ? "risk" : ""}`}>
                {verification ? verification.status : "Not checked"}
              </div>
              <div className="stat-note">Press Verify integrity below</div>
            </div>
          </Glass>
        </section>

        <section className="grid rise d3" style={{ marginTop: 20 }}>
          <Glass id="map" className="span-12">
            <div className="card-head">
              <div>
                <div className="card-title">Access map</div>
                <div className="card-sub">
                  {findings.length
                    ? "The risky inherited path is shown in red. Drag the map to rotate it."
                    : "No risky paths to show."}
                </div>
              </div>
            </div>
            <AccessMap3D findings={findings} />
          </Glass>

          <Glass id="findings" className="span-12">
            <div className="card-head">
              <div>
                <div className="card-title">Findings</div>
                <div className="card-sub">Each card explains who has access, how they got it, and why it is a problem.</div>
              </div>
            </div>
            <div className="card-body">
              {findings.length === 0 && <div className="empty">No violations found.</div>}
              {findings.map((f, i) => (
                <div key={i} className="finding">
                  <div className="finding-head">
                    <span className="severity">{f.severity}</span>
                    <span className="finding-title">{f.explanation}</span>
                  </div>
                  <div className="chain">
                    {f.path.map((id, j) => {
                      const isLast = j === f.path.length - 1;
                      return (
                        <span key={`${id}-${j}`} style={{ display: "flex", alignItems: "center", gap: 8 }}>
                          <span className={`chip ${isLast ? "risk" : ""}`}>{label(id)}</span>
                          {!isLast && <span className="arrow">{"\u2192"}</span>}
                        </span>
                      );
                    })}
                  </div>
                </div>
              ))}
            </div>
          </Glass>

          <Glass id="ledger" className="span-12">
            <div className="card-head">
              <div>
                <div className="card-title">Audit ledger</div>
                <div className="card-sub">Each entry is fingerprinted with SHA-256 and linked to the one before it.</div>
              </div>
              <button className="btn btn-primary" onClick={verify} disabled={busy}>
                {busy ? "Checking..." : "Verify integrity"}
              </button>
            </div>
            <div className="card-body">
              {verification && (
                <div className={`verify ${verified ? "" : "bad"}`}>
                  <strong>{verification.status}</strong>
                  <span>
                    {verified
                      ? `${verification.entries_checked} entries checked. Every fingerprint matches and the chain is unbroken.`
                      : `${verification.reason}${verification.broken_at_sequence ? ` at entry ${verification.broken_at_sequence}` : ""}.`}
                  </span>
                </div>
              )}
              {ledger.map((e) => (
                <div key={e.sequence} className="entry">
                  <span className="seq">{String(e.sequence).padStart(2, "0")}</span>
                  <div>
                    <div className="action">{e.action}</div>
                    <div className="hash">{e.entry_hash}</div>
                  </div>
                </div>
              ))}
            </div>
          </Glass>
        </section>
      </div>
    </>
  );
}

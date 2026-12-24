import { useEffect, useState } from "react";
import "./index.css";
import AccessMap3D from "./components/AccessMap3D";
import MetricsPanel from "./components/MetricsPanel";

const API = "http://127.0.0.1:8000/api";
const WS = "ws://127.0.0.1:8000/api/ws/events";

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

function failureMessage(v) {
  const reason = v.reason || "The ledger chain does not match its fingerprints";
  return v.broken_at_sequence ? `${reason} at entry ${v.broken_at_sequence}.` : `${reason}.`;
}

export default function App() {
  const [findings, setFindings] = useState([]);
  const [ledger, setLedger] = useState([]);
  const [verification, setVerification] = useState(null);
  const [connected, setConnected] = useState(true);
  const [live, setLive] = useState(false);
  const [alert, setAlert] = useState(null);
  const [busy, setBusy] = useState(false);
  const [preview, setPreview] = useState(null);
  const [applied, setApplied] = useState(null);
    const [note, setNote] = useState(null);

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

  async function simulateAttack() {
    setBusy(true);
    try {
      const result = await fetch(`${API}/demo/attack`, { method: "POST" }).then((r) => r.json());
      setVerification(result);
      await load();
    } finally {
      setBusy(false);
    }
  }

  async function simulateRewrite() {
    setBusy(true);
    try {
      await fetch(`${API}/demo/rewrite`, { method: "POST" });
      const result = await fetch(`${API}/ledger/verify`, { method: "POST" }).then((r) => r.json());
      setVerification(result);
      await load();
    } finally {
      setBusy(false);
    }
  }

  async function resetDemo() {
    setBusy(true);
    try {
      await fetch(`${API}/demo/reset`, { method: "POST" });
      setVerification(null);
      setAlert(null);
      setApplied(null);
      setPreview(null);
      await load();
    } finally {
      setBusy(false);
    }
  }

  async function simulate(finding) {
    const permId = finding.permission_id ?? 1;
    const res = await fetch(
      `${API}/fix/preview?user=${encodeURIComponent(finding.user)}&permission_id=${permId}`
    ).then((r) => r.json());
    setPreview({ finding, permId, ...res });
  }

  async function apply() {
    if (!preview) return;
    setBusy(true);
    try {
      const res = await fetch(
        `${API}/fix/apply?user=${encodeURIComponent(preview.finding.user)}&permission_id=${preview.permId}`,
        { method: "POST" }
      ).then((r) => r.json());
      setApplied(res);
      setPreview(null);
      await load();
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    load();

    const ws = new WebSocket(WS);
    ws.onopen = () => setLive(true);
    ws.onclose = () => setLive(false);
    ws.onmessage = (e) => {
      const msg = JSON.parse(e.data);
      if (msg.type === "TAMPER_DETECTED") {
        setAlert(msg);
        setVerification({ status: msg.status, broken_at_sequence: msg.broken_at_sequence, reason: msg.reason });
      }
      if (msg.type === "DEMO_RESET") setAlert(null);
      load();
    };

    function move(e) {
      const root = document.documentElement;
      root.style.setProperty("--px", (e.clientX / window.innerWidth - 0.5).toFixed(3));
      root.style.setProperty("--py", (e.clientY / window.innerHeight - 0.5).toFixed(3));
    }
    window.addEventListener("pointermove", move);
    return () => {
      ws.close();
      window.removeEventListener("pointermove", move);
    };
  }, []);

  const verified = verification?.status === "VERIFIED";
  const failed = verification && !verified;
  const brokenAt = verification?.broken_at_sequence;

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
            <a href="#metrics">Results</a>
            <a href="#ledger">Audit ledger</a>
          </div>
          <div className="right">
            <span className={`status ${live ? "on" : "off"}`}>
              <span className="pulse" />
              {live ? "Live updates on" : "Live updates off"}
            </span>
            <span className={`status ${connected ? "on" : "off"}`}>
              {connected ? "Backend online" : "Backend offline"}
            </span>
          </div>
        </Glass>

        {alert && (
          <div className="notice" style={{ fontWeight: 600 }}>
            TAMPER DETECTED. {failureMessage(alert)}
          </div>
        )}

        <section className="hero rise d1">
          <div>
            <div className="eyebrow">Access governance</div>
            <h1>See every access.<br />Trust every record.</h1>
            <p>
              Finds permissions nobody granted directly, shows the exact chain that gives them,
              and proves the audit history has not been changed.
            </p>
          </div>
          <div style={{ display: "flex", gap: 12, flexWrap: "wrap", justifyContent: "flex-end" }}>
            <button className="btn btn-ghost" onClick={load}>Refresh data</button>
            <button className="btn btn-ghost" onClick={resetDemo} disabled={busy}>Restore clean state</button>
            <button className="btn btn-primary" onClick={simulateAttack} disabled={busy}>Simulate attack</button>
            <button className="btn btn-primary" onClick={simulateRewrite} disabled={busy}>Simulate full rewrite</button>
          </div>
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
              {applied && (
                <div className="verify">
                  <strong>FIX APPLIED</strong>
                  <span>Removed {applied.removed.action} permission. The change is recorded in the audit ledger.</span>
                </div>
              )}
              {findings.length === 0 && <div className="empty">No violations found.</div>}
              {findings.map((f, i) => (
                <div key={i} className="finding">
                  <div className="finding-head">
                    <span className="severity">{f.severity}</span>
                    <span className="finding-title">{f.explanation}</span>
                  </div>
                  <div className="chain">
                    {f.path_names.map((name, j) => {
                      const isLast = j === f.path_names.length - 1;
                      return (
                        <span key={`${name}-${j}`} style={{ display: "flex", alignItems: "center", gap: 8 }}>
                          <span className={`chip ${isLast ? "risk" : ""}`}>{name}</span>
                          {!isLast && <span className="arrow">{"\u2192"}</span>}
                        </span>
                      );
                    })}
                  </div>
                  <div style={{ marginTop: 16 }}>
                    <button className="btn btn-primary" onClick={() => simulate(f)}>Simulate fix</button>
                  </div>
                </div>
              ))}

              {preview && (
                <div className="panel" style={{ padding: 24, marginTop: 8 }}>
                  <div className="card-title">Proposed fix for {preview.finding.user}</div>
                  <div className="card-sub">Removes only the inherited admin right. Legitimate access is kept.</div>
                  <div className="grid" style={{ marginTop: 18, gap: 16 }}>
                    <div className="span-4">
                      <div className="stat-label">Before</div>
                      {Object.entries(preview.before).map(([res, acts]) => (
                        <div key={res} className="chip" style={{ display: "inline-block", margin: "6px 6px 0 0" }}>{res}: {acts.join(", ")}</div>
                      ))}
                    </div>
                    <div className="span-4">
                      <div className="stat-label">After</div>
                      {Object.entries(preview.after).map(([res, acts]) => (
                        <div key={res} className="chip" style={{ display: "inline-block", margin: "6px 6px 0 0" }}>{res}: {acts.join(", ")}</div>
                      ))}
                    </div>
                    <div className="span-4">
                      <div className="stat-label">Lost access</div>
                      {Object.entries(preview.lost_access).map(([res, acts]) => (
                        <div key={res} className="chip risk" style={{ display: "inline-block", margin: "6px 6px 0 0" }}>{res}: {acts.join(", ")}</div>
                      ))}
                    </div>
                  </div>
                  <div style={{ display: "flex", gap: 12, marginTop: 22 }}>
                    <button className="btn btn-primary" onClick={apply} disabled={busy}>
                      {busy ? "Applying..." : "Approve and apply"}
                    </button>
                    <button className="btn btn-ghost" onClick={() => setPreview(null)}>Cancel</button>
                  </div>
                </div>
              )}
            </div>
          </Glass>

          <Glass id="metrics" className="span-12">
            <div className="card-head">
              <div>
                <div className="card-title">Measured results</div>
                <div className="card-sub">How well AccessGuard finds inherited access, compared with a basic checker.</div>
              </div>
            </div>
            <MetricsPanel />
          </Glass>

          <Glass id="ledger" className="span-12">
            <div className="card-head">
              <div>
                <div className="card-title">Audit ledger</div>
                <div className="card-sub">Each entry is fingerprinted with SHA-256, linked to the one before it, and checked against an external notary.</div>
              </div>
              <button className="btn btn-primary" onClick={verify} disabled={busy}>
                {busy ? "Checking..." : "Verify integrity"}
              </button>
            </div>
            <div className="card-body">
              {verification && (
                <div className={`verify ${verified ? "" : "bad"}`}>
                  <div>
                    <div className="card-sub" style={{ marginBottom: 6 }}>
                      {verification.layer === "external" ? "Checked against the external notary" : "Checked inside the local ledger only"}
                    </div>
                    <strong>{verification.status}</strong>{" "}
                    <span>
                      {verified
                        ? `${verification.entries_checked} entries checked. Every fingerprint matches the notary's record.`
                        : failureMessage(verification)}
                    </span>
                  </div>
                </div>
              )}
              {ledger.map((e) => {
                const isBroken = brokenAt === e.sequence;
                return (
                  <div key={e.sequence} className="entry" style={isBroken ? { borderColor: "rgba(225,29,72,0.6)", background: "#ffe4e6" } : undefined}>
                    <span className="seq">{String(e.sequence).padStart(2, "0")}</span>
                    <div>
                      <div className="action">
                        {e.action}{isBroken && <span className="tag-broken"> BROKEN</span>}
                      </div>
                      <div className="hash">{e.entry_hash}</div>
                    </div>
                  </div>
                );
              })}
            </div>
          </Glass>
        </section>
      </div>
    </>
  );
}

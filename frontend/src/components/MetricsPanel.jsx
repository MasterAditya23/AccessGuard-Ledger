import { useEffect, useState } from "react";

const API = "http://127.0.0.1:8000/api";

function Metric({ label, engine, baseline, good = "up" }) {
  return (
    <div className="metric-row">
      <div className="metric-label">{label}</div>
      <div className="metric-cell engine">
        <span className="metric-value">{engine}</span>
        <span className="metric-tag">AccessGuard</span>
      </div>
      <div className="metric-cell baseline">
        <span className="metric-value">{baseline}</span>
        <span className="metric-tag">Direct-only</span>
      </div>
    </div>
  );
}

export default function MetricsPanel() {
  const [data, setData] = useState(null);

  useEffect(() => {
    fetch(`${API}/metrics`).then((r) => r.json()).then(setData).catch(() => setData(null));
  }, []);

  if (!data) return <div className="empty">Metrics unavailable. Is the backend running?</div>;

  const e = data.engine;
  const b = data.baseline_direct_only;

  return (
    <div className="metrics">
      <div className="metric-head">
        <span />
        <span>AccessGuard</span>
        <span>Direct-only checker</span>
      </div>
      <Metric label="Detection rate" engine={`${e.detection_rate_percent}%`} baseline={`${b.detection_rate_percent}%`} />
      <Metric label="Precision" engine={`${e.precision_percent}%`} baseline={`${b.precision_percent}%`} />
      <Metric label="False positive rate" engine={`${e.false_positive_rate_percent}%`} baseline={`${b.false_positive_rate_percent}%`} />
      <Metric label="Risky cases missed" engine={e.false_negatives} baseline={b.false_negatives} />
      <p className="metric-note">
        Measured against a labelled test set of 2 risky and 6 legitimate cases. Small by design; a larger set is planned.
      </p>
    </div>
  );
}

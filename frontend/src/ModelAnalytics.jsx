import { useState, useEffect } from "react";
import { api } from "./api";

export function ModelAnalytics() {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [comparison, setComparison] = useState(null);
  const [explain, setExplain] = useState(null);
  const [drift, setDrift] = useState(null);
  
  // Live prediction state
  const [liveForm, setLiveForm] = useState({
    total_overs: 20,
    target_runs: 180,
    current_runs: 124,
    wickets_lost: 3,
    balls_bowled: 84,
    recent_runs_last_30_balls: 45
  });
  const [liveResult, setLiveResult] = useState(null);

  useEffect(() => {
    async function loadModelData() {
      setLoading(true);
      setError("");
      try {
        const [compData, expData, driftData] = await Promise.all([
          api.modelComparison(),
          api.modelExplain("ODI", "India", "Australia"),
          api.modelDrift()
        ]);
        setComparison(compData);
        setExplain(expData);
        setDrift(driftData);
      } catch (err) {
        setError(err.message || "Failed to load ML model analytics.");
      } finally {
        setLoading(false);
      }
    }
    loadModelData();
  }, []);

  async function handleCalculateLive() {
    try {
      const res = await api.predictLive(liveForm);
      setLiveResult(res);
    } catch (err) {
      setError(err.message);
    }
  }

  if (loading) {
    return <div className="card">Loading End-to-End Machine Learning Evaluation & SHAP Analysis...</div>;
  }

  if (error) {
    return <div className="card banner error">{error}</div>;
  }

  const bestModelName = comparison?.best_model || "Random Forest";
  const calib = comparison?.calibration_report;

  return (
    <div className="scoreboard-container">
      {/* 1. MODEL COMPARISON TABLE */}
      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <div>
            <h3>🏆 Automated Model Comparison Suite</h3>
            <p>Evaluated on unseen chronological test split ({comparison?.split_info?.test_samples} matches) with zero data leakage.</p>
          </div>
          <span className="team-tag" style={{ background: "#2563eb" }}>Best: {bestModelName}</span>
        </div>

        <div className="table-responsive">
          <table className="data-table">
            <thead>
              <tr>
                <th>Model Name</th>
                <th>Accuracy</th>
                <th>Precision</th>
                <th>Recall</th>
                <th>F1-Score</th>
                <th>ROC-AUC</th>
                <th>Brier Score</th>
                <th>Train Time</th>
              </tr>
            </thead>
            <tbody>
              {comparison?.models_comparison?.map((m) => {
                const isBest = m.model_name === bestModelName;
                return (
                  <tr key={m.model_name} className={isBest ? "highlight-row" : ""}>
                    <td>
                      <strong>{m.model_name}</strong> {isBest ? "⭐ (Selected)" : ""}
                    </td>
                    <td><strong className="stat-highlight">{(m.accuracy * 100).toFixed(2)}%</strong></td>
                    <td>{(m.precision * 100).toFixed(1)}%</td>
                    <td>{(m.recall * 100).toFixed(1)}%</td>
                    <td>{m.f1_score}</td>
                    <td><strong>{m.roc_auc}</strong></td>
                    <td>{m.brier_score}</td>
                    <td>{m.training_time_sec}s</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* 2. PROBABILITY CALIBRATION & RELIABILITY */}
      <div className="content-grid settings-grid">
        <div className="card">
          <h3>🎯 Probability Calibration (Platt Scaling)</h3>
          <p>Calibrates raw probabilities using Sigmoid regression to ensure 70% win probability represents true historical win rate.</p>

          <div className="stats-grid" style={{ marginTop: "16px" }}>
            <div className="stat-box">
              <span>Brier Score (Before → After)</span>
              <strong>{calib?.brier_score_before} → <span style={{ color: "#059669" }}>{calib?.brier_score_after}</span></strong>
            </div>
            <div className="stat-box">
              <span>Log Loss (Before → After)</span>
              <strong>{calib?.log_loss_before} → <span style={{ color: "#059669" }}>{calib?.log_loss_after}</span></strong>
            </div>
          </div>
        </div>

        {/* 3. EXPLAINABLE AI / SHAP EXPLANATION */}
        <div className="card">
          <h3>🧠 Explainable AI (SHAP Analysis)</h3>
          <p>Natural language explanation & feature attribution for India vs Australia match prediction.</p>
          
          <div style={{ background: "#f8fafc", padding: "14px", borderRadius: "12px", borderLeft: "4px solid #2563eb", marginTop: "12px" }}>
            <p style={{ margin: 0, fontStyle: "italic", lineHeight: 1.5 }}>
              "{explain?.natural_language_explanation}"
            </p>
          </div>

          <h4 style={{ marginTop: "16px" }}>Positive Factors for {explain?.predicted_winner}:</h4>
          <ul>
            {explain?.positive_contributions?.map((c, i) => (
              <li key={i} style={{ color: "#059669", fontWeight: 600 }}>{c.description}</li>
            ))}
          </ul>
        </div>
      </div>

      {/* 4. IN-GAME LIVE WIN PROBABILITY SIMULATOR */}
      <div className="card">
        <h3>⚡ Live Match In-Game Win Probability Simulator</h3>
        <p>Calculates dynamic win probability updates as overs, wickets, and run rates change live during a match.</p>

        <div className="scorer-buttons-grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: "14px" }}>
          <div>
            <label style={{ fontSize: "0.85rem", fontWeight: 600 }}>Total Overs:</label>
            <input type="number" value={liveForm.total_overs} onChange={e => setLiveForm({...liveForm, total_overs: parseInt(e.target.value)||20})} style={{ width: "100%", padding: "8px", borderRadius: "8px", border: "1px solid #ccc" }} />
          </div>
          <div>
            <label style={{ fontSize: "0.85rem", fontWeight: 600 }}>Target Runs:</label>
            <input type="number" value={liveForm.target_runs} onChange={e => setLiveForm({...liveForm, target_runs: parseInt(e.target.value)||0})} style={{ width: "100%", padding: "8px", borderRadius: "8px", border: "1px solid #ccc" }} />
          </div>
          <div>
            <label style={{ fontSize: "0.85rem", fontWeight: 600 }}>Current Runs:</label>
            <input type="number" value={liveForm.current_runs} onChange={e => setLiveForm({...liveForm, current_runs: parseInt(e.target.value)||0})} style={{ width: "100%", padding: "8px", borderRadius: "8px", border: "1px solid #ccc" }} />
          </div>
          <div>
            <label style={{ fontSize: "0.85rem", fontWeight: 600 }}>Wickets Lost:</label>
            <input type="number" value={liveForm.wickets_lost} onChange={e => setLiveForm({...liveForm, wickets_lost: parseInt(e.target.value)||0})} style={{ width: "100%", padding: "8px", borderRadius: "8px", border: "1px solid #ccc" }} />
          </div>
          <div>
            <label style={{ fontSize: "0.85rem", fontWeight: 600 }}>Balls Bowled:</label>
            <input type="number" value={liveForm.balls_bowled} onChange={e => setLiveForm({...liveForm, balls_bowled: parseInt(e.target.value)||0})} style={{ width: "100%", padding: "8px", borderRadius: "8px", border: "1px solid #ccc" }} />
          </div>
        </div>

        <button className="primary-btn" onClick={handleCalculateLive} style={{ marginTop: "12px" }}>
          🔄 Calculate Live Probability
        </button>

        {liveResult && (
          <div className="stats-grid" style={{ marginTop: "16px" }}>
            <div className="stat-box" style={{ background: "#ecfdf5", borderColor: "#a7f3d0" }}>
              <span>Batting Team Win Probability</span>
              <strong style={{ fontSize: "1.8rem", color: "#047857" }}>{liveResult.batting_team_win_probability}%</strong>
            </div>
            <div className="stat-box" style={{ background: "#fef2f2", borderColor: "#fecaca" }}>
              <span>Bowling Team Win Probability</span>
              <strong style={{ fontSize: "1.8rem", color: "#b91c1c" }}>{liveResult.bowling_team_win_probability}%</strong>
            </div>
            <div className="stat-box">
              <span>Required Run Rate (RRR)</span>
              <strong style={{ fontSize: "1.4rem" }}>{liveResult.required_run_rate || "N/A"}</strong>
            </div>
            <div className="stat-box">
              <span>Current Run Rate (CRR)</span>
              <strong style={{ fontSize: "1.4rem" }}>{liveResult.current_run_rate}</strong>
            </div>
          </div>
        )}
      </div>

      {/* 5. DATA DRIFT & MONITORING */}
      <div className="card">
        <h3>🛡️ Model Monitoring & Data Drift Report</h3>
        <p>Performs Kolmogorov-Smirnov statistical tests to detect feature distribution shifts between reference and production data.</p>
        
        <div style={{ margin: "14px 0", padding: "12px 16px", borderRadius: "10px", background: drift?.overall_drift_detected ? "#fff7ed" : "#f0fdf4", border: `1px solid ${drift?.overall_drift_detected ? "#fdba74" : "#86efac"}` }}>
          <strong>Status: {drift?.overall_drift_detected ? "⚠️ Potential Drift Detected" : "✅ Data Distributions Stable"}</strong>
          <p style={{ margin: "4px 0 0", color: "#334155" }}>{drift?.recommendation}</p>
        </div>

        <div className="table-responsive">
          <table className="data-table">
            <thead>
              <tr>
                <th>Feature Name</th>
                <th>KS Statistic</th>
                <th>p-value</th>
                <th>Drift Status</th>
                <th>Ref Mean</th>
                <th>Curr Mean</th>
              </tr>
            </thead>
            <tbody>
              {drift?.feature_details?.slice(0, 8).map((f) => (
                <tr key={f.feature}>
                  <td><strong>{f.feature}</strong></td>
                  <td>{f.ks_statistic}</td>
                  <td>{f.p_value}</td>
                  <td>{f.drift_detected ? <span className="status-badge red">Drift</span> : <span className="status-badge green">Stable</span>}</td>
                  <td>{f.ref_mean}</td>
                  <td>{f.curr_mean}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

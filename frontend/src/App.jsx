import { useEffect, useMemo, useState } from "react";
import { api } from "./api";
import { Scoreboard } from "./Scoreboard";
import { ModelAnalytics } from "./ModelAnalytics";

const navItems = [
  { key: "dashboard", label: "Dashboard" },
  { key: "scoreboard", label: "🔴 Live Scoreboard" },
  { key: "analytics", label: "🤖 ML & SHAP Analytics" },
  { key: "predict", label: "Predictions" },
  { key: "players", label: "Players" },
  { key: "teams", label: "Teams" },
  { key: "settings", label: "Settings" }
];

function App() {
  const [page, setPage] = useState("dashboard");
  const [backendReady, setBackendReady] = useState(false);
  const [bootMessage, setBootMessage] = useState("Starting Python analytics engine...");
  const [meta, setMeta] = useState(null);
  const [dashboard, setDashboard] = useState(null);
  const [playerFormat, setPlayerFormat] = useState("ODI");
  const [playerCountry, setPlayerCountry] = useState("All");
  const [playerQuery, setPlayerQuery] = useState("");
  const [playerList, setPlayerList] = useState([]);
  const [playerCountries, setPlayerCountries] = useState([]);
  const [selectedPlayer, setSelectedPlayer] = useState("");
  const [playerProfile, setPlayerProfile] = useState(null);
  const [teamFormat, setTeamFormat] = useState("ODI");
  const [teamQuery, setTeamQuery] = useState("");
  const [teamList, setTeamList] = useState([]);
  const [selectedTeam, setSelectedTeam] = useState("");
  const [teamProfile, setTeamProfile] = useState(null);
  const [predictFormat, setPredictFormat] = useState("ODI");
  const [predictOptions, setPredictOptions] = useState({ formats: [], teams: [], venue_modes: [] });
  const [predictForm, setPredictForm] = useState({
    format: "ODI",
    team_a: "",
    team_b: "",
    venue_mode: "Neutral",
    year: new Date().getFullYear()
  });
  const [predictionResult, setPredictionResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    let timerId;

    async function boot() {
      setError("");
      try {
        setBootMessage("Checking Python API...");
        await api.health();
        setBootMessage("Loading dataset and ML model...");
        const [metaData, dashboardData] = await Promise.all([api.meta(), api.dashboard()]);
        if (cancelled) return;
        setMeta(metaData);
        setDashboard(dashboardData);
        setBackendReady(true);
        setBootMessage("");
      } catch (err) {
        if (cancelled) return;
        setBackendReady(false);
        setBootMessage("Backend is still warming up. Retrying automatically...");
        timerId = setTimeout(boot, 3000);
      }
    }

    boot();
    return () => {
      cancelled = true;
      if (timerId) clearTimeout(timerId);
    };
  }, []);

  useEffect(() => {
    if (backendReady) loadPlayers();
  }, [backendReady, playerFormat, playerCountry]);

  useEffect(() => {
    if (backendReady) loadTeams();
  }, [backendReady, teamFormat]);

  useEffect(() => {
    if (!backendReady) return;
    api.predictOptions(predictFormat).then((data) => {
      setPredictOptions(data);
      setPredictForm((current) => ({
        ...current,
        format: predictFormat,
        team_a: current.team_a || data.teams?.[0] || "",
        team_b: current.team_b && current.team_b !== current.team_a ? current.team_b : data.teams?.[1] || data.teams?.[0] || "",
        venue_mode: current.venue_mode || data.venue_modes?.[0] || "Neutral"
      }));
    }).catch((err) => setError(err.message));
  }, [backendReady, predictFormat]);

  useEffect(() => {
    if (backendReady && selectedPlayer) {
      api.playerProfile(selectedPlayer, playerFormat).then(setPlayerProfile).catch((err) => setError(err.message));
    }
  }, [backendReady, selectedPlayer, playerFormat]);

  useEffect(() => {
    if (backendReady && selectedTeam) {
      api.teamProfile(selectedTeam, teamFormat).then(setTeamProfile).catch((err) => setError(err.message));
    }
  }, [backendReady, selectedTeam, teamFormat]);

  async function loadPlayers(query = playerQuery) {
    setLoading(true);
    setError("");
    try {
      const data = await api.players({ format: playerFormat, country: playerCountry, query });
      setPlayerList(data.items);
      setPlayerCountries(["All", ...data.countries]);
      if (data.items.length && !data.items.some((item) => item.player === selectedPlayer)) {
        setSelectedPlayer(data.items[0].player);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function loadTeams(query = teamQuery) {
    setLoading(true);
    setError("");
    try {
      const data = await api.teams({ format: teamFormat, query });
      setTeamList(data.items);
      if (data.items.length && !data.items.some((item) => item.country === selectedTeam)) {
        setSelectedTeam(data.items[0].country);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  const pageTitle = useMemo(() => navItems.find((item) => item.key === page)?.label || "Dashboard", [page]);

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">C</div>
          <div>
            <h1>Elite Cricket</h1>
            <p>Professional Suite</p>
          </div>
        </div>

        <nav className="nav">
          {navItems.map((item) => (
            <button key={item.key} className={`nav-item ${page === item.key ? "active" : ""}`} onClick={() => setPage(item.key)}>
              {item.label}
            </button>
          ))}
        </nav>

        <div className="sidebar-status">
          <span>System Status</span>
          <strong>{backendReady ? "Cloud Sync Active" : "Warming Up Backend"}</strong>
          <p>{meta ? `${meta.total_players} players loaded` : bootMessage || "Loading dataset..."}</p>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div>
            <h2>{pageTitle}</h2>
            <p>{meta ? `${meta.formats.join(", ")} • ${meta.date_range}` : bootMessage || "Connecting to API..."}</p>
          </div>
          <input className="global-search" placeholder="Search analytics..." />
        </header>

        {error ? <div className="banner error">{error}</div> : null}
        {!backendReady ? <div className="banner">{bootMessage}</div> : null}
        {loading ? <div className="banner">Loading latest analytics...</div> : null}

        <section className="page-scroll">
          {page === "dashboard" && <DashboardPage meta={meta} dashboard={dashboard} />}
          {page === "scoreboard" && <Scoreboard />}
          {page === "analytics" && <ModelAnalytics />}
          {page === "predict" && (
            <PredictPage
              predictFormat={predictFormat}
              setPredictFormat={setPredictFormat}
              predictOptions={predictOptions}
              predictForm={predictForm}
              setPredictForm={setPredictForm}
              predictionResult={predictionResult}
              onPredict={async () => {
                setLoading(true);
                setError("");
                try {
                  const result = await api.predict(predictForm);
                  if (result.error) {
                    setError(result.error);
                    return;
                  }
                  setPredictionResult(result);
                } catch (err) {
                  setError(err.message);
                } finally {
                  setLoading(false);
                }
              }}
            />
          )}
          {page === "players" && (
            <PlayersPage
              meta={meta}
              playerFormat={playerFormat}
              setPlayerFormat={setPlayerFormat}
              playerCountry={playerCountry}
              setPlayerCountry={setPlayerCountry}
              playerCountries={playerCountries}
              playerQuery={playerQuery}
              setPlayerQuery={setPlayerQuery}
              playerList={playerList}
              selectedPlayer={selectedPlayer}
              setSelectedPlayer={setSelectedPlayer}
              playerProfile={playerProfile}
              onSearch={() => loadPlayers()}
            />
          )}
          {page === "teams" && (
            <TeamsPage
              meta={meta}
              teamFormat={teamFormat}
              setTeamFormat={setTeamFormat}
              teamQuery={teamQuery}
              setTeamQuery={setTeamQuery}
              teamList={teamList}
              selectedTeam={selectedTeam}
              setSelectedTeam={setSelectedTeam}
              teamProfile={teamProfile}
              onSearch={() => loadTeams()}
            />
          )}
          {page === "settings" && <SettingsPage />}
        </section>
      </main>
    </div>
  );
}

function DashboardPage({ meta, dashboard }) {
  const summaryCards = [
    { label: "Formats", value: meta?.formats?.join(", ") || "--" },
    { label: "Players", value: meta?.total_players || "--" },
    { label: "Teams", value: meta?.total_teams || "--" },
    { label: "Date Range", value: meta?.date_range || "--" }
  ];

  return (
    <div className="content-grid dashboard-grid">
      <div className="kpi-row">
        {summaryCards.map((card) => (
          <article className="card kpi-card" key={card.label}>
            <span>{card.label}</span>
            <strong>{card.value}</strong>
          </article>
        ))}
      </div>

      <article className="card hero-card">
        <div>
          <p className="eyebrow">Live Now</p>
          <h3>International match intelligence hub</h3>
          <p>FastAPI serves player, team, and format analytics to React over HTTP. This screen is now frontend-ready instead of bound to Tkinter.</p>
          {dashboard?.prediction_sample ? (
            <div className="prediction-inline">
              <span>ML Sample</span>
              <strong>{dashboard.prediction_sample.winner}</strong>
              <p>
                {dashboard.prediction_sample.team_a} win chance {dashboard.prediction_sample.team_a_win_probability}% vs{" "}
                {dashboard.prediction_sample.team_b}
              </p>
            </div>
          ) : null}
        </div>
      </article>

      <article className="card side-card">
        <h3>Top Teams</h3>
        <ListTable rows={dashboard?.top_teams || []} columns={["country", "format", "win_rate"]} />
      </article>

      <article className="card wide-card">
        <h3>Top Batters</h3>
        <ListTable rows={dashboard?.top_batters || []} columns={["player", "country", "format", "runs", "batting_average", "strike_rate"]} />
      </article>

      <article className="card side-card">
        <h3>Top Bowlers</h3>
        <ListTable rows={dashboard?.top_bowlers || []} columns={["player", "country", "format", "wickets", "economy_rate"]} />
      </article>
    </div>
  );
}

function PredictPage({ predictFormat, setPredictFormat, predictOptions, predictForm, setPredictForm, predictionResult, onPredict }) {
  return (
    <div className="content-grid predict-grid">
      <article className="card filters-card">
        <div className="filter-row">
          <select value={predictFormat} onChange={(e) => setPredictFormat(e.target.value)}>
            {(predictOptions.formats?.length ? predictOptions.formats : ["ODI", "T20I", "Test"]).map((format) => (
              <option key={format}>{format}</option>
            ))}
          </select>
          <select
            value={predictForm.team_a}
            onChange={(e) => setPredictForm((current) => ({ ...current, team_a: e.target.value }))}
          >
            {predictOptions.teams?.map((team) => (
              <option key={`a-${team}`} value={team}>
                {team}
              </option>
            ))}
          </select>
          <select
            value={predictForm.team_b}
            onChange={(e) => setPredictForm((current) => ({ ...current, team_b: e.target.value }))}
          >
            {predictOptions.teams?.map((team) => (
              <option key={`b-${team}`} value={team}>
                {team}
              </option>
            ))}
          </select>
          <select
            value={predictForm.venue_mode}
            onChange={(e) => setPredictForm((current) => ({ ...current, venue_mode: e.target.value }))}
          >
            {(predictOptions.venue_modes?.length ? predictOptions.venue_modes : ["Home", "Away", "Neutral"]).map((mode) => (
              <option key={mode}>{mode}</option>
            ))}
          </select>
          <input
            type="number"
            value={predictForm.year}
            onChange={(e) => setPredictForm((current) => ({ ...current, year: Number(e.target.value) }))}
            placeholder="Year"
          />
          <button onClick={onPredict}>Run Prediction</button>
        </div>
      </article>

      <article className="card hero-card">
        <p className="eyebrow">ML Match Prediction</p>
        <h3>{predictionResult?.winner || "Select teams and run the model"}</h3>
        <p>
          This prediction is generated from historical international results plus team batting and bowling strength features from the loaded dataset.
        </p>
        <div className="stats-grid">
          <Stat label={`${predictForm.team_a || "Team A"} Win %`} value={predictionResult?.team_a_win_probability} />
          <Stat label={`${predictForm.team_b || "Team B"} Win %`} value={predictionResult?.team_b_win_probability} />
          <Stat label="Head-to-Head A %" value={predictionResult?.head_to_head_team_a} />
        </div>
      </article>

      <article className="card">
        <h3>{predictForm.team_a || "Team A"} Strength</h3>
        <ListTable
          rows={predictionResult?.team_a_strength ? [predictionResult.team_a_strength] : []}
          columns={["win_rate", "batting_average", "batting_runs_per_over", "bowling_average", "bowling_runs_per_over"]}
        />
      </article>

      <article className="card">
        <h3>{predictForm.team_b || "Team B"} Strength</h3>
        <ListTable
          rows={predictionResult?.team_b_strength ? [predictionResult.team_b_strength] : []}
          columns={["win_rate", "batting_average", "batting_runs_per_over", "bowling_average", "bowling_runs_per_over"]}
        />
      </article>
    </div>
  );
}

function PlayersPage(props) {
  const {
    meta,
    playerFormat,
    setPlayerFormat,
    playerCountry,
    setPlayerCountry,
    playerCountries,
    playerQuery,
    setPlayerQuery,
    playerList,
    selectedPlayer,
    setSelectedPlayer,
    playerProfile,
    onSearch
  } = props;

  return (
    <div className="content-grid players-grid">
      <article className="card filters-card">
        <div className="filter-row">
          <select value={playerFormat} onChange={(e) => setPlayerFormat(e.target.value)}>
            {meta?.formats?.map((format) => (
              <option key={format}>{format}</option>
            ))}
          </select>
          <select value={playerCountry} onChange={(e) => setPlayerCountry(e.target.value)}>
            {playerCountries.map((country) => (
              <option key={country}>{country}</option>
            ))}
          </select>
          <input value={playerQuery} onChange={(e) => setPlayerQuery(e.target.value)} placeholder="Search player name" />
          <button onClick={onSearch}>Search</button>
        </div>
        <div className="filter-row">
          <select value={selectedPlayer} onChange={(e) => setSelectedPlayer(e.target.value)}>
            {playerList.map((player) => (
              <option key={`${player.player}-${player.country}`} value={player.player}>
                {player.player} [{player.country}]
              </option>
            ))}
          </select>
        </div>
      </article>

      <article className="card player-hero">
        <p className="eyebrow">{playerProfile?.profile?.country || "--"} • {playerProfile?.profile?.format || "--"}</p>
        <h3>{playerProfile?.profile?.player || "Select a player"}</h3>
        <p>{playerProfile?.profile?.role || "Role unavailable"}</p>
        <div className="stats-grid">
          <Stat label="Runs" value={playerProfile?.profile?.runs} />
          <Stat label="Bat Avg" value={playerProfile?.profile?.batting_average} />
          <Stat label="SR" value={playerProfile?.profile?.strike_rate} />
          <Stat label="Wickets" value={playerProfile?.profile?.wickets} />
          <Stat label="Bowl Avg" value={playerProfile?.profile?.bowling_average} />
          <Stat label="Economy" value={playerProfile?.profile?.economy_rate} />
        </div>
      </article>

      <article className="card">
        <h3>Career by Format</h3>
        <ListTable rows={playerProfile?.career_by_format || []} columns={["format", "runs", "wickets", "batting_average", "strike_rate", "economy_rate"]} />
      </article>

      <article className="card">
        <h3>Against Opponents</h3>
        <ListTable rows={playerProfile?.against || []} columns={["opposition", "runs", "wickets", "batting_average", "strike_rate"]} />
      </article>

      <article className="card wide-card">
        <h3>Recent Innings</h3>
        <ListTable rows={playerProfile?.recent || []} columns={["date", "opposition", "ground", "runs", "balls_faced", "batting_strike_rate", "wickets"]} />
      </article>
    </div>
  );
}

function TeamsPage(props) {
  const { meta, teamFormat, setTeamFormat, teamQuery, setTeamQuery, teamList, selectedTeam, setSelectedTeam, teamProfile, onSearch } = props;
  return (
    <div className="content-grid teams-grid">
      <article className="card filters-card">
        <div className="filter-row">
          <select value={teamFormat} onChange={(e) => setTeamFormat(e.target.value)}>
            {meta?.formats?.map((format) => (
              <option key={format}>{format}</option>
            ))}
          </select>
          <input value={teamQuery} onChange={(e) => setTeamQuery(e.target.value)} placeholder="Search team name" />
          <button onClick={onSearch}>Search</button>
        </div>
        <div className="filter-row">
          <select value={selectedTeam} onChange={(e) => setSelectedTeam(e.target.value)}>
            {teamList.map((team) => (
              <option key={`${team.country}-${team.format}`} value={team.country}>
                {team.country} [{team.format}]
              </option>
            ))}
          </select>
        </div>
      </article>

      <article className="card">
        <h3>Team Profile</h3>
        <ListTable rows={teamProfile?.profile || []} columns={["format", "matches_played", "wins", "losses", "win_rate", "batting_average", "bowling_average"]} />
      </article>

      <article className="card">
        <h3>Against Opponents</h3>
        <ListTable rows={teamProfile?.against || []} columns={["opponent", "matches", "wins", "losses", "win_rate"]} />
      </article>

      <article className="card">
        <h3>Top Batters</h3>
        <ListTable rows={teamProfile?.top_batters || []} columns={["player", "runs", "batting_average", "strike_rate"]} />
      </article>

      <article className="card">
        <h3>Top Bowlers</h3>
        <ListTable rows={teamProfile?.top_bowlers || []} columns={["player", "wickets", "bowling_average", "economy_rate"]} />
      </article>

      <article className="card wide-card">
        <h3>Recent Results</h3>
        <ListTable rows={teamProfile?.recent || []} columns={["date", "opponent", "result", "margin", "home_away", "ground"]} />
      </article>
    </div>
  );
}

function SettingsPage() {
  return (
    <div className="content-grid settings-grid">
      <article className="card hero-card">
        <p className="eyebrow">Architecture</p>
        <h3>React Frontend + Python API</h3>
        <p>Frontend sends HTTP requests to FastAPI endpoints. Python hosts the analytics engine and returns JSON. React renders the response into a modern UI.</p>
      </article>
      <article className="card">
        <h3>Current Flow</h3>
        <p>React Frontend → FastAPI → CricketAnalyticsEngine → JSON Response → React UI</p>
      </article>
    </div>
  );
}

function Stat({ label, value }) {
  return (
    <div className="stat-box">
      <span>{label}</span>
      <strong>{value ?? "--"}</strong>
    </div>
  );
}

function ListTable({ rows, columns }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column}>{column.replaceAll("_", " ")}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.length ? (
            rows.map((row, index) => (
              <tr key={index}>
                {columns.map((column) => (
                  <td key={column}>{formatValue(row[column])}</td>
                ))}
              </tr>
            ))
          ) : (
            <tr>
              <td colSpan={columns.length}>No data available.</td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}

function formatValue(value) {
  if (value === null || value === undefined || value === "") {
    return "--";
  }
  if (typeof value === "number") {
    return Number.isInteger(value) ? value : value.toFixed(2);
  }
  return value;
}

export default App;

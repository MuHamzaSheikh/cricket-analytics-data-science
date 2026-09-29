import { useState, useEffect } from "react";

const LOCAL_STORAGE_MATCHES_KEY = "cricket_scoreboard_matches";
const LOCAL_STORAGE_ACTIVE_KEY = "cricket_scoreboard_active_match";

export function Scoreboard() {
  const [activeTab, setActiveTab] = useState("scorer"); // "scorer", "setup", "history", "player_stats"
  
  // Setup state
  const [teamA, setTeamA] = useState("Lions Cricket Club");
  const [teamB, setTeamB] = useState("Tigers Strikers");
  const [maxOvers, setMaxOvers] = useState(10);
  const [teamAPlayers, setTeamAPlayers] = useState([
    "Alex Smith", "Babar Ali", "Charles King", "David Miller", "Ethan Hunt", 
    "Fahad Khan", "George Paul", "Hassan Raza", "Imran Nazir", "John Doe", "Kevin Pietersen"
  ]);
  const [teamBPlayers, setTeamBPlayers] = useState([
    "Zain Malik", "Yousuf Khan", "Xander Cage", "Will Smith", "Victor Hugo", 
    "Usman Qadir", "Tariq Jameel", "Saqlain Mushtaq", "Rizwan Ahmed", "Qasim Ali", "Peter Parker"
  ]);
  const [newPlayerA, setNewPlayerA] = useState("");
  const [newPlayerB, setNewPlayerB] = useState("");

  // Live Match State
  const [match, setMatch] = useState(() => {
    const saved = localStorage.getItem(LOCAL_STORAGE_ACTIVE_KEY);
    if (saved) {
      try { return JSON.parse(saved); } catch (e) { /* ignore */ }
    }
    return createNewMatchState("Lions Cricket Club", "Tigers Strikers", 10, [
      "Alex Smith", "Babar Ali", "Charles King", "David Miller", "Ethan Hunt"
    ], [
      "Zain Malik", "Yousuf Khan", "Xander Cage", "Will Smith", "Victor Hugo"
    ]);
  });

  // Past Completed Matches
  const [matchHistory, setMatchHistory] = useState(() => {
    const saved = localStorage.getItem(LOCAL_STORAGE_MATCHES_KEY);
    if (saved) {
      try { return JSON.parse(saved); } catch (e) { /* ignore */ }
    }
    return [];
  });

  // Selected match for viewing scorecard in history
  const [viewMatchIndex, setViewMatchIndex] = useState(null);

  // Sync to local storage
  useEffect(() => {
    if (match) {
      localStorage.setItem(LOCAL_STORAGE_ACTIVE_KEY, JSON.stringify(match));
    }
  }, [match]);

  useEffect(() => {
    localStorage.setItem(LOCAL_STORAGE_MATCHES_KEY, JSON.stringify(matchHistory));
  }, [matchHistory]);

  function createNewMatchState(tA, tB, overs, squadA, squadB) {
    return {
      id: Date.now(),
      date: new Date().toLocaleDateString() + " " + new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      teamA: tA,
      teamB: tB,
      maxOvers: parseInt(overs) || 10,
      currentInnings: 1, // 1 or 2
      battingTeam: tA,
      bowlingTeam: tB,
      target: null,
      isFinished: false,
      winnerMessage: "",
      
      // Batting & Bowling Squads
      squadA: [...squadA],
      squadB: [...squadB],

      // Scorecard per Innings
      innings1: {
        team: tA,
        totalRuns: 0,
        wickets: 0,
        ballsBowled: 0,
        extras: 0,
        deliveries: [], // ball by ball history
        batters: squadA.map(name => ({
          name,
          runs: 0,
          balls: 0,
          fours: 0,
          sixes: 0,
          isOut: false,
          isBatting: false,
          dismissal: ""
        })),
        bowlers: squadB.map(name => ({
          name,
          overs: 0,
          balls: 0,
          maidens: 0,
          runsConceded: 0,
          wickets: 0
        })),
        striker: squadA[0] || "Batter 1",
        nonStriker: squadA[1] || "Batter 2",
        currentBowler: squadB[0] || "Bowler 1"
      },

      innings2: {
        team: tB,
        totalRuns: 0,
        wickets: 0,
        ballsBowled: 0,
        extras: 0,
        deliveries: [],
        batters: squadB.map(name => ({
          name,
          runs: 0,
          balls: 0,
          fours: 0,
          sixes: 0,
          isOut: false,
          isBatting: false,
          dismissal: ""
        })),
        bowlers: squadA.map(name => ({
          name,
          overs: 0,
          balls: 0,
          maidens: 0,
          runsConceded: 0,
          wickets: 0
        })),
        striker: squadB[0] || "Batter 1",
        nonStriker: squadB[1] || "Batter 2",
        currentBowler: squadA[0] || "Bowler 1"
      }
    };
  }

  function handleStartNewMatch() {
    if (!teamA.trim() || !teamB.trim()) {
      alert("Please provide valid team names.");
      return;
    }
    const newMatch = createNewMatchState(teamA, teamB, maxOvers, teamAPlayers, teamBPlayers);
    setMatch(newMatch);
    setActiveTab("scorer");
  }

  function getCurrentInningsObj() {
    return match.currentInnings === 1 ? match.innings1 : match.innings2;
  }

  // Record delivery (e.g. 0, 1, 2, 3, 4, 6, 'W', 'WD', 'NB')
  function recordDelivery(type, runsVal = 0) {
    if (match.isFinished) return;

    setMatch(prevMatch => {
      const nextMatch = JSON.parse(JSON.stringify(prevMatch));
      const innKey = nextMatch.currentInnings === 1 ? "innings1" : "innings2";
      const inn = nextMatch[innKey];
      
      let isLegalBall = true;
      let runScored = 0;
      let isWicket = false;
      let extraType = null;

      if (typeof type === "number") {
        runScored = type;
      } else if (type === "W") {
        isWicket = true;
        runScored = runsVal;
      } else if (type === "WD") {
        isLegalBall = false;
        extraType = "Wide";
        runScored = 1 + runsVal;
      } else if (type === "NB") {
        isLegalBall = false;
        extraType = "No Ball";
        runScored = 1 + runsVal;
      }

      // Update total runs and extras
      inn.totalRuns += runScored;
      if (!isLegalBall) inn.extras += (extraType === "Wide" || extraType === "No Ball") ? 1 : 0;

      // Update Balls & Overs
      if (isLegalBall) {
        inn.ballsBowled += 1;
      }

      // Update Batter Stats
      let strikerObj = inn.batters.find(b => b.name === inn.striker);
      if (!strikerObj) {
        strikerObj = { name: inn.striker, runs: 0, balls: 0, fours: 0, sixes: 0, isOut: false, isBatting: true, dismissal: "" };
        inn.batters.push(strikerObj);
      }
      strikerObj.isBatting = true;

      let batRuns = (extraType === "Wide") ? 0 : (extraType === "No Ball" ? runsVal : runScored);
      strikerObj.runs += batRuns;
      if (isLegalBall) strikerObj.balls += 1;
      if (batRuns === 4) strikerObj.fours += 1;
      if (batRuns === 6) strikerObj.sixes += 1;

      // Handle Wicket
      if (isWicket) {
        inn.wickets += 1;
        strikerObj.isOut = true;
        strikerObj.isBatting = false;
        strikerObj.dismissal = `b ${inn.currentBowler}`;

        // Auto assign next striker if available
        const remaining = inn.batters.filter(b => !b.isOut && b.name !== inn.nonStriker && b.name !== inn.striker);
        if (remaining.length > 0) {
          inn.striker = remaining[0].name;
        }
      }

      // Update Bowler Stats
      let bowlerObj = inn.bowlers.find(b => b.name === inn.currentBowler);
      if (!bowlerObj) {
        bowlerObj = { name: inn.currentBowler, overs: 0, balls: 0, maidens: 0, runsConceded: 0, wickets: 0 };
        inn.bowlers.push(bowlerObj);
      }
      bowlerObj.runsConceded += runScored;
      if (isLegalBall) bowlerObj.balls += 1;
      if (isWicket) bowlerObj.wickets += 1;

      // Calculate bowler overs notation
      bowlerObj.overs = Math.floor(bowlerObj.balls / 6) + (bowlerObj.balls % 6) / 10;

      // Log delivery label
      let ballLabel = type === "W" ? "W" : (type === "WD" ? `${runScored}wd` : (type === "NB" ? `${runScored}nb` : `${runScored}`));
      inn.deliveries.push({
        ballNum: inn.ballsBowled,
        label: ballLabel,
        runs: runScored,
        isWicket,
        striker: inn.striker,
        bowler: inn.currentBowler
      });

      // Strike Rotation logic
      if (isLegalBall && (runScored % 2 !== 0)) {
        const temp = inn.striker;
        inn.striker = inn.nonStriker;
        inn.nonStriker = temp;
      }

      // Over completion logic (6 legal balls)
      if (isLegalBall && (inn.ballsBowled % 6 === 0)) {
        // Rotate strike at end of over
        const temp = inn.striker;
        inn.striker = inn.nonStriker;
        inn.nonStriker = temp;
      }

      // Check Innings 1 Completion
      const maxBalls = nextMatch.maxOvers * 6;
      if (nextMatch.currentInnings === 1) {
        if (inn.ballsBowled >= maxBalls || inn.wickets >= 10) {
          nextMatch.currentInnings = 2;
          nextMatch.target = inn.totalRuns + 1;
        }
      } else if (nextMatch.currentInnings === 2) {
        // Check Match Finish (Innings 2)
        if (inn.totalRuns >= nextMatch.target) {
          nextMatch.isFinished = true;
          const wicketsLeft = 10 - inn.wickets;
          nextMatch.winnerMessage = `🎉 ${nextMatch.teamB} won by ${wicketsLeft} wicket${wicketsLeft > 1 ? 's' : ''}!`;
          setMatchHistory(prev => [nextMatch, ...prev]);
        } else if (inn.ballsBowled >= maxBalls || inn.wickets >= 10) {
          nextMatch.isFinished = true;
          if (inn.totalRuns === nextMatch.target - 1) {
            nextMatch.winnerMessage = "🤝 Match Tied!";
          } else {
            const margin = (nextMatch.target - 1) - inn.totalRuns;
            nextMatch.winnerMessage = `🎉 ${nextMatch.teamA} won by ${margin} run${margin > 1 ? 's' : ''}!`;
          }
          setMatchHistory(prev => [nextMatch, ...prev]);
        }
      }

      return nextMatch;
    });
  }

  function handleUndoDelivery() {
    if (!match) return;
    setMatch(prevMatch => {
      const nextMatch = JSON.parse(JSON.stringify(prevMatch));
      const innKey = nextMatch.currentInnings === 1 ? "innings1" : "innings2";
      const inn = nextMatch[innKey];
      if (!inn.deliveries.length) return prevMatch;

      const lastDel = inn.deliveries.pop();
      inn.totalRuns = Math.max(0, inn.totalRuns - lastDel.runs);
      if (lastDel.isWicket) inn.wickets = Math.max(0, inn.wickets - 1);
      
      const isLegal = !lastDel.label.includes("wd") && !lastDel.label.includes("nb");
      if (isLegal) inn.ballsBowled = Math.max(0, inn.ballsBowled - 1);

      return nextMatch;
    });
  }

  // Calculate Aggregated Player Career / Tournament Stats across all played matches
  function getAggregatedPlayerStats() {
    const statsMap = {};

    const allMatches = [...matchHistory];
    if (match) allMatches.push(match);

    allMatches.forEach(m => {
      [m.innings1, m.innings2].forEach(inn => {
        if (!inn) return;
        // Batters
        (inn.batters || []).forEach(b => {
          if (!b.name) return;
          if (!statsMap[b.name]) {
            statsMap[b.name] = {
              name: b.name,
              team: inn.team,
              batInnings: 0,
              runs: 0,
              balls: 0,
              outs: 0,
              fours: 0,
              sixes: 0,
              highest: 0,
              bowlOvers: 0,
              runsConceded: 0,
              wickets: 0
            };
          }
          if (b.balls > 0 || b.runs > 0 || b.isOut) {
            statsMap[b.name].batInnings += 1;
            statsMap[b.name].runs += b.runs;
            statsMap[b.name].balls += b.balls;
            if (b.isOut) statsMap[b.name].outs += 1;
            statsMap[b.name].fours += b.fours;
            statsMap[b.name].sixes += b.sixes;
            if (b.runs > statsMap[b.name].highest) statsMap[b.name].highest = b.runs;
          }
        });

        // Bowlers
        (inn.bowlers || []).forEach(bw => {
          if (!bw.name) return;
          if (!statsMap[bw.name]) {
            statsMap[bw.name] = {
              name: bw.name,
              team: inn.team === m.teamA ? m.teamB : m.teamA,
              batInnings: 0, runs: 0, balls: 0, outs: 0, fours: 0, sixes: 0, highest: 0,
              bowlOvers: 0, runsConceded: 0, wickets: 0
            };
          }
          if (bw.balls > 0) {
            statsMap[bw.name].bowlOvers += bw.balls / 6;
            statsMap[bw.name].runsConceded += bw.runsConceded;
            statsMap[bw.name].wickets += bw.wickets;
          }
        });
      });
    });

    return Object.values(statsMap).map(p => {
      const batAvg = p.outs > 0 ? (p.runs / p.outs).toFixed(2) : (p.runs > 0 ? p.runs.toFixed(2) : "0.00");
      const strikeRate = p.balls > 0 ? ((p.runs / p.balls) * 100).toFixed(1) : "0.0";
      const bowlAvg = p.wickets > 0 ? (p.runsConceded / p.wickets).toFixed(2) : (p.runsConceded > 0 ? "-" : "0.00");
      const economy = p.bowlOvers > 0 ? (p.runsConceded / p.bowlOvers).toFixed(2) : "0.00";
      return {
        ...p,
        batAvg,
        strikeRate,
        bowlAvg,
        economy
      };
    });
  }

  const currentInn = getCurrentInningsObj();
  const oversFormatted = `${Math.floor(currentInn.ballsBowled / 6)}.${currentInn.ballsBowled % 6}`;
  const crr = currentInn.ballsBowled > 0 ? ((currentInn.totalRuns / currentInn.ballsBowled) * 6).toFixed(2) : "0.00";
  const rrr = (match.currentInnings === 2 && match.target) 
    ? (((match.target - currentInn.totalRuns) / Math.max(1, (match.maxOvers * 6 - currentInn.ballsBowled))) * 6).toFixed(2) 
    : null;

  const playerStatsList = getAggregatedPlayerStats();

  return (
    <div className="scoreboard-container">
      {/* Scoreboard Navigation Sub-header */}
      <div className="scoreboard-tabs">
        <button className={activeTab === "scorer" ? "tab-btn active" : "tab-btn"} onClick={() => setActiveTab("scorer")}>
          🔴 Live Scorer & Scorecard
        </button>
        <button className={activeTab === "setup" ? "tab-btn active" : "tab-btn"} onClick={() => setActiveTab("setup")}>
          ⚙️ Match Setup & Teams
        </button>
        <button className={activeTab === "player_stats" ? "tab-btn active" : "tab-btn"} onClick={() => setActiveTab("player_stats")}>
          📊 Player Averages & Stats
        </button>
        <button className={activeTab === "history" ? "tab-btn active" : "tab-btn"} onClick={() => setActiveTab("history")}>
          📜 Match History ({matchHistory.length})
        </button>
      </div>

      {/* 1. LIVE MATCH SCORER TAB */}
      {activeTab === "scorer" && match && (
        <div className="content-grid">
          {/* Winner Banner */}
          {match.isFinished && (
            <div className="card winner-banner">
              <h2>{match.winnerMessage}</h2>
              <p>Match is complete! All player statistics have been recorded into history.</p>
              <button className="primary-btn" onClick={() => setActiveTab("setup")}>Start Another Match</button>
            </div>
          )}

          {/* Main Score Board Header Card */}
          <div className="card live-scorecard-header">
            <div className="score-header-top">
              <div className="team-badge">
                <span className="team-tag">Batting</span>
                <h3>{currentInn.team}</h3>
              </div>
              <div className="live-overs-badge">
                {match.currentInnings === 1 ? "1st Innings" : "2nd Innings"} ({match.maxOvers} Overs Limit)
              </div>
            </div>

            <div className="big-score-display">
              <div className="score-number">
                {currentInn.totalRuns}<span className="wickets-slash">/{currentInn.wickets}</span>
              </div>
              <div className="overs-number">
                Overs: <strong>{oversFormatted}</strong> / {match.maxOvers}
              </div>
            </div>

            <div className="run-rates-bar">
              <div>CRR: <strong>{crr}</strong></div>
              {match.currentInnings === 2 && match.target && (
                <>
                  <div>Target: <strong>{match.target}</strong></div>
                  <div>Need: <strong>{Math.max(0, match.target - currentInn.totalRuns)}</strong> runs off <strong>{match.maxOvers * 6 - currentInn.ballsBowled}</strong> balls</div>
                  <div>RRR: <strong>{rrr}</strong></div>
                </>
              )}
            </div>

            {/* Ball Timeline */}
            <div className="ball-tracker">
              <span>Recent Balls:</span>
              <div className="balls-list">
                {currentInn.deliveries.slice(-8).map((d, i) => (
                  <span key={i} className={`ball-pill ${d.label.includes("W") ? "wicket" : d.label.includes("4") || d.label.includes("6") ? "boundary" : ""}`}>
                    {d.label}
                  </span>
                ))}
              </div>
            </div>
          </div>

          {/* Quick Action Control Panel for Umpire / Scorer */}
          {!match.isFinished && (
            <div className="card scorer-controls">
              <h3>⚡ Quick Ball Entry Panel</h3>
              
              <div className="scorer-buttons-grid">
                <button className="score-btn dot" onClick={() => recordDelivery(0)}>0 (Dot)</button>
                <button className="score-btn run" onClick={() => recordDelivery(1)}>1 Run</button>
                <button className="score-btn run" onClick={() => recordDelivery(2)}>2 Runs</button>
                <button className="score-btn run" onClick={() => recordDelivery(3)}>3 Runs</button>
                <button className="score-btn boundary4" onClick={() => recordDelivery(4)}>4️⃣ FOUR</button>
                <button className="score-btn boundary6" onClick={() => recordDelivery(6)}>6️⃣ SIX</button>
                <button className="score-btn wicket-btn" onClick={() => recordDelivery("W")}>🔴 WICKET</button>
                <button className="score-btn extra" onClick={() => recordDelivery("WD")}>Wide (+1)</button>
                <button className="score-btn extra" onClick={() => recordDelivery("NB")}>No Ball (+1)</button>
                <button className="score-btn undo" onClick={handleUndoDelivery}>↩️ Undo Ball</button>
              </div>

              {/* Batter & Bowler Selector */}
              <div className="active-player-selectors">
                <div className="selector-group">
                  <label>🏏 Striker:</label>
                  <select 
                    value={currentInn.striker} 
                    onChange={e => {
                      setMatch(m => {
                        const next = JSON.parse(JSON.stringify(m));
                        const inn = next.currentInnings === 1 ? next.innings1 : next.innings2;
                        inn.striker = e.target.value;
                        return next;
                      });
                    }}
                  >
                    {currentInn.batters.map(b => (
                      <option key={b.name} value={b.name}>{b.name} {b.isOut ? "(Out)" : ""}</option>
                    ))}
                  </select>
                </div>

                <div className="selector-group">
                  <label>🏏 Non-Striker:</label>
                  <select 
                    value={currentInn.nonStriker} 
                    onChange={e => {
                      setMatch(m => {
                        const next = JSON.parse(JSON.stringify(m));
                        const inn = next.currentInnings === 1 ? next.innings1 : next.innings2;
                        inn.nonStriker = e.target.value;
                        return next;
                      });
                    }}
                  >
                    {currentInn.batters.map(b => (
                      <option key={b.name} value={b.name}>{b.name} {b.isOut ? "(Out)" : ""}</option>
                    ))}
                  </select>
                </div>

                <div className="selector-group">
                  <label>⚾ Active Bowler:</label>
                  <select 
                    value={currentInn.currentBowler} 
                    onChange={e => {
                      setMatch(m => {
                        const next = JSON.parse(JSON.stringify(m));
                        const inn = next.currentInnings === 1 ? next.innings1 : next.innings2;
                        inn.currentBowler = e.target.value;
                        return next;
                      });
                    }}
                  >
                    {currentInn.bowlers.map(bw => (
                      <option key={bw.name} value={bw.name}>{bw.name}</option>
                    ))}
                  </select>
                </div>
              </div>
            </div>
          )}

          {/* Current Innings Scorecard Table */}
          <div className="card">
            <h3>🏏 Batting Scorecard - {currentInn.team}</h3>
            <div className="table-responsive">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Batter</th>
                    <th>Status</th>
                    <th>Runs</th>
                    <th>Balls</th>
                    <th>4s</th>
                    <th>6s</th>
                    <th>Strike Rate</th>
                  </tr>
                </thead>
                <tbody>
                  {currentInn.batters.map((b) => {
                    const sr = b.balls > 0 ? ((b.runs / b.balls) * 100).toFixed(1) : "0.0";
                    const isCurrent = b.name === currentInn.striker || b.name === currentInn.nonStriker;
                    return (
                      <tr key={b.name} className={isCurrent ? "highlight-row" : ""}>
                        <td>
                          <strong>{b.name}</strong> {b.name === currentInn.striker ? "🏏 *" : (b.name === currentInn.nonStriker ? " *" : "")}
                        </td>
                        <td>{b.isOut ? <span className="status-badge red">{b.dismissal}</span> : (isCurrent ? <span className="status-badge green">Batting</span> : "Yet to Bat")}</td>
                        <td><strong>{b.runs}</strong></td>
                        <td>{b.balls}</td>
                        <td>{b.fours}</td>
                        <td>{b.sixes}</td>
                        <td>{sr}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>

          {/* Current Innings Bowling Card */}
          <div className="card">
            <h3>⚾ Bowling Figures</h3>
            <div className="table-responsive">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Bowler</th>
                    <th>Overs</th>
                    <th>Runs</th>
                    <th>Wickets</th>
                    <th>Economy</th>
                  </tr>
                </thead>
                <tbody>
                  {currentInn.bowlers.map((bw) => {
                    const econ = bw.balls > 0 ? ((bw.runsConceded / bw.balls) * 6).toFixed(2) : "0.00";
                    return (
                      <tr key={bw.name} className={bw.name === currentInn.currentBowler ? "highlight-row" : ""}>
                        <td><strong>{bw.name}</strong> {bw.name === currentInn.currentBowler ? "⚾ (Bowling)" : ""}</td>
                        <td>{Math.floor(bw.balls / 6)}.{bw.balls % 6}</td>
                        <td>{bw.runsConceded}</td>
                        <td><strong>{bw.wickets}</strong></td>
                        <td>{econ}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* 2. MATCH SETUP TAB */}
      {activeTab === "setup" && (
        <div className="content-grid settings-grid">
          <div className="card">
            <h3>⚙️ Configure New Local Match</h3>
            <p>Set up match teams, format overs, and player squads for outdoor/local cricket recording.</p>
            
            <div className="form-group">
              <label>Team A Name:</label>
              <input type="text" value={teamA} onChange={e => setTeamA(e.target.value)} placeholder="e.g. Lions Club" />
            </div>

            <div className="form-group">
              <label>Team B Name:</label>
              <input type="text" value={teamB} onChange={e => setTeamB(e.target.value)} placeholder="e.g. Tigers Strikers" />
            </div>

            <div className="form-group">
              <label>Total Match Overs:</label>
              <select value={maxOvers} onChange={e => setMaxOvers(e.target.value)}>
                <option value={5}>5 Overs (Quick Match)</option>
                <option value={8}>8 Overs</option>
                <option value={10}>10 Overs (T10)</option>
                <option value={20}>20 Overs (T20)</option>
                <option value={50}>50 Overs (ODI)</option>
              </select>
            </div>

            <button className="primary-btn" onClick={handleStartNewMatch} style={{ marginTop: "16px" }}>
              🚀 Launch Scoreboard & Start Scoring
            </button>
          </div>

          <div className="card">
            <h3>👥 Manage Player Rosters</h3>
            
            <h4>{teamA} Squad ({teamAPlayers.length}):</h4>
            <div className="tag-cloud">
              {teamAPlayers.map((p, idx) => (
                <span key={idx} className="player-tag">
                  {p} <button onClick={() => setTeamAPlayers(teamAPlayers.filter((_, i) => i !== idx))}>×</button>
                </span>
              ))}
            </div>
            <div className="add-player-input">
              <input 
                type="text" 
                placeholder="Add player to Team A..." 
                value={newPlayerA} 
                onChange={e => setNewPlayerA(e.target.value)} 
              />
              <button onClick={() => {
                if (newPlayerA.trim()) {
                  setTeamAPlayers([...teamAPlayers, newPlayerA.trim()]);
                  setNewPlayerA("");
                }
              }}>+ Add</button>
            </div>

            <hr style={{ margin: "20px 0", borderColor: "#e5e0d8" }} />

            <h4>{teamB} Squad ({teamBPlayers.length}):</h4>
            <div className="tag-cloud">
              {teamBPlayers.map((p, idx) => (
                <span key={idx} className="player-tag">
                  {p} <button onClick={() => setTeamBPlayers(teamBPlayers.filter((_, i) => i !== idx))}>×</button>
                </span>
              ))}
            </div>
            <div className="add-player-input">
              <input 
                type="text" 
                placeholder="Add player to Team B..." 
                value={newPlayerB} 
                onChange={e => setNewPlayerB(e.target.value)} 
              />
              <button onClick={() => {
                if (newPlayerB.trim()) {
                  setTeamBPlayers([...teamBPlayers, newPlayerB.trim()]);
                  setNewPlayerB("");
                }
              }}>+ Add</button>
            </div>
          </div>
        </div>
      )}

      {/* 3. AGGREGATED PLAYER STATS & AVERAGES */}
      {activeTab === "player_stats" && (
        <div className="content-grid">
          <div className="card">
            <h3>📊 Aggregated Player Statistics & Averages</h3>
            <p>Calculates live batting averages, bowling averages, and total stats across all local & recorded matches.</p>
            
            <div className="table-responsive">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Player</th>
                    <th>Team</th>
                    <th>Innings</th>
                    <th>Runs</th>
                    <th>High Score</th>
                    <th>Outs</th>
                    <th>Batting Avg</th>
                    <th>Strike Rate</th>
                    <th>4s / 6s</th>
                    <th>Wickets</th>
                    <th>Economy</th>
                  </tr>
                </thead>
                <tbody>
                  {playerStatsList.length === 0 ? (
                    <tr>
                      <td colSpan={11} style={{ textAlign: "center", padding: "20px" }}>
                        No matches recorded yet. Start a match in the Scorer to generate live stats!
                      </td>
                    </tr>
                  ) : (
                    playerStatsList.map((p, idx) => (
                      <tr key={idx}>
                        <td><strong>{p.name}</strong></td>
                        <td>{p.team}</td>
                        <td>{p.batInnings}</td>
                        <td><strong>{p.runs}</strong></td>
                        <td>{p.highest}</td>
                        <td>{p.outs}</td>
                        <td><strong className="stat-highlight">{p.batAvg}</strong></td>
                        <td>{p.strikeRate}</td>
                        <td>{p.fours} / {p.sixes}</td>
                        <td><strong>{p.wickets}</strong></td>
                        <td>{p.economy}</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* 4. MATCH HISTORY TAB */}
      {activeTab === "history" && (
        <div className="content-grid">
          <div className="card">
            <h3>📜 Recorded Matches & Saved Scorecards</h3>
            {matchHistory.length === 0 ? (
              <p>No past completed matches found. Completed matches will automatically save here.</p>
            ) : (
              <div className="history-list">
                {matchHistory.map((m, idx) => (
                  <div key={idx} className="history-card">
                    <div className="history-header">
                      <strong>{m.teamA} vs {m.teamB}</strong>
                      <span className="date-tag">{m.date}</span>
                    </div>
                    <div className="history-scores">
                      <div>{m.teamA}: <strong>{m.innings1.totalRuns}/{m.innings1.wickets}</strong> ({Math.floor(m.innings1.ballsBowled/6)}.{m.innings1.ballsBowled%6} overs)</div>
                      <div>{m.teamB}: <strong>{m.innings2.totalRuns}/{m.innings2.wickets}</strong> ({Math.floor(m.innings2.ballsBowled/6)}.{m.innings2.ballsBowled%6} overs)</div>
                    </div>
                    <div className="winner-tag">{m.winnerMessage}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

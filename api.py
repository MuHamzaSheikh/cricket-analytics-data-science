from functools import lru_cache
from typing import Any

import numpy as np
import pandas as pd
from fastapi import FastAPI, Query
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

from cricket import CricketAnalyticsEngine


def clean_value(value: Any):
    if isinstance(value, (np.floating, float)):
        if np.isnan(value):
            return None
        return round(float(value), 4)
    if isinstance(value, (np.integer, int)):
        return int(value)
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if pd.isna(value):
        return None
    return value


def records(df: pd.DataFrame, limit: int | None = None):
    if df is None:
        return []
    if limit is not None:
        df = df.head(limit)
    rows = []
    for item in df.to_dict(orient="records"):
        rows.append({key: clean_value(val) for key, val in item.items()})
    return rows


@lru_cache(maxsize=1)
def get_engine():
    return CricketAnalyticsEngine()


app = FastAPI(title="Cricket Analytics API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PredictionRequest(BaseModel):
    format: str
    team_a: str
    team_b: str
    venue_mode: str = "Neutral"
    year: int | None = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.on_event("startup")
def warm_engine():
    get_engine()


@app.get("/meta")
def meta():
    engine = get_engine()
    summary = engine.dataset_summary
    return {
        "formats": summary.formats,
        "total_player_rows": summary.total_player_rows,
        "total_result_rows": summary.total_result_rows,
        "total_players": summary.total_players,
        "total_teams": summary.total_teams,
        "date_range": summary.date_range,
    }


@app.get("/dashboard")
def dashboard():
    engine = get_engine()
    top_teams = engine.team_summary.sort_values("win_rate", ascending=False).head(8)
    top_batters = engine.player_summary.sort_values("runs", ascending=False).head(8)
    top_bowlers = engine.player_summary.sort_values("wickets", ascending=False).head(8)
    batting_velocity = (
        engine.team_summary.groupby("format")["batting_runs_per_over"].mean().reset_index().rename(columns={"batting_runs_per_over": "value"})
    )
    win_rate_by_format = (
        engine.team_summary.groupby("format")["win_rate"].mean().reset_index().rename(columns={"win_rate": "value"})
    )
    return {
        "summary": meta(),
        "top_teams": records(top_teams),
        "top_batters": records(top_batters),
        "top_bowlers": records(top_bowlers),
        "batting_velocity": records(batting_velocity),
        "average_win_rate_by_format": records(win_rate_by_format),
        "prediction_sample": engine.predict_match("ODI", "India", "Australia", "Neutral")
        if "India" in engine.get_teams("ODI") and "Australia" in engine.get_teams("ODI")
        else None,
    }


@app.get("/predict/options")
def predict_options(format: str = Query("ODI")):
    engine = get_engine()
    return {
        "formats": engine.get_formats(),
        "teams": engine.get_teams(format),
        "venue_modes": ["Home", "Away", "Neutral"],
    }


@app.post("/predict")
def predict(payload: PredictionRequest):
    engine = get_engine()
    result = engine.predict_match(
        match_format=payload.format,
        team_a=payload.team_a,
        team_b=payload.team_b,
        venue_mode=payload.venue_mode,
        year=payload.year,
    )
    if result is None:
        return {"error": "Prediction could not be generated for the supplied teams/format."}
    return result


@app.get("/teams")
def teams(
    format: str = Query("All"),
    query: str = Query(""),
):
    engine = get_engine()
    result = engine.search_teams(query=query, match_format=format)
    return {
        "items": records(result, limit=100),
        "teams": engine.get_teams(format if format != "All" else None),
    }


@app.get("/teams/{team_name}")
def team_profile(team_name: str, format: str = Query("All")):
    engine = get_engine()
    report = engine.get_team_profile(team_name, match_format=format)
    if not report:
        return {"error": "Team not found"}
    return {
        "profile": records(report["profile"]),
        "against": records(report["against"], limit=20),
        "home_away": records(report["home_away"], limit=20),
        "by_ground": records(report["by_ground"], limit=20),
        "top_batters": records(report["top_batters"], limit=10),
        "top_bowlers": records(report["top_bowlers"], limit=10),
        "recent": records(report["recent"], limit=15),
        "notes": report["notes"],
    }


@app.get("/players")
def players(
    format: str = Query("All"),
    country: str = Query("All"),
    query: str = Query(""),
):
    engine = get_engine()
    result = engine.search_players(query=query, match_format=format, country=country)
    teams = engine.get_teams(format if format != "All" else None)
    return {
        "items": records(result, limit=200),
        "countries": teams,
    }


@app.get("/players/{player_name}")
def player_profile(player_name: str, format: str = Query("All")):
    engine = get_engine()
    report = engine.get_player_profile(player_name, match_format=format)
    if not report:
        return {"error": "Player not found"}
    return {
        "profile": {key: clean_value(val) for key, val in report["profile"].items()},
        "career_by_format": records(report["career_by_format"]),
        "against": records(report["against"], limit=20),
        "by_ground": records(report["by_ground"], limit=20),
        "by_year": records(report["by_year"], limit=50),
        "recent": records(report["recent"], limit=15),
    }

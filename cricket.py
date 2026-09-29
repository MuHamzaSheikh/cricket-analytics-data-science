import sys
from dataclasses import dataclass
from pathlib import Path
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder

warnings.filterwarnings("ignore")

sys.modules.setdefault("backend", sys.modules[__name__])
sys.modules.setdefault("backend.cricket", sys.modules[__name__])


DATA_DIR = Path(r"c:\Users\HP\Downloads\archive (12)\Cricket statsguru-data")
CACHE_DIR = Path(".cricket_cache")

DATA_SOURCES = {
    "ODI": {
        "player_files": [
            DATA_DIR / "Men ODI Player Innings Stats - 20th Century.csv",
            DATA_DIR / "Men ODI Player Innings Stats - 21st Century.csv",
        ],
        "team_batting_file": DATA_DIR / "Men ODI Team Batting Stats.csv",
        "team_bowling_file": DATA_DIR / "Men ODI Team Bowling Stats.csv",
        "result_files": [
            DATA_DIR / "Men ODI Team Match Results - 20th Century.csv",
            DATA_DIR / "Men ODI Team Match Results - 21st Century.csv",
        ],
    },
    "T20I": {
        "player_files": [
            DATA_DIR / "Men T20I Player Innings Stats - 21st Century.csv",
        ],
        "team_batting_file": DATA_DIR / "Men T20I Team Batting Stats.csv",
        "team_bowling_file": DATA_DIR / "Men T20I Team Bowling Stats.csv",
        "result_files": [
            DATA_DIR / "Men T20I Team Match Results - 21st Century.csv",
        ],
    },
    "Test": {
        "player_files": [
            DATA_DIR / "Men Test Player Innings Stats - 19th Century.csv",
            DATA_DIR / "Men Test Player Innings Stats - 20th Century.csv",
            DATA_DIR / "Men Test Player Innings Stats - 21st Century.csv",
        ],
        "team_batting_file": DATA_DIR / "Men Test Team Batting Stats.csv",
        "team_bowling_file": DATA_DIR / "Men Test Team Bowling Stats.csv",
        "result_files": [
            DATA_DIR / "Men Test Team Match Results - 19th Century.csv",
            DATA_DIR / "Men Test Team Match Results - 20th Century.csv",
            DATA_DIR / "Men Test Team Match Results - 21st Century.csv",
        ],
    },
}


def clean_text(value):
    if pd.isna(value):
        return ""
    return str(value).strip()


def normalize_name(text):
    text = clean_text(text).lower()
    for ch in [".", ",", "-", "_", "'"]:
        text = text.replace(ch, " ")
    return " ".join(text.split())


def to_numeric(series):
    return pd.to_numeric(series, errors="coerce")


def format_dates_safe(series, fmt="%Y-%m-%d"):
    dt_series = pd.to_datetime(series, errors="coerce")
    return dt_series.apply(lambda d: d.strftime(fmt) if pd.notna(d) else "")


def overs_to_balls(overs_value):
    if pd.isna(overs_value):
        return np.nan
    text = str(overs_value).strip()
    if not text or text.lower() == "nan":
        return np.nan
    if "." in text:
        whole, frac = text.split(".", 1)
        try:
            return int(whole) * 6 + int(frac[:1])
        except ValueError:
            return np.nan
    try:
        return int(float(text)) * 6
    except ValueError:
        return np.nan


def balls_to_overs(balls):
    if pd.isna(balls):
        return np.nan
    balls = int(balls)
    return f"{balls // 6}.{balls % 6}"


def parse_opposition(text):
    value = clean_text(text)
    if value.lower().startswith("v "):
        return value[2:].strip()
    return value


def parse_match_opponent(match_text, country):
    parts = [clean_text(part) for part in clean_text(match_text).split(" v ")]
    if len(parts) != 2:
        return ""
    if parts[0] == country:
        return parts[1]
    if parts[1] == country:
        return parts[0]
    return parts[1]


def safe_divide(num, den):
    if den in [0, 0.0] or pd.isna(den):
        return np.nan
    return num / den


def scalar_or_none(value):
    if pd.isna(value):
        return None
    try:
        if isinstance(value, (np.floating, float)):
            return round(float(value), 4)
        if isinstance(value, (np.integer, int)):
            return int(value)
    except Exception:
        return value
    return value


@dataclass
class DatasetSummary:
    formats: list
    total_player_rows: int
    total_result_rows: int
    total_players: int
    total_teams: int
    date_range: str


class CricketAnalyticsEngine:
    def __init__(self):
        self.formats = list(DATA_SOURCES.keys())
        if self._load_cache():
            return
        self._load_all_data()
        self._build_indexes()
        self._train_match_model()
        self._save_cache()

    def _all_source_files(self):
        files = []
        for config in DATA_SOURCES.values():
            files.extend(config["player_files"])
            files.append(config["team_batting_file"])
            files.append(config["team_bowling_file"])
            files.extend(config["result_files"])
        return files

    def _cache_is_valid(self):
        meta_file = CACHE_DIR / "meta.joblib"
        if not meta_file.exists():
            return False
        cache_time = meta_file.stat().st_mtime
        for path in self._all_source_files():
            if path.exists() and path.stat().st_mtime > cache_time:
                return False
        return True

    def _load_cache(self):
        if not self._cache_is_valid():
            return False
        try:
            self.player_innings = pd.read_parquet(CACHE_DIR / "player_innings.parquet")
            self.team_batting = pd.read_parquet(CACHE_DIR / "team_batting.parquet")
            self.team_bowling = pd.read_parquet(CACHE_DIR / "team_bowling.parquet")
            self.team_results = pd.read_parquet(CACHE_DIR / "team_results.parquet")
            self.player_summary = pd.read_parquet(CACHE_DIR / "player_summary.parquet")
            self.team_summary = pd.read_parquet(CACHE_DIR / "team_summary.parquet")
            meta = joblib.load(CACHE_DIR / "meta.joblib")
            self.dataset_summary = meta["dataset_summary"]
            self.available_teams = meta["available_teams"]
            self.available_players = meta["available_players"]
            self.team_strength_lookup = meta["team_strength_lookup"]
            self.model_features = [
                "format_enc",
                "country_enc",
                "opponent_enc",
                "home_away_enc",
                "year",
                "team_win_rate",
                "team_batting_average",
                "team_batting_rpo",
                "team_bowling_average",
                "team_bowling_rpo",
                "team_high_score",
                "team_low_score",
                "opp_win_rate",
                "opp_batting_average",
                "opp_batting_rpo",
                "opp_bowling_average",
                "opp_bowling_rpo",
                "opp_high_score",
                "opp_low_score",
                "head_to_head_win_rate",
            ]
            if (CACHE_DIR / "match_model.joblib").exists():
                self.match_model = joblib.load(CACHE_DIR / "match_model.joblib")
                self.model_format_encoder = joblib.load(CACHE_DIR / "format_encoder.joblib")
                self.model_team_encoder = joblib.load(CACHE_DIR / "team_encoder.joblib")
                self.model_home_encoder = joblib.load(CACHE_DIR / "home_encoder.joblib")
            else:
                self._train_match_model()
                joblib.dump(self.match_model, CACHE_DIR / "match_model.joblib")
                joblib.dump(self.model_format_encoder, CACHE_DIR / "format_encoder.joblib")
                joblib.dump(self.model_team_encoder, CACHE_DIR / "team_encoder.joblib")
                joblib.dump(self.model_home_encoder, CACHE_DIR / "home_encoder.joblib")
            return True
        except Exception:
            return False

    def _save_cache(self):
        try:
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            self.player_innings.to_parquet(CACHE_DIR / "player_innings.parquet", index=False)
            self.team_batting.to_parquet(CACHE_DIR / "team_batting.parquet", index=False)
            self.team_bowling.to_parquet(CACHE_DIR / "team_bowling.parquet", index=False)
            self.team_results.to_parquet(CACHE_DIR / "team_results.parquet", index=False)
            self.player_summary.to_parquet(CACHE_DIR / "player_summary.parquet", index=False)
            self.team_summary.to_parquet(CACHE_DIR / "team_summary.parquet", index=False)
            joblib.dump(
                {
                    "dataset_summary": self.dataset_summary,
                    "available_teams": self.available_teams,
                    "available_players": self.available_players,
                    "team_strength_lookup": self.team_strength_lookup,
                    "model_features": self.model_features,
                },
                CACHE_DIR / "meta.joblib",
            )
            joblib.dump(self.match_model, CACHE_DIR / "match_model.joblib")
            joblib.dump(self.model_format_encoder, CACHE_DIR / "format_encoder.joblib")
            joblib.dump(self.model_team_encoder, CACHE_DIR / "team_encoder.joblib")
            joblib.dump(self.model_home_encoder, CACHE_DIR / "home_encoder.joblib")
        except Exception:
            pass

    def _load_all_data(self):
        player_frames = []
        team_batting_frames = []
        team_bowling_frames = []
        result_frames = []

        for match_format, paths in DATA_SOURCES.items():
            player_frames.append(self._load_player_format(match_format, paths["player_files"]))
            team_batting_frames.append(self._load_team_batting_format(match_format, paths["team_batting_file"]))
            team_bowling_frames.append(self._load_team_bowling_format(match_format, paths["team_bowling_file"]))
            result_frames.append(self._load_results_format(match_format, paths["result_files"]))

        self.player_innings = pd.concat(player_frames, ignore_index=True)
        self.team_batting = pd.concat(team_batting_frames, ignore_index=True)
        self.team_bowling = pd.concat(team_bowling_frames, ignore_index=True)
        self.team_results = pd.concat(result_frames, ignore_index=True)

        player_dates = self.player_innings["date"]
        result_dates = self.team_results["date"]
        all_dates = pd.concat([player_dates.dropna(), result_dates.dropna()], ignore_index=True)
        date_range = "Unknown"
        if not all_dates.empty:
            date_range = f"{all_dates.min().date()} to {all_dates.max().date()}"

        self.dataset_summary = DatasetSummary(
            formats=self.formats,
            total_player_rows=len(self.player_innings),
            total_result_rows=len(self.team_results),
            total_players=self.player_innings["player"].nunique(),
            total_teams=self.team_results["country"].nunique(),
            date_range=date_range,
        )

    def _load_player_format(self, match_format, files):
        frames = []
        for file_path in files:
            df = pd.read_csv(file_path)
            df["format"] = match_format
            frames.append(df)
        df = pd.concat(frames, ignore_index=True)

        rename_map = {
            "Innings Player": "player",
            "Innings Runs Scored": "runs_text",
            "Innings Runs Scored Num": "runs",
            "Innings Minutes Batted": "minutes",
            "Innings Batted Flag": "batted_flag",
            "Innings Not Out Flag": "not_out_flag",
            "Innings Balls Faced": "balls_faced",
            "Innings Boundary Fours": "fours",
            "Innings Boundary Sixes": "sixes",
            "Innings Batting Strike Rate": "batting_strike_rate",
            "Innings Number": "innings_number",
            "Opposition": "opposition",
            "Ground": "ground",
            "Innings Date": "date",
            "Country": "country",
            "50's": "fifty_flag",
            "100's": "hundred_flag",
            "Innings Overs Bowled": "overs_bowled",
            "Innings Bowled Flag": "bowled_flag",
            "Innings Maidens Bowled": "maidens",
            "Innings Runs Conceded": "runs_conceded",
            "Innings Wickets Taken": "wickets",
            "4 Wickets": "four_wicket_flag",
            "5 Wickets": "five_wicket_flag",
            "10 Wickets": "ten_wicket_flag",
            "Innings Economy Rate": "economy_rate",
        }
        df = df.rename(columns=rename_map)

        numeric_cols = [
            "runs",
            "minutes",
            "batted_flag",
            "not_out_flag",
            "balls_faced",
            "fours",
            "sixes",
            "batting_strike_rate",
            "innings_number",
            "fifty_flag",
            "hundred_flag",
            "overs_bowled",
            "bowled_flag",
            "maidens",
            "runs_conceded",
            "wickets",
            "four_wicket_flag",
            "five_wicket_flag",
            "ten_wicket_flag",
            "economy_rate",
        ]
        for col in numeric_cols:
            df[col] = to_numeric(df[col]) if col in df.columns else np.nan

        df["player"] = df["player"].map(clean_text)
        df["country"] = df["country"].map(clean_text)
        df["opposition"] = df["opposition"].map(parse_opposition)
        df["ground"] = df["ground"].map(clean_text)
        df["date"] = pd.to_datetime(df["date"], format="%Y/%m/%d", errors="coerce")
        df["balls_bowled"] = df["overs_bowled"].apply(overs_to_balls)
        df["outs"] = np.where(df["batted_flag"].fillna(0) == 1, 1 - df["not_out_flag"].fillna(0), 0)
        df["batted_flag"] = df["batted_flag"].fillna(0).astype(int)
        df["bowled_flag"] = df["bowled_flag"].fillna(0).astype(int)
        df["not_out_flag"] = df["not_out_flag"].fillna(0).astype(int)
        df["fifty_flag"] = df["fifty_flag"].fillna(0).astype(int)
        df["hundred_flag"] = df["hundred_flag"].fillna(0).astype(int)
        df["four_wicket_flag"] = df["four_wicket_flag"].fillna(0).astype(int)
        df["five_wicket_flag"] = df["five_wicket_flag"].fillna(0).astype(int)
        df["ten_wicket_flag"] = df["ten_wicket_flag"].fillna(0).astype(int)
        df["batting_score"] = df["runs"].fillna(0) + df["fifty_flag"] * 15 + df["hundred_flag"] * 35
        df["bowling_score"] = df["wickets"].fillna(0) * 20 + df["four_wicket_flag"] * 25 + df["five_wicket_flag"] * 35
        return df

    def _load_team_batting_format(self, match_format, file_path):
        df = pd.read_csv(file_path)
        df["format"] = match_format
        df = df.rename(
            columns={
                "Country": "country",
                "Team Matches Played": "matches_played",
                "Matches Won": "matches_won",
                "Matches Lost": "matches_lost",
                "Matches Tied": "matches_tied",
                "Matches With No Result": "matches_no_result",
                "Win/Loss Ratio": "win_loss_ratio",
                "Avg Runs Per Wicket Batting": "batting_average",
                "Avg Runs Per Six Balls Batting": "batting_runs_per_over",
                "Number Of Team Innings Batting": "innings_batted",
                "Highest Team Score Batting": "highest_team_score",
                "Lowest Completed Score Batting": "lowest_completed_score",
            }
        )
        df["country"] = df["country"].map(clean_text)
        for col in df.columns:
            if col not in ["country", "format"]:
                df[col] = to_numeric(df[col])
        return df

    def _load_team_bowling_format(self, match_format, file_path):
        df = pd.read_csv(file_path)
        df["format"] = match_format
        df = df.rename(
            columns={
                "Country": "country",
                "Avg Runs Per Wicket Bowling": "bowling_average",
                "Avg Runs Per Six Balls Bowling": "bowling_runs_per_over",
                "Number Of Team Innings Bowling": "innings_bowled",
                "Highest Team Score Bowling": "highest_score_conceded",
                "Lowest Completed Score Bowling": "lowest_completed_score_conceded",
            }
        )
        df["country"] = df["country"].map(clean_text)
        for col in df.columns:
            if col not in ["country", "format"]:
                df[col] = to_numeric(df[col])
        return df

    def _load_results_format(self, match_format, files):
        frames = []
        for file_path in files:
            df = pd.read_csv(file_path)
            df["format"] = match_format
            frames.append(df)
        df = pd.concat(frames, ignore_index=True)
        df = df.rename(
            columns={
                "Result": "result",
                "Margin": "margin",
                "Match": "match",
                "Home/Away": "home_away",
                "Ground": "ground",
                "Match Date": "date",
                "Match Month": "month",
                "Match Year": "year",
                "Match Period": "period",
                "Matches": "matches",
                "Country": "country",
            }
        )
        df["country"] = df["country"].map(clean_text)
        df["ground"] = df["ground"].map(clean_text)
        df["match"] = df["match"].map(clean_text)
        df["home_away"] = df["home_away"].map(clean_text)
        df["result"] = df["result"].map(clean_text)
        df["date"] = pd.to_datetime(df["date"], format="%Y/%m/%d", errors="coerce")
        df["opponent"] = df.apply(lambda row: parse_match_opponent(row["match"], row["country"]), axis=1)
        df["won_flag"] = (df["result"] == "Won").astype(int)
        df["lost_flag"] = (df["result"] == "Lost").astype(int)
        df["tied_flag"] = (df["result"] == "Tied").astype(int)
        df["no_result_flag"] = df["result"].isin(["No Result", "Abandoned", "Drawn"]).astype(int)
        return df

    def _build_indexes(self):
        self.available_teams = sorted(self.team_results["country"].dropna().unique().tolist())
        self.available_players = sorted(self.player_innings["player"].dropna().unique().tolist())
        self.player_summary = self._build_player_summary()
        self.team_summary = self._build_team_summary()
        self.team_strength_lookup = self.team_summary.set_index(["format", "country"]).to_dict("index")

    def _build_player_summary(self):
        grouped = (
            self.player_innings.groupby(["format", "country", "player"], dropna=False)
            .agg(
                batting_innings=("batted_flag", "sum"),
                runs=("runs", "sum"),
                outs=("outs", "sum"),
                balls_faced=("balls_faced", "sum"),
                fours=("fours", "sum"),
                sixes=("sixes", "sum"),
                fifties=("fifty_flag", "sum"),
                hundreds=("hundred_flag", "sum"),
                highest_score=("runs", "max"),
                bowling_innings=("bowled_flag", "sum"),
                balls_bowled=("balls_bowled", "sum"),
                maidens=("maidens", "sum"),
                runs_conceded=("runs_conceded", "sum"),
                wickets=("wickets", "sum"),
                four_wicket_hauls=("four_wicket_flag", "sum"),
                five_wicket_hauls=("five_wicket_flag", "sum"),
                first_match=("date", "min"),
                last_match=("date", "max"),
            )
            .reset_index()
        )
        grouped["batting_average"] = grouped.apply(lambda row: safe_divide(row["runs"], row["outs"]), axis=1)
        grouped["strike_rate"] = grouped.apply(lambda row: safe_divide(row["runs"] * 100, row["balls_faced"]), axis=1)
        grouped["bowling_average"] = grouped.apply(lambda row: safe_divide(row["runs_conceded"], row["wickets"]), axis=1)
        grouped["economy_rate"] = grouped.apply(lambda row: safe_divide(row["runs_conceded"] * 6, row["balls_bowled"]), axis=1)
        grouped["bowling_strike_rate"] = grouped.apply(lambda row: safe_divide(row["balls_bowled"], row["wickets"]), axis=1)
        grouped["boundary_runs"] = grouped["fours"].fillna(0) * 4 + grouped["sixes"].fillna(0) * 6
        grouped["boundary_percent"] = grouped.apply(lambda row: safe_divide(row["boundary_runs"] * 100, row["runs"]), axis=1)
        grouped["batting_impact"] = (
            grouped["runs"].fillna(0)
            + grouped["hundreds"].fillna(0) * 50
            + grouped["fifties"].fillna(0) * 20
        )
        grouped["bowling_impact"] = (
            grouped["wickets"].fillna(0) * 25
            + grouped["five_wicket_hauls"].fillna(0) * 40
            + grouped["four_wicket_hauls"].fillna(0) * 20
        )
        grouped["all_round_impact"] = grouped["batting_impact"] + grouped["bowling_impact"]
        grouped["role"] = grouped.apply(self._infer_role, axis=1)
        return grouped.sort_values(["format", "all_round_impact"], ascending=[True, False])

    def _infer_role(self, row):
        batting = row["batting_innings"] > 0 and row["runs"] >= 200
        bowling = row["bowling_innings"] > 0 and row["wickets"] >= 10
        if batting and bowling:
            return "All-Rounder"
        if bowling:
            return "Bowler"
        if batting:
            return "Batter"
        return "Utility"

    def _build_team_summary(self):
        merged = self.team_batting.merge(self.team_bowling, on=["format", "country"], how="outer")
        results = (
            self.team_results.groupby(["format", "country"], dropna=False)
            .agg(
                matches_from_results=("matches", "sum"),
                wins=("won_flag", "sum"),
                losses=("lost_flag", "sum"),
                ties=("tied_flag", "sum"),
                no_results=("no_result_flag", "sum"),
                first_match=("date", "min"),
                last_match=("date", "max"),
            )
            .reset_index()
        )
        merged = merged.merge(results, on=["format", "country"], how="left")
        merged["matches_played"] = merged["matches_played"].fillna(merged["matches_from_results"])
        merged["win_rate"] = merged.apply(lambda row: safe_divide(row["wins"] * 100, row["matches_played"]), axis=1)
        merged["loss_rate"] = merged.apply(lambda row: safe_divide(row["losses"] * 100, row["matches_played"]), axis=1)
        return merged.sort_values(["format", "win_rate"], ascending=[True, False])

    def _head_to_head_rate(self, match_format, team_name, opponent):
        subset = self.team_results[
            (self.team_results["format"] == match_format)
            & (self.team_results["country"] == team_name)
            & (self.team_results["opponent"] == opponent)
        ]
        if subset.empty:
            return 50.0
        return float(subset["won_flag"].mean() * 100)

    def _train_match_model(self):
        model_df = self.team_results.copy()
        team_stats = self.team_summary.copy()
        own_stats = team_stats.rename(
            columns={
                "country": "team_name",
                "matches_played": "team_matches_played",
                "wins": "team_wins",
                "losses": "team_losses",
                "win_rate": "team_win_rate",
                "batting_average": "team_batting_average",
                "batting_runs_per_over": "team_batting_rpo",
                "bowling_average": "team_bowling_average",
                "bowling_runs_per_over": "team_bowling_rpo",
                "highest_team_score": "team_high_score",
                "lowest_completed_score": "team_low_score",
            }
        )
        opp_stats = team_stats.rename(
            columns={
                "country": "opponent",
                "matches_played": "opp_matches_played",
                "wins": "opp_wins",
                "losses": "opp_losses",
                "win_rate": "opp_win_rate",
                "batting_average": "opp_batting_average",
                "batting_runs_per_over": "opp_batting_rpo",
                "bowling_average": "opp_bowling_average",
                "bowling_runs_per_over": "opp_bowling_rpo",
                "highest_team_score": "opp_high_score",
                "lowest_completed_score": "opp_low_score",
            }
        )
        model_df = model_df.merge(own_stats, left_on=["format", "country"], right_on=["format", "team_name"], how="left")
        model_df = model_df.merge(opp_stats, on=["format", "opponent"], how="left")
        model_df["year"] = model_df["date"].dt.year.fillna(0)
        h2h = (
            self.team_results.groupby(["format", "country", "opponent"])["won_flag"]
            .mean()
            .reset_index()
            .rename(columns={"won_flag": "head_to_head_win_rate"})
        )
        h2h["head_to_head_win_rate"] = h2h["head_to_head_win_rate"] * 100
        model_df = model_df.merge(h2h, on=["format", "country", "opponent"], how="left")
        model_df["head_to_head_win_rate"] = model_df["head_to_head_win_rate"].fillna(50.0)

        self.model_format_encoder = LabelEncoder()
        self.model_team_encoder = LabelEncoder()
        self.model_home_encoder = LabelEncoder()
        self.model_format_encoder.fit(model_df["format"].astype(str))
        self.model_team_encoder.fit(
            pd.unique(pd.concat([model_df["country"].astype(str), model_df["opponent"].astype(str)], ignore_index=True))
        )
        self.model_home_encoder.fit(model_df["home_away"].astype(str))

        model_df["format_enc"] = self.model_format_encoder.transform(model_df["format"].astype(str))
        model_df["country_enc"] = self.model_team_encoder.transform(model_df["country"].astype(str))
        model_df["opponent_enc"] = self.model_team_encoder.transform(model_df["opponent"].astype(str))
        model_df["home_away_enc"] = self.model_home_encoder.transform(model_df["home_away"].astype(str))

        self.model_features = [
            "format_enc",
            "country_enc",
            "opponent_enc",
            "home_away_enc",
            "year",
            "team_win_rate",
            "team_batting_average",
            "team_batting_rpo",
            "team_bowling_average",
            "team_bowling_rpo",
            "team_high_score",
            "team_low_score",
            "opp_win_rate",
            "opp_batting_average",
            "opp_batting_rpo",
            "opp_bowling_average",
            "opp_bowling_rpo",
            "opp_high_score",
            "opp_low_score",
            "head_to_head_win_rate",
        ]
        X = model_df[self.model_features].fillna(0)
        y = model_df["won_flag"].fillna(0).astype(int)
        self.match_model = RandomForestClassifier(n_estimators=220, max_depth=14, random_state=42, n_jobs=-1)
        self.match_model.fit(X, y)

    def predict_match(self, match_format, team_a, team_b, venue_mode="Neutral", year=None):
        own_key = (match_format, team_a)
        opp_key = (match_format, team_b)
        own_stats = self.team_strength_lookup.get(own_key)
        opp_stats = self.team_strength_lookup.get(opp_key)
        if own_stats is None or opp_stats is None:
            return None

        if team_a not in self.model_team_encoder.classes_ or team_b not in self.model_team_encoder.classes_:
            return None

        normalized_mode = venue_mode.title()
        if normalized_mode not in self.model_home_encoder.classes_:
            normalized_mode = "Home" if "Home" in self.model_home_encoder.classes_ else self.model_home_encoder.classes_[0]

        row = pd.DataFrame(
            [
                {
                    "format_enc": self.model_format_encoder.transform([match_format])[0],
                    "country_enc": self.model_team_encoder.transform([team_a])[0],
                    "opponent_enc": self.model_team_encoder.transform([team_b])[0],
                    "home_away_enc": self.model_home_encoder.transform([normalized_mode])[0],
                    "year": year or pd.Timestamp.now().year,
                    "team_win_rate": own_stats.get("win_rate", 50.0),
                    "team_batting_average": own_stats.get("batting_average", 0.0),
                    "team_batting_rpo": own_stats.get("batting_runs_per_over", 0.0),
                    "team_bowling_average": own_stats.get("bowling_average", 0.0),
                    "team_bowling_rpo": own_stats.get("bowling_runs_per_over", 0.0),
                    "team_high_score": own_stats.get("highest_team_score", 0.0),
                    "team_low_score": own_stats.get("lowest_completed_score", 0.0),
                    "opp_win_rate": opp_stats.get("win_rate", 50.0),
                    "opp_batting_average": opp_stats.get("batting_average", 0.0),
                    "opp_batting_rpo": opp_stats.get("batting_runs_per_over", 0.0),
                    "opp_bowling_average": opp_stats.get("bowling_average", 0.0),
                    "opp_bowling_rpo": opp_stats.get("bowling_runs_per_over", 0.0),
                    "opp_high_score": opp_stats.get("highest_team_score", 0.0),
                    "opp_low_score": opp_stats.get("lowest_completed_score", 0.0),
                    "head_to_head_win_rate": self._head_to_head_rate(match_format, team_a, team_b),
                }
            ]
        )
        probability = float(self.match_model.predict_proba(row[self.model_features])[0][1])
        winner = team_a if probability >= 0.5 else team_b
        loser = team_b if winner == team_a else team_a
        return {
            "format": match_format,
            "team_a": team_a,
            "team_b": team_b,
            "venue_mode": normalized_mode,
            "winner": winner,
            "loser": loser,
            "team_a_win_probability": round(probability * 100, 2),
            "team_b_win_probability": round((1 - probability) * 100, 2),
            "head_to_head_team_a": round(self._head_to_head_rate(match_format, team_a, team_b), 2),
            "team_a_strength": {
                "win_rate": scalar_or_none(own_stats.get("win_rate")),
                "batting_average": scalar_or_none(own_stats.get("batting_average")),
                "batting_runs_per_over": scalar_or_none(own_stats.get("batting_runs_per_over")),
                "bowling_average": scalar_or_none(own_stats.get("bowling_average")),
                "bowling_runs_per_over": scalar_or_none(own_stats.get("bowling_runs_per_over")),
            },
            "team_b_strength": {
                "win_rate": scalar_or_none(opp_stats.get("win_rate")),
                "batting_average": scalar_or_none(opp_stats.get("batting_average")),
                "batting_runs_per_over": scalar_or_none(opp_stats.get("batting_runs_per_over")),
                "bowling_average": scalar_or_none(opp_stats.get("bowling_average")),
                "bowling_runs_per_over": scalar_or_none(opp_stats.get("bowling_runs_per_over")),
            },
        }

    def get_formats(self):
        return self.formats

    def get_teams(self, match_format=None):
        df = self.team_summary
        if match_format and match_format != "All":
            df = df[df["format"] == match_format]
        return sorted(df["country"].dropna().unique().tolist())

    def search_players(self, query="", match_format="All", country="All"):
        df = self.player_summary.copy()
        if match_format != "All":
            df = df[df["format"] == match_format]
        if country != "All":
            df = df[df["country"] == country]
        query = normalize_name(query)
        if query:
            tokens = [token for token in query.split() if token]
            player_norm = df["player"].map(normalize_name)
            country_norm = df["country"].map(normalize_name)
            mask = player_norm.str.contains(query, na=False) | country_norm.str.contains(query, na=False)
            if tokens:
                token_mask = False
                for token in tokens:
                    token_mask = token_mask | player_norm.str.contains(token, na=False) | country_norm.str.contains(token, na=False)
                mask = mask | token_mask
            df = df[mask]
        return df.sort_values(["all_round_impact", "runs", "wickets"], ascending=[False, False, False]).head(200)

    def search_teams(self, query="", match_format="All"):
        df = self.team_summary.copy()
        if match_format != "All":
            df = df[df["format"] == match_format]
        query = clean_text(query).lower()
        if query:
            df = df[df["country"].str.lower().str.contains(query, na=False)]
        return df.sort_values(["win_rate", "matches_played"], ascending=[False, False]).head(100)

    def get_player_profile(self, player_name, match_format="All"):
        summary = self.player_summary[self.player_summary["player"] == player_name].copy()
        if match_format != "All":
            summary = summary[summary["format"] == match_format]
        if summary.empty:
            return None

        innings = self.player_innings[self.player_innings["player"] == player_name].copy()
        if match_format != "All":
            innings = innings[innings["format"] == match_format]

        profile = summary.sort_values("all_round_impact", ascending=False).iloc[0].to_dict()

        against = (
            innings.groupby(["format", "country", "opposition"], dropna=False)
            .agg(
                innings=("batted_flag", "sum"),
                runs=("runs", "sum"),
                outs=("outs", "sum"),
                balls=("balls_faced", "sum"),
                wickets=("wickets", "sum"),
                runs_conceded=("runs_conceded", "sum"),
                bowling_balls=("balls_bowled", "sum"),
                fifties=("fifty_flag", "sum"),
                hundreds=("hundred_flag", "sum"),
            )
            .reset_index()
        )
        against["batting_average"] = against.apply(lambda row: safe_divide(row["runs"], row["outs"]), axis=1)
        against["strike_rate"] = against.apply(lambda row: safe_divide(row["runs"] * 100, row["balls"]), axis=1)
        against["bowling_average"] = against.apply(lambda row: safe_divide(row["runs_conceded"], row["wickets"]), axis=1)
        against["economy_rate"] = against.apply(lambda row: safe_divide(row["runs_conceded"] * 6, row["bowling_balls"]), axis=1)
        against = against.sort_values(["innings", "runs", "wickets"], ascending=[False, False, False])

        by_ground = (
            innings.groupby(["format", "ground"], dropna=False)
            .agg(
                innings=("batted_flag", "sum"),
                runs=("runs", "sum"),
                wickets=("wickets", "sum"),
            )
            .reset_index()
            .sort_values(["innings", "runs"], ascending=[False, False])
        )

        by_year = (
            innings.assign(year=innings["date"].dt.year)
            .groupby(["format", "year"], dropna=False)
            .agg(
                innings=("batted_flag", "sum"),
                runs=("runs", "sum"),
                wickets=("wickets", "sum"),
                hundreds=("hundred_flag", "sum"),
                five_wicket_hauls=("five_wicket_flag", "sum"),
            )
            .reset_index()
            .sort_values(["format", "year"])
        )

        recent = innings.sort_values("date", ascending=False).head(15).copy()
        recent["date"] = format_dates_safe(recent["date"])

        return {
            "profile": profile,
            "career_by_format": summary.sort_values("format"),
            "against": against,
            "by_ground": by_ground,
            "by_year": by_year,
            "recent": recent[
                [
                    "format",
                    "date",
                    "country",
                    "opposition",
                    "ground",
                    "runs",
                    "balls_faced",
                    "batting_strike_rate",
                    "wickets",
                    "runs_conceded",
                    "economy_rate",
                ]
            ],
        }

    def get_team_profile(self, team_name, match_format="All"):
        summary = self.team_summary[self.team_summary["country"] == team_name].copy()
        if match_format != "All":
            summary = summary[summary["format"] == match_format]
        if summary.empty:
            return None

        results = self.team_results[self.team_results["country"] == team_name].copy()
        if match_format != "All":
            results = results[results["format"] == match_format]

        top_players = self.player_summary[self.player_summary["country"] == team_name].copy()
        if match_format != "All":
            top_players = top_players[top_players["format"] == match_format]

        against = (
            results.groupby(["format", "opponent"], dropna=False)
            .agg(matches=("matches", "sum"), wins=("won_flag", "sum"), losses=("lost_flag", "sum"), ties=("tied_flag", "sum"))
            .reset_index()
        )
        against["win_rate"] = against.apply(lambda row: safe_divide(row["wins"] * 100, row["matches"]), axis=1)
        against = against.sort_values(["matches", "win_rate"], ascending=[False, False])

        home_away = (
            results.groupby(["format", "home_away"], dropna=False)
            .agg(matches=("matches", "sum"), wins=("won_flag", "sum"), losses=("lost_flag", "sum"))
            .reset_index()
        )
        home_away["win_rate"] = home_away.apply(lambda row: safe_divide(row["wins"] * 100, row["matches"]), axis=1)

        by_ground = (
            results.groupby(["format", "ground"], dropna=False)
            .agg(matches=("matches", "sum"), wins=("won_flag", "sum"), losses=("lost_flag", "sum"))
            .reset_index()
        )
        by_ground["win_rate"] = by_ground.apply(lambda row: safe_divide(row["wins"] * 100, row["matches"]), axis=1)
        by_ground = by_ground.sort_values(["matches", "win_rate"], ascending=[False, False])

        recent = results.sort_values("date", ascending=False).head(15).copy()
        recent["date"] = format_dates_safe(recent["date"])

        return {
            "profile": summary.sort_values("format"),
            "against": against,
            "home_away": home_away,
            "by_ground": by_ground,
            "top_batters": top_players.sort_values(["runs", "batting_average"], ascending=[False, False]).head(10),
            "top_bowlers": top_players.sort_values(["wickets", "bowling_average"], ascending=[False, True]).head(10),
            "recent": recent[["format", "date", "opponent", "result", "margin", "home_away", "ground"]],
            "notes": [
                "This dataset includes team results, team batting summary, team bowling summary, and player innings records.",
                "Toss-based analysis is not available in these Statsguru files because toss fields are not present.",
            ],
        }


if __name__ == "__main__":
    engine = CricketAnalyticsEngine()
    print("Cricket Analytics Engine Ready")
    print(f"Formats: {', '.join(engine.dataset_summary.formats)}")
    print(f"Player innings rows: {engine.dataset_summary.total_player_rows}")
    print(f"Team result rows: {engine.dataset_summary.total_result_rows}")
    print(f"Players: {engine.dataset_summary.total_players}")
    print(f"Teams: {engine.dataset_summary.total_teams}")
    print(f"Date range: {engine.dataset_summary.date_range}")

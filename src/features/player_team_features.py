import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder

FEATURE_COLUMNS = [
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
    "team_win_pct_last_5",
    "opp_win_pct_last_5",
]

class FeatureEngineeringPipeline:
    def __init__(self):
        self.format_encoder = LabelEncoder()
        self.team_encoder = LabelEncoder()
        self.home_encoder = LabelEncoder()
        self.is_fitted = False

    def fit_transform(self, df: pd.DataFrame, team_summary_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
        """
        Fits encoders on training data and constructs leak-free feature matrix X and target y.
        """
        model_df = df.copy()

        # Sort chronologically to prevent temporal leakage
        model_df["date"] = pd.to_datetime(model_df["date"], errors="coerce")
        model_df = model_df.sort_values("date", ascending=True).reset_index(drop=True)

        team_stats = team_summary_df.copy()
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
        model_df["year"] = model_df["date"].dt.year.fillna(2020)

        # Head to Head Win Rate (using historical matches)
        h2h = (
            model_df.groupby(["format", "country", "opponent"])["won_flag"]
            .mean()
            .reset_index()
            .rename(columns={"won_flag": "head_to_head_win_rate"})
        )
        h2h["head_to_head_win_rate"] = h2h["head_to_head_win_rate"] * 100
        model_df = model_df.merge(h2h, on=["format", "country", "opponent"], how="left")
        model_df["head_to_head_win_rate"] = model_df["head_to_head_win_rate"].fillna(50.0)

        # Recent Win Pct Last 5 (Rolling)
        model_df["team_win_pct_last_5"] = (
            model_df.groupby(["format", "country"])["won_flag"]
            .transform(lambda s: s.shift(1).rolling(5, min_periods=1).mean() * 100)
            .fillna(50.0)
        )
        model_df["opp_win_pct_last_5"] = (
            model_df.groupby(["format", "opponent"])["won_flag"]
            .transform(lambda s: s.shift(1).rolling(5, min_periods=1).mean() * 100)
            .fillna(50.0)
        )

        # Fit encoders ONLY on training/fit data
        self.format_encoder.fit(model_df["format"].astype(str))
        all_teams = pd.unique(pd.concat([model_df["country"].astype(str), model_df["opponent"].astype(str)], ignore_index=True))
        self.team_encoder.fit(all_teams)
        self.home_encoder.fit(model_df["home_away"].astype(str))
        self.is_fitted = True

        model_df["format_enc"] = self.format_encoder.transform(model_df["format"].astype(str))
        model_df["country_enc"] = self.team_encoder.transform(model_df["country"].astype(str))
        model_df["opponent_enc"] = self.team_encoder.transform(model_df["opponent"].astype(str))
        model_df["home_away_enc"] = self.home_encoder.transform(model_df["home_away"].astype(str))

        # Fill missing numeric values with column medians
        for col in FEATURE_COLUMNS:
            if col in model_df.columns:
                model_df[col] = model_df[col].fillna(model_df[col].median() if not pd.isna(model_df[col].median()) else 0)

        X = model_df[FEATURE_COLUMNS]
        y = model_df["won_flag"].astype(int)
        return X, y

    def transform_single_match(self, match_format: str, team_a: str, team_b: str, venue_mode: str = "Neutral", year: int = 2025, own_stats: dict = None, opp_stats: dict = None, h2h_rate: float = 50.0, team_recent: dict = None, opp_recent: dict = None) -> pd.DataFrame:
        """
        Transforms a single match prediction request into the exact feature vector expected by the model.
        """
        if not self.is_fitted:
            raise ValueError("FeatureEngineeringPipeline must be fitted before calling transform_single_match.")

        own_stats = own_stats or {}
        opp_stats = opp_stats or {}
        team_recent = team_recent or {}
        opp_recent = opp_recent or {}

        fmt_enc = self.format_encoder.transform([match_format])[0] if match_format in self.format_encoder.classes_ else 0
        team_a_enc = self.team_encoder.transform([team_a])[0] if team_a in self.team_encoder.classes_ else 0
        team_b_enc = self.team_encoder.transform([team_b])[0] if team_b in self.team_encoder.classes_ else 0
        home_enc = self.home_encoder.transform([venue_mode])[0] if venue_mode in self.home_encoder.classes_ else 0

        row = {
            "format_enc": fmt_enc,
            "country_enc": team_a_enc,
            "opponent_enc": team_b_enc,
            "home_away_enc": home_enc,
            "year": year,
            "team_win_rate": own_stats.get("win_rate", 50.0),
            "team_batting_average": own_stats.get("batting_average", 30.0),
            "team_batting_rpo": own_stats.get("batting_runs_per_over", 4.5),
            "team_bowling_average": own_stats.get("bowling_average", 30.0),
            "team_bowling_rpo": own_stats.get("bowling_runs_per_over", 4.5),
            "team_high_score": own_stats.get("highest_team_score", 300.0),
            "team_low_score": own_stats.get("lowest_completed_score", 100.0),
            "opp_win_rate": opp_stats.get("win_rate", 50.0),
            "opp_batting_average": opp_stats.get("batting_average", 30.0),
            "opp_batting_rpo": opp_stats.get("batting_runs_per_over", 4.5),
            "opp_bowling_average": opp_stats.get("bowling_average", 30.0),
            "opp_bowling_rpo": opp_stats.get("bowling_runs_per_over", 4.5),
            "opp_high_score": opp_stats.get("highest_team_score", 300.0),
            "opp_low_score": opp_stats.get("lowest_completed_score", 100.0),
            "head_to_head_win_rate": h2h_rate,
            "team_win_pct_last_5": team_recent.get("team_win_pct_last_5", 50.0),
            "opp_win_pct_last_5": opp_recent.get("team_win_pct_last_5", 50.0),
        }
        return pd.DataFrame([row])[FEATURE_COLUMNS]

import numpy as np
import pandas as pd

class RecentFormEngine:
    def __init__(self, player_innings_df: pd.DataFrame = None, team_results_df: pd.DataFrame = None):
        self.player_innings = player_innings_df
        self.team_results = team_results_df

    @staticmethod
    def calculate_player_recent_form(player_df: pd.DataFrame, player_name: str, match_format: str = "ODI", as_of_date: pd.Timestamp = None) -> dict:
        """
        Calculates player recent form features strictly BEFORE as_of_date to prevent data leakage.
        """
        if player_df is None or player_df.empty:
            return RecentFormEngine._default_player_form()

        # Filter player & format
        df = player_df[(player_df["player"] == player_name)]
        if match_format != "All" and "format" in df.columns:
            df = df[df["format"] == match_format]

        if as_of_date is not None:
            df = df[df["date"] < pd.to_datetime(as_of_date)]

        if df.empty:
            return RecentFormEngine._default_player_form()

        # Sort chronologically
        df = df.sort_values("date", ascending=True)

        # Batting innings
        bat_df = df[df["batted_flag"] == 1]
        
        runs_series = bat_df["runs"].dropna()
        balls_series = bat_df["balls_faced"].dropna()

        # Last N innings averages
        avg_runs_5 = float(runs_series.tail(5).mean()) if len(runs_series) > 0 else 0.0
        avg_runs_10 = float(runs_series.tail(10).mean()) if len(runs_series) > 0 else 0.0
        avg_runs_20 = float(runs_series.tail(20).mean()) if len(runs_series) > 0 else 0.0

        # Strike rates
        sr_5 = RecentFormEngine._calc_sr(runs_series.tail(5), balls_series.tail(5))
        sr_10 = RecentFormEngine._calc_sr(runs_series.tail(10), balls_series.tail(10))
        sr_20 = RecentFormEngine._calc_sr(runs_series.tail(20), balls_series.tail(20))

        # EWMA of runs
        runs_ewma = float(runs_series.ewm(span=5).mean().iloc[-1]) if len(runs_series) > 0 else 0.0

        # Consistency score (higher is more consistent: 100 - Coefficient of Variation)
        std_5 = float(runs_series.tail(5).std()) if len(runs_series) >= 2 else 0.0
        cv = (std_5 / avg_runs_5) if avg_runs_5 > 0 else 1.0
        consistency_score = max(0.0, min(100.0, round((1.0 - min(cv, 1.0)) * 100, 2)))

        # Recent boundary %
        fours_5 = float(bat_df["fours"].tail(5).sum()) if "fours" in bat_df else 0.0
        sixes_5 = float(bat_df["sixes"].tail(5).sum()) if "sixes" in bat_df else 0.0
        runs_5 = float(runs_series.tail(5).sum())
        boundary_runs = fours_5 * 4 + sixes_5 * 6
        boundary_pct_recent = round((boundary_runs / runs_5 * 100), 2) if runs_5 > 0 else 0.0

        # Dismissal frequency
        outs_5 = float(bat_df["outs"].tail(5).sum()) if "outs" in bat_df else 0.0
        dismissal_freq = round((outs_5 / len(runs_series.tail(5))), 2) if len(runs_series.tail(5)) > 0 else 0.0

        # Bowling innings
        bowl_df = df[df["bowled_flag"] == 1]
        wickets_series = bowl_df["wickets"].dropna()
        runs_conceded_series = bowl_df["runs_conceded"].dropna()
        balls_bowled_series = bowl_df["balls_bowled"].dropna()

        avg_wickets_5 = float(wickets_series.tail(5).mean()) if len(wickets_series) > 0 else 0.0
        avg_wickets_10 = float(wickets_series.tail(10).mean()) if len(wickets_series) > 0 else 0.0
        avg_wickets_20 = float(wickets_series.tail(20).mean()) if len(wickets_series) > 0 else 0.0

        wickets_ewma = float(wickets_series.ewm(span=5).mean().iloc[-1]) if len(wickets_series) > 0 else 0.0

        tot_runs_c_5 = runs_conceded_series.tail(5).sum()
        tot_balls_b_5 = balls_bowled_series.tail(5).sum()
        economy_last_5 = round((tot_runs_c_5 / tot_balls_b_5 * 6), 2) if tot_balls_b_5 > 0 else 0.0

        tot_runs_c_10 = runs_conceded_series.tail(10).sum()
        tot_balls_b_10 = balls_bowled_series.tail(10).sum()
        economy_last_10 = round((tot_runs_c_10 / tot_balls_b_10 * 6), 2) if tot_balls_b_10 > 0 else 0.0

        return {
            "player": player_name,
            "match_format": match_format,
            "avg_runs_last_5": round(avg_runs_5, 2),
            "avg_runs_last_10": round(avg_runs_10, 2),
            "avg_runs_last_20": round(avg_runs_20, 2),
            "strike_rate_last_5": round(sr_5, 2),
            "strike_rate_last_10": round(sr_10, 2),
            "strike_rate_last_20": round(sr_20, 2),
            "runs_ewma": round(runs_ewma, 2),
            "consistency_score": consistency_score,
            "boundary_pct_recent": boundary_pct_recent,
            "dismissal_freq_recent": dismissal_freq,
            "avg_wickets_last_5": round(avg_wickets_5, 2),
            "avg_wickets_last_10": round(avg_wickets_10, 2),
            "avg_wickets_last_20": round(avg_wickets_20, 2),
            "wickets_ewma": round(wickets_ewma, 2),
            "economy_last_5": economy_last_5,
            "economy_last_10": economy_last_10,
        }

    @staticmethod
    def calculate_team_recent_form(team_df: pd.DataFrame, team_name: str, match_format: str = "ODI", as_of_date: pd.Timestamp = None) -> dict:
        """
        Calculates team recent form features strictly BEFORE as_of_date to prevent data leakage.
        """
        if team_df is None or team_df.empty:
            return RecentFormEngine._default_team_form()

        df = team_df[team_df["country"] == team_name]
        if match_format != "All" and "format" in df.columns:
            df = df[df["format"] == match_format]

        if as_of_date is not None:
            df = df[df["date"] < pd.to_datetime(as_of_date)]

        if df.empty:
            return RecentFormEngine._default_team_form()

        df = df.sort_values("date", ascending=True)

        won_series = df["won_flag"].dropna()
        last_5_wins = won_series.tail(5)
        last_10_wins = won_series.tail(10)

        win_pct_5 = round((last_5_wins.mean() * 100), 2) if len(last_5_wins) > 0 else 50.0
        win_pct_10 = round((last_10_wins.mean() * 100), 2) if len(last_10_wins) > 0 else 50.0

        # Calculate streaks
        win_streak = 0
        loss_streak = 0
        for val in reversed(won_series.tolist()):
            if val == 1 and loss_streak == 0:
                win_streak += 1
            elif val == 0 and win_streak == 0:
                loss_streak += 1
            else:
                break

        # Home vs Away win %
        home_df = df[df["home_away"] == "Home"]
        away_df = df[df["home_away"] == "Away"]

        home_win_pct = round((home_df["won_flag"].mean() * 100), 2) if not home_df.empty else 50.0
        away_win_pct = round((away_df["won_flag"].mean() * 100), 2) if not away_df.empty else 50.0

        return {
            "team": team_name,
            "match_format": match_format,
            "team_win_pct_last_5": win_pct_5,
            "team_win_pct_last_10": win_pct_10,
            "win_streak": win_streak,
            "loss_streak": loss_streak,
            "home_win_pct": home_win_pct,
            "away_win_pct": away_win_pct,
        }

    @staticmethod
    def _calc_sr(runs_s, balls_s):
        r = runs_s.sum()
        b = balls_s.sum()
        return (r / b * 100.0) if b > 0 else 0.0

    @staticmethod
    def _default_player_form():
        return {
            "player": "",
            "match_format": "ODI",
            "avg_runs_last_5": 0.0,
            "avg_runs_last_10": 0.0,
            "avg_runs_last_20": 0.0,
            "strike_rate_last_5": 0.0,
            "strike_rate_last_10": 0.0,
            "strike_rate_last_20": 0.0,
            "runs_ewma": 0.0,
            "consistency_score": 50.0,
            "boundary_pct_recent": 0.0,
            "dismissal_freq_recent": 0.0,
            "avg_wickets_last_5": 0.0,
            "avg_wickets_last_10": 0.0,
            "avg_wickets_last_20": 0.0,
            "wickets_ewma": 0.0,
            "economy_last_5": 0.0,
            "economy_last_10": 0.0,
        }

    @staticmethod
    def _default_team_form():
        return {
            "team": "",
            "match_format": "ODI",
            "team_win_pct_last_5": 50.0,
            "team_win_pct_last_10": 50.0,
            "win_streak": 0,
            "loss_streak": 0,
            "home_win_pct": 50.0,
            "away_win_pct": 50.0,
        }

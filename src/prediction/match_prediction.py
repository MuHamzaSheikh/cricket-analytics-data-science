import pandas as pd
import numpy as np

class LiveMatchPredictor:
    """
    Live match in-game win probability calculator based on current match state.
    """
    @staticmethod
    def predict_live_win_probability(
        total_overs: int,
        target_runs: int,
        current_runs: int,
        wickets_lost: int,
        balls_bowled: int,
        recent_runs_last_30_balls: int = 0
    ) -> dict:
        total_balls = total_overs * 6
        balls_remaining = max(0, total_balls - balls_bowled)
        runs_required = max(0, target_runs - current_runs)
        wickets_remaining = max(0, 10 - wickets_lost)

        overs_completed = balls_bowled / 6.0
        crr = (current_runs / overs_completed) if overs_completed > 0 else 0.0
        rrr = (runs_required / (balls_remaining / 6.0)) if balls_remaining > 0 else 99.0

        if runs_required == 0:
            prob_batting_team = 100.0
        elif wickets_remaining == 0 or (balls_remaining == 0 and runs_required > 0):
            prob_batting_team = 0.0
        else:
            # Logistic model for live win probability based on RRR, wickets, and CRR vs RRR gap
            req_rate_diff = crr - rrr
            base_score = (wickets_remaining * 0.35) + (req_rate_diff * 0.25) + ((1.0 - (runs_required / max(1, target_runs))) * 0.4)
            prob_raw = 1.0 / (1.0 + np.exp(-base_score))
            prob_batting_team = round(float(np.clip(prob_raw * 100.0, 1.0, 99.0)), 1)

        return {
            "target_runs": target_runs,
            "current_runs": current_runs,
            "wickets_lost": wickets_lost,
            "overs_completed": round(overs_completed, 1),
            "balls_remaining": balls_remaining,
            "runs_required": runs_required,
            "wickets_remaining": wickets_remaining,
            "current_run_rate": round(crr, 2),
            "required_run_rate": round(rrr, 2) if balls_remaining > 0 else None,
            "recent_scoring_rate_last_5_overs": round((recent_runs_last_30_balls / 5.0), 2) if recent_runs_last_30_balls else round(crr, 2),
            "batting_team_win_probability": prob_batting_team,
            "bowling_team_win_probability": round(100.0 - prob_batting_team, 1),
        }

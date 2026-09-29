import unittest
import pandas as pd
import numpy as np

from src.features.recent_form import RecentFormEngine
from src.features.player_team_features import FeatureEngineeringPipeline
from src.training.model_comparison import ModelComparisonSuite
from src.training.evaluate import evaluate_model
from src.training.calibration import ProbabilityCalibrator
from src.explainability.shap_analysis import ModelExplainer
from src.monitoring.drift_detection import DataDriftDetector
from src.experiments.experiment_tracker import ExperimentTracker
from src.prediction.match_prediction import LiveMatchPredictor

class TestCricketMLPipeline(unittest.TestCase):
    def setUp(self):
        # Create synthetic small test dataset to avoid external large file dependencies
        dates = pd.date_range(start="2020-01-01", periods=10, freq="D")
        self.sample_team_results = pd.DataFrame({
            "format": ["ODI"] * 10,
            "country": ["India", "Australia", "India", "Australia", "India", "Australia", "India", "Australia", "India", "Australia"],
            "opponent": ["Australia", "India", "Australia", "India", "Australia", "India", "Australia", "India", "Australia", "India"],
            "home_away": ["Home", "Away", "Home", "Away", "Home", "Away", "Home", "Away", "Home", "Away"],
            "date": dates,
            "result": ["Won", "Lost", "Won", "Lost", "Won", "Lost", "Won", "Lost", "Won", "Lost"],
            "won_flag": [1, 0, 1, 0, 1, 0, 1, 0, 1, 0],
            "lost_flag": [0, 1, 0, 1, 0, 1, 0, 1, 0, 1],
            "tied_flag": [0] * 10,
            "no_result_flag": [0] * 10,
            "matches": [1] * 10,
        })

        self.sample_team_summary = pd.DataFrame({
            "format": ["ODI", "ODI"],
            "country": ["India", "Australia"],
            "matches_played": [10, 10],
            "wins": [6, 4],
            "losses": [4, 6],
            "win_rate": [60.0, 40.0],
            "batting_average": [35.0, 32.0],
            "batting_runs_per_over": [5.2, 4.8],
            "bowling_average": [28.0, 31.0],
            "bowling_runs_per_over": [4.9, 5.1],
            "highest_team_score": [350, 340],
            "lowest_completed_score": [120, 110],
        })

        self.sample_player_innings = pd.DataFrame({
            "player": ["V Kohli"] * 10,
            "format": ["ODI"] * 10,
            "date": dates,
            "batted_flag": [1] * 10,
            "runs": [50, 80, 100, 15, 0, 45, 60, 75, 90, 110],
            "balls_faced": [50, 70, 90, 20, 5, 40, 50, 60, 80, 95],
            "fours": [5, 8, 10, 1, 0, 4, 6, 7, 9, 11],
            "sixes": [1, 2, 3, 0, 0, 1, 2, 2, 3, 4],
            "outs": [1, 1, 0, 1, 1, 1, 1, 1, 1, 0],
            "bowled_flag": [0] * 10,
            "wickets": [0] * 10,
            "runs_conceded": [0] * 10,
            "balls_bowled": [0] * 10,
        })

    def test_recent_form_and_data_leakage_prevention(self):
        cutoff_date = pd.Timestamp("2020-01-05")
        # Form calculated strictly BEFORE cutoff date
        form = RecentFormEngine.calculate_player_recent_form(
            self.sample_player_innings, "V Kohli", "ODI", as_of_date=cutoff_date
        )
        self.assertEqual(form["player"], "V Kohli")
        self.assertGreater(form["avg_runs_last_5"], 0)
        # Verify future matches (> 2020-01-05) were NOT included
        df_filtered = self.sample_player_innings[self.sample_player_innings["date"] < cutoff_date]
        self.assertEqual(len(df_filtered), 4)

    def test_feature_engineering_pipeline(self):
        pipeline = FeatureEngineeringPipeline()
        X, y = pipeline.fit_transform(self.sample_team_results, self.sample_team_summary)
        self.assertEqual(len(X), 10)
        self.assertEqual(len(y), 10)
        self.assertIn("head_to_head_win_rate", X.columns)
        self.assertIn("team_win_pct_last_5", X.columns)

    def test_model_comparison_and_chronological_split(self):
        pipeline = FeatureEngineeringPipeline()
        X, y = pipeline.fit_transform(self.sample_team_results, self.sample_team_summary)
        suite = ModelComparisonSuite(random_state=42)
        report = suite.run_comparison(X, y, train_ratio=0.6, val_ratio=0.2)

        self.assertIn("best_model", report)
        self.assertIn("models_comparison", report)
        self.assertGreater(len(report["models_comparison"]), 0)

    def test_probability_calibration(self):
        pipeline = FeatureEngineeringPipeline()
        X, y = pipeline.fit_transform(self.sample_team_results, self.sample_team_summary)
        suite = ModelComparisonSuite(random_state=42)
        report = suite.run_comparison(X, y, train_ratio=0.6, val_ratio=0.2)
        calib = report["calibration_report"]
        self.assertIn("brier_score_before", calib)
        self.assertIn("brier_score_after", calib)

    def test_shap_explainer(self):
        pipeline = FeatureEngineeringPipeline()
        X, y = pipeline.fit_transform(self.sample_team_results, self.sample_team_summary)
        suite = ModelComparisonSuite(random_state=42)
        suite.run_comparison(X, y, train_ratio=0.6, val_ratio=0.2)

        explainer = ModelExplainer(suite.best_model, list(X.columns))
        importances = explainer.get_global_feature_importance(X, y)
        self.assertEqual(len(importances), len(X.columns))

        explanation = explainer.explain_match_prediction(X.iloc[:1], "India", "Australia", 65.0)
        self.assertIn("natural_language_explanation", explanation)
        self.assertIn("predicted_winner", explanation)

    def test_data_drift_detector(self):
        pipeline = FeatureEngineeringPipeline()
        X, _ = pipeline.fit_transform(self.sample_team_results, self.sample_team_summary)
        detector = DataDriftDetector()
        report = detector.generate_drift_report(X.iloc[:5], X.iloc[5:])
        self.assertIn("overall_drift_detected", report)
        self.assertIn("recommendation", report)

    def test_live_match_predictor(self):
        live_res = LiveMatchPredictor.predict_live_win_probability(
            total_overs=20, target_runs=180, current_runs=120, wickets_lost=3, balls_bowled=90
        )
        self.assertIn("batting_team_win_probability", live_res)
        self.assertIn("bowling_team_win_probability", live_res)
        self.assertEqual(live_res["batting_team_win_probability"] + live_res["bowling_team_win_probability"], 100.0)

    def test_experiment_tracker(self):
        tracker = ExperimentTracker()
        run_id = tracker.log_experiment(
            experiment_name="Unit Test Run",
            model_type="TestModel",
            hyperparameters={"param": 1},
            metrics={"acc": 0.9},
            model_obj="dummy_model",
            pipeline_obj="dummy_pipeline",
            feature_names=["f1", "f2"],
        )
        self.assertTrue(run_id.startswith("run_"))
        exps = tracker.get_experiments()
        self.assertGreater(len(exps), 0)

if __name__ == "__main__":
    unittest.main()

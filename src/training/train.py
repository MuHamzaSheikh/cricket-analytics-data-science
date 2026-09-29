import sys
from pathlib import Path

# Add workspace to path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.data_processing.data_loader import DataLoader
from src.features.player_team_features import FeatureEngineeringPipeline
from src.training.model_comparison import ModelComparisonSuite
from src.explainability.shap_analysis import ModelExplainer
from src.monitoring.drift_detection import DataDriftDetector
from src.experiments.experiment_tracker import ExperimentTracker

def train_and_evaluate_pipeline():
    print("=" * 70)
    print(" 🏏 CRICKET ANALYTICS - END-TO-END ML PIPELINE & EVALUATION")
    print("=" * 70)

    # 1. Load Data
    print("[1/6] Loading historical dataset...")
    data = DataLoader.load_cache_data()
    if "team_results" not in data or "team_summary" not in data:
        print("Error: Dataset parquet cache missing. Run setup first.")
        return

    df = data["team_results"]
    summary_df = data["team_summary"]

    # 2. Feature Engineering & Chronological Sorting
    print("[2/6] Running Feature Engineering Pipeline (Zero Data-Leakage)...")
    pipeline = FeatureEngineeringPipeline()
    X, y = pipeline.fit_transform(df, summary_df)

    # 3. Model Comparison (Chronological Train/Val/Test Split)
    print("[3/6] Running Automated Model Comparison across Algorithms...")
    suite = ModelComparisonSuite(random_state=42)
    comparison_report = suite.run_comparison(X, y, train_ratio=0.7, val_ratio=0.15)

    print("\n" + "=" * 70)
    print(f" MODEL COMPARISON RESULTS (Test Set Size: {comparison_report['split_info']['test_samples']} matches)")
    print("=" * 70)
    print(f"{'Model Name':<24} | {'Accuracy':<8} | {'Precision':<9} | {'Recall':<6} | {'F1':<6} | {'ROC-AUC':<7} | {'Brier':<6}")
    print("-" * 75)

    for item in comparison_report["models_comparison"]:
        print(f"{item['model_name']:<24} | {item['accuracy']:<8.4f} | {item['precision']:<9.4f} | {item['recall']:<6.4f} | {item['f1_score']:<6.4f} | {item['roc_auc']:<7.4f} | {item['brier_score']:<6.4f}")

    print("-" * 75)
    print(f"⭐ BEST MODEL: {comparison_report['best_model']} (Accuracy: {comparison_report['best_accuracy']*100:.2f}%)")

    # 4. Calibration Report
    print("\n[4/6] Evaluating Probability Calibration...")
    calib = comparison_report["calibration_report"]
    print(f" Calibration Method: {calib['method'].upper()}")
    print(f" Brier Score (Before -> After): {calib['brier_score_before']} -> {calib['brier_score_after']}")
    print(f" Log Loss    (Before -> After): {calib['log_loss_before']} -> {calib['log_loss_after']}")

    # 5. Explainability & Data Drift
    print("\n[5/6] Generating SHAP / Feature Importances & Data Drift Report...")
    explainer = ModelExplainer(suite.best_model, list(X.columns))
    importances = explainer.get_global_feature_importance(X.iloc[-500:], y.iloc[-500:])

    print(" Top 5 Feature Importances:")
    for imp in importances[:5]:
        print(f"  - {imp['feature']:<25}: {imp['importance']*100:.2f}%")

    drift_detector = DataDriftDetector(p_value_threshold=0.05)
    drift_report = drift_detector.generate_drift_report(X.iloc[:1000], X.iloc[-1000:])
    print(f" Data Drift Status: {'DRIFT DETECTED' if drift_report['overall_drift_detected'] else 'NO DRIFT DETECTED'}")
    print(f" {drift_report['recommendation']}")

    # 6. Experiment Tracking
    print("\n[6/6] Logging Run to Experiment Tracker...")
    tracker = ExperimentTracker()
    run_id = tracker.log_experiment(
        experiment_name="Cricket Match Outcome Prediction",
        model_type=comparison_report["best_model"],
        hyperparameters={"random_state": 42, "n_estimators": 100},
        metrics={
            "accuracy": comparison_report["best_accuracy"],
            "brier_score": calib["brier_score_after"],
            "log_loss": calib["log_loss_after"],
        },
        model_obj=suite.best_model,
        pipeline_obj=pipeline,
        feature_names=list(X.columns)
    )
    print(f" Experiment logged successfully as [{run_id}]")
    print("=" * 70)

if __name__ == "__main__":
    train_and_evaluate_pipeline()

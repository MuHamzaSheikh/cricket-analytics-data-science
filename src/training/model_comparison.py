import time
import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, HistGradientBoostingClassifier

from src.training.evaluate import evaluate_model
from src.training.calibration import ProbabilityCalibrator

class ModelComparisonSuite:
    def __init__(self, random_state: int = 42):
        self.random_state = random_state
        self.models = {
            "Logistic Regression": LogisticRegression(max_iter=1000, random_state=random_state),
            "Random Forest": RandomForestClassifier(n_estimators=100, max_depth=10, random_state=random_state),
            "Gradient Boosting": GradientBoostingClassifier(n_estimators=100, learning_rate=0.1, max_depth=5, random_state=random_state),
            "Hist Gradient Boosting": HistGradientBoostingClassifier(max_iter=100, random_state=random_state),
        }
        self.results = []
        self.best_model_name = None
        self.best_model = None

    def run_comparison(self, X: pd.DataFrame, y: pd.Series, train_ratio: float = 0.7, val_ratio: float = 0.15) -> dict:
        """
        Executes strict chronological split and evaluates all model candidates.
        """
        n = len(X)
        train_end = int(n * train_ratio)
        val_end = int(n * (train_ratio + val_ratio))

        X_train, y_train = X.iloc[:train_end], y.iloc[:train_end]
        X_val, y_val = X.iloc[train_end:val_end], y.iloc[train_end:val_end]
        X_test, y_test = X.iloc[val_end:], y.iloc[val_end:]

        comparison_list = []
        best_acc = -1.0

        for name, model in self.models.items():
            t0 = time.time()
            model.fit(X_train, y_train)
            fit_time = time.time() - t0

            # Evaluate on unseen chronological test set
            eval_metrics = evaluate_model(model, X_test, y_test, model_name=name, fit_time=fit_time)
            comparison_list.append(eval_metrics)

            if eval_metrics["accuracy"] > best_acc:
                best_acc = eval_metrics["accuracy"]
                self.best_model_name = name
                self.best_model = model

        # Perform probability calibration on best model
        calibrator = ProbabilityCalibrator(method="sigmoid")
        calib_report = calibrator.calibrate_and_evaluate(self.best_model, X_train, y_train, X_test, y_test)

        self.results = comparison_list
        return {
            "split_info": {
                "train_samples": len(X_train),
                "val_samples": len(X_val),
                "test_samples": len(X_test),
                "total_samples": n,
            },
            "models_comparison": comparison_list,
            "best_model": self.best_model_name,
            "best_accuracy": best_acc,
            "calibration_report": calib_report,
        }

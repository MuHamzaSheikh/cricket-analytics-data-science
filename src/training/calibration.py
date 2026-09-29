import numpy as np
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.metrics import brier_score_loss, log_loss

class ProbabilityCalibrator:
    def __init__(self, method: str = "sigmoid"):
        self.method = method
        self.calibrated_model = None

    def calibrate_and_evaluate(self, base_model, X_train, y_train, X_test, y_test) -> dict:
        """
        Calibrates base_model using Platt scaling (sigmoid) or Isotonic regression,
        and computes before & after calibration metrics + reliability curve points.
        """
        # Raw predictions before calibration
        y_prob_raw = base_model.predict_proba(X_test)[:, 1]
        brier_before = float(brier_score_loss(y_test, y_prob_raw))
        logloss_before = float(log_loss(y_test, y_prob_raw))

        # Calibrate using pre-fit base model or cv='prefit'
        self.calibrated_model = CalibratedClassifierCV(estimator=base_model, method=self.method, cv="prefit")
        self.calibrated_model.fit(X_train, y_train)

        # Calibrated predictions
        y_prob_cal = self.calibrated_model.predict_proba(X_test)[:, 1]
        brier_after = float(brier_score_loss(y_test, y_prob_cal))
        logloss_after = float(log_loss(y_test, y_prob_cal))

        # Generate reliability diagram curve data (10 bins)
        prob_true, prob_pred = calibration_curve(y_test, y_prob_cal, n_bins=10, strategy="uniform")

        return {
            "method": self.method,
            "brier_score_before": round(brier_before, 4),
            "brier_score_after": round(brier_after, 4),
            "log_loss_before": round(logloss_before, 4),
            "log_loss_after": round(logloss_after, 4),
            "calibration_curve": {
                "prob_true": [round(float(v), 4) for v in prob_true],
                "prob_pred": [round(float(v), 4) for v in prob_pred],
            }
        }

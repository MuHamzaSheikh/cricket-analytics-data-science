from datetime import datetime
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

class DataDriftDetector:
    def __init__(self, p_value_threshold: float = 0.05):
        self.p_value_threshold = p_value_threshold

    def generate_drift_report(self, reference_df: pd.DataFrame, current_df: pd.DataFrame) -> dict:
        """
        Compares reference (training) vs current (production/test) feature distributions for drift.
        """
        feature_reports = []
        drifted_count = 0

        features = [col for col in reference_df.columns if col in current_df.columns]

        for col in features:
            ref_data = reference_df[col].dropna()
            curr_data = current_df[col].dropna()

            if len(ref_data) == 0 or len(curr_data) == 0:
                continue

            # Run Kolmogorov-Smirnov two-sample test
            ks_stat, p_val = ks_2samp(ref_data, curr_data)
            has_drift = bool(p_val < self.p_value_threshold)

            if has_drift:
                drifted_count += 1

            feature_reports.append({
                "feature": col,
                "ks_statistic": round(float(ks_stat), 4),
                "p_value": round(float(p_val), 5),
                "drift_detected": has_drift,
                "ref_mean": round(float(ref_data.mean()), 2),
                "curr_mean": round(float(curr_data.mean()), 2),
                "missing_rate_ref": round(float(reference_df[col].isna().mean()), 3),
                "missing_rate_curr": round(float(current_df[col].isna().mean()), 3),
            })

        overall_drift = drifted_count > 0
        recommendation = (
            f"Potential data drift detected in {drifted_count} out of {len(features)} features. "
            f"Consider retraining the model on recent data." if overall_drift else
            "No significant feature drift detected. Data distribution remains stable."
        )

        return {
            "timestamp": datetime.now().isoformat(),
            "overall_drift_detected": overall_drift,
            "total_features_analyzed": len(features),
            "drifted_features_count": drifted_count,
            "recommendation": recommendation,
            "feature_details": feature_reports,
        }

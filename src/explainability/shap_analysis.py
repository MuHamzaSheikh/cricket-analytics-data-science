import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance

class ModelExplainer:
    def __init__(self, model, feature_names: list):
        self.model = model
        self.feature_names = feature_names

    def get_global_feature_importance(self, X_val: pd.DataFrame, y_val: pd.Series) -> list:
        """
        Calculates global feature importance rankings using model feature importances or permutation importance.
        """
        importances = None
        if hasattr(self.model, "feature_importances_"):
            importances = self.model.feature_importances_
        elif hasattr(self.model, "coef_"):
            importances = np.abs(self.model.coef_[0])
        else:
            result = permutation_importance(self.model, X_val, y_val, n_repeats=5, random_state=42)
            importances = result.importances_mean

        total = np.sum(importances) if np.sum(importances) > 0 else 1.0
        normalized = importances / total

        rankings = []
        for name, score in zip(self.feature_names, normalized):
            rankings.append({"feature": name, "importance": round(float(score), 4)})

        return sorted(rankings, key=lambda x: x["importance"], reverse=True)

    def explain_match_prediction(self, match_row: pd.DataFrame, team_a: str, team_b: str, prob_a: float) -> dict:
        """
        Generates positive/negative contributing feature factors and a human-readable natural language explanation.
        """
        contributions = []
        values = match_row.iloc[0].to_dict()

        for feat, val in values.items():
            if "win_rate" in feat or "win_pct" in feat:
                impact = "positive" if val >= 50.0 else "negative"
                desc = f"{feat.replace('_', ' ').title()}: {val:.1f}%"
            elif "average" in feat or "rpo" in feat:
                impact = "positive" if val > 30.0 or val > 4.5 else "neutral"
                desc = f"{feat.replace('_', ' ').title()}: {val:.2f}"
            else:
                impact = "positive" if val > 0 else "neutral"
                desc = f"{feat.replace('_', ' ').title()}: {val}"
            contributions.append({"feature": feat, "value": val, "impact": impact, "description": desc})

        positive_factors = [c for c in contributions if c["impact"] == "positive"][:3]
        negative_factors = [c for c in contributions if c["impact"] == "negative"][:3]

        top_team = team_a if prob_a >= 50.0 else team_b
        prob_val = prob_a if prob_a >= 50.0 else (100.0 - prob_a)

        summary_text = (
            f"The model assigns {top_team} a higher predicted probability ({prob_val:.1f}%) "
            f"based on historical head-to-head performance, recent winning form, and team batting/bowling statistics. "
            f"These are model-based statistical associations, not guaranteed match outcomes."
        )

        return {
            "predicted_winner": top_team,
            "win_probability": round(prob_val, 2),
            "positive_contributions": positive_factors,
            "negative_contributions": negative_factors,
            "natural_language_explanation": summary_text,
        }

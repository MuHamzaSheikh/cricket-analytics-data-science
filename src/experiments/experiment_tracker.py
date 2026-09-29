import json
import time
from pathlib import Path
import joblib

REGISTRY_PATH = Path("models/experiments_registry.json")
MODELS_DIR = Path("models")

class ExperimentTracker:
    def __init__(self, registry_file: Path = REGISTRY_PATH):
        self.registry_file = Path(registry_file)
        self.registry_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.registry_file.exists():
            self._save_registry([])

    def _load_registry((self) -> list:
        try:
            with open(self.registry_file, "r") as f:
                return json.load(f)
        except Exception:
            return []

    def _save_registry(self, data: list):
        with open(self.registry_file, "w") as f:
            json.dump(data, f, indent=2)

    def log_experiment(self, experiment_name: str, model_type: str, hyperparameters: dict, metrics: dict, model_obj, pipeline_obj, feature_names: list) -> str:
        """
        Logs experiment run details and persists model artifacts.
        """
        run_id = f"run_{int(time.time())}_{model_type.lower().replace(' ', '_')}"
        run_dir = MODELS_DIR / run_id
        run_dir.mkdir(parents=True, exist_ok=True)

        # Save artifacts
        model_path = run_dir / "model.joblib"
        pipeline_path = run_dir / "pipeline.joblib"
        joblib.dump(model_obj, model_path)
        joblib.dump(pipeline_obj, pipeline_path)

        meta = {
            "run_id": run_id,
            "experiment_name": experiment_name,
            "model_type": model_type,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "hyperparameters": hyperparameters,
            "metrics": metrics,
            "feature_names": feature_names,
            "model_path": str(model_path),
            "pipeline_path": str(pipeline_path),
        }

        with open(run_dir / "metadata.json", "w") as f:
            json.dump(meta, f, indent=2)

        history = self._load_registry()
        history.append(meta)
        self._save_registry(history)

        return run_id

    def get_experiments(self) -> list:
        return self._load_registry()

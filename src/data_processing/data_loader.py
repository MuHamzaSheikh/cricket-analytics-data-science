from pathlib import Path
import pandas as pd

CACHE_DIR = Path(".cricket_cache")

class DataLoader:
    def __init__(self, cache_dir: Path = CACHE_DIR):
        self.cache_dir = Path(cache_dir)

    def load_player_innings(self) -> pd.DataFrame:
        if (self.cache_dir / "player_innings.parquet").exists():
            return pd.read_parquet(self.cache_dir / "player_innings.parquet")
        return pd.DataFrame()

    @staticmethod
    def load_cache_data(cache_dir: Path = CACHE_DIR):
        cache_dir = Path(cache_dir)
        data = {}
        if (cache_dir / "player_innings.parquet").exists():
            data["player_innings"] = pd.read_parquet(cache_dir / "player_innings.parquet")
        if (cache_dir / "team_results.parquet").exists():
            data["team_results"] = pd.read_parquet(cache_dir / "team_results.parquet")
        if (cache_dir / "team_batting.parquet").exists():
            data["team_batting"] = pd.read_parquet(cache_dir / "team_batting.parquet")
        if (cache_dir / "team_bowling.parquet").exists():
            data["team_bowling"] = pd.read_parquet(cache_dir / "team_bowling.parquet")
        if (cache_dir / "player_summary.parquet").exists():
            data["player_summary"] = pd.read_parquet(cache_dir / "player_summary.parquet")
        if (cache_dir / "team_summary.parquet").exists():
            data["team_summary"] = pd.read_parquet(cache_dir / "team_summary.parquet")
        return data

from pathlib import Path


class Settings:
    """Static runtime settings for local prototype deployment."""

    app_name: str = "MAYA Backend"
    db_path: Path = Path(__file__).resolve().parents[2] / "logs" / "maya.db"
    websocket_ping_interval: int = 20


settings = Settings()

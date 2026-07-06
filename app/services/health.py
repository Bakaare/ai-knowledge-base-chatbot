from dataclasses import dataclass

from app.config import Settings


@dataclass(frozen=True)
class HealthStatus:
    status: str
    app: str
    version: str


class HealthService:
    """Provides application health information."""

    def __init__(self, settings: Settings, version: str) -> None:
        self.settings = settings
        self.version = version

    def get_status(self) -> HealthStatus:
        return HealthStatus(
            status="healthy",
            app=self.settings.app_name,
            version=self.version,
        )

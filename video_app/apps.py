"""App configuration of the video app."""

from django.apps import AppConfig


class VideoAppConfig(AppConfig):
    """Configuration that loads the signals on startup."""

    name = "video_app"

    def ready(self):
        """Import the signals so Django registers the receivers."""
        from . import signals  # noqa: F401

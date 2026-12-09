"""Video model of Videoflix."""

from django.db import models


class Video(models.Model):
    """An uploaded video, converted to HLS in the background."""

    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=100)
    video_file = models.FileField(upload_to="videos/originals/")
    thumbnail = models.FileField(upload_to="thumbnails/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        """Show the title in the admin panel."""
        return self.title

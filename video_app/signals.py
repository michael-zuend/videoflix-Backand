"""Signals that start the video processing and clean up files."""

import shutil
from pathlib import Path

import django_rq
from django.conf import settings
from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import Video
from .tasks import process_video


@receiver(post_save, sender=Video)
def queue_video_processing(sender, instance, created, **kwargs):
    """Queue the FFmpeg conversion after a new video was uploaded."""
    if created:
        queue = django_rq.get_queue("default")
        # Wait for the commit, otherwise the worker may not find the video.
        transaction.on_commit(
            lambda: queue.enqueue(process_video, instance.id)
        )


@receiver(post_delete, sender=Video)
def delete_video_files(sender, instance, **kwargs):
    """Remove the original, the thumbnail and all HLS files from disk."""
    instance.video_file.delete(save=False)
    if instance.thumbnail:
        instance.thumbnail.delete(save=False)
    hls_dir = Path(settings.MEDIA_ROOT) / "hls" / str(instance.id)
    shutil.rmtree(hls_dir, ignore_errors=True)

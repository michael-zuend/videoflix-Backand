"""Tests for the upload signals, the FFmpeg task and file cleanup."""

import shutil
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from video_app.models import Video
from video_app.tasks import process_video

TEMP_MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class ProcessingTests(TestCase):
    """Signals, task and cleanup without real Redis or FFmpeg."""

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        patcher = patch("video_app.signals.django_rq.get_queue")
        self.get_queue = patcher.start()
        self.addCleanup(patcher.stop)

    def create_video(self):
        """Create a video with a small fake file."""
        return Video.objects.create(
            title="Test",
            category="Drama",
            video_file=SimpleUploadedFile("test.mp4", b"fake"),
        )

    def test_upload_queues_processing(self):
        with self.captureOnCommitCallbacks(execute=True):
            video = self.create_video()
        enqueue = self.get_queue.return_value.enqueue
        enqueue.assert_called_once_with(process_video, video.id)

    def test_update_does_not_queue_again(self):
        video = self.create_video()
        with self.captureOnCommitCallbacks(execute=True):
            video.title = "Neu"
            video.save()
        self.get_queue.return_value.enqueue.assert_not_called()

    @patch("video_app.tasks.subprocess.run")
    def test_process_video_runs_ffmpeg_and_sets_thumbnail(self, run):
        video = self.create_video()
        process_video(video.id)
        self.assertEqual(run.call_count, 4)
        video.refresh_from_db()
        self.assertEqual(video.thumbnail.name, f"thumbnails/{video.id}.jpg")

    def test_delete_removes_all_files(self):
        video = self.create_video()
        original = Path(video.video_file.path)
        hls_dir = Path(TEMP_MEDIA) / "hls" / str(video.id) / "720p"
        hls_dir.mkdir(parents=True)
        (hls_dir / "index.m3u8").write_text("#EXTM3U")
        thumbnail = Path(TEMP_MEDIA) / "thumbnails" / f"{video.id}.jpg"
        thumbnail.parent.mkdir(parents=True, exist_ok=True)
        thumbnail.write_bytes(b"jpg")
        video.thumbnail = f"thumbnails/{video.id}.jpg"
        video.delete()
        self.assertFalse(original.exists())
        self.assertFalse(thumbnail.exists())
        self.assertFalse(hls_dir.parent.exists())
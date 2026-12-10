"""Tests for the video list, playlist and segment endpoints."""

import shutil
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from video_app.models import Video

User = get_user_model()

TEMP_MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class VideoApiTests(APITestCase):
    """GET /api/video/ and the HLS endpoints."""

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        self.user = User.objects.create_user(
            email="user@videoflix.ch", password="Test2026!", is_active=True
        )
        self.client.force_authenticate(self.user)
        self.video = Video.objects.create(
            title="Testvideo",
            category="Drama",
            video_file=SimpleUploadedFile("test.mp4", b"fake"),
        )
        hls_dir = Path(TEMP_MEDIA) / "hls" / str(self.video.id) / "720p"
        hls_dir.mkdir(parents=True, exist_ok=True)
        (hls_dir / "index.m3u8").write_text("#EXTM3U\n000.ts\n")
        (hls_dir / "000.ts").write_bytes(b"segment")
        self.base = f"/api/video/{self.video.id}/720p"

    def test_list_requires_login(self):
        self.client.force_authenticate(None)
        response = self.client.get("/api/video/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_returns_videos(self):
        response = self.client.get("/api/video/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data[0]["title"], "Testvideo")
        self.assertIsNone(response.data[0]["thumbnail_url"])

    def test_playlist_is_served(self):
        response = self.client.get(f"{self.base}/index.m3u8")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response["Content-Type"], "application/vnd.apple.mpegurl"
        )
        content = b"".join(response.streaming_content)
        self.assertIn(b"#EXTM3U", content)

    def test_segment_is_served(self):
        response = self.client.get(f"{self.base}/000.ts/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "video/MP2T")
        content = b"".join(response.streaming_content)
        self.assertEqual(content, b"segment")

    def test_unknown_resolution_returns_404(self):
        url = f"/api/video/{self.video.id}/999p/index.m3u8"
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_unknown_video_returns_404(self):
        response = self.client.get("/api/video/9999/720p/index.m3u8")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_path_traversal_returns_404(self):
        response = self.client.get(f"{self.base}/..%2F..%2F.env/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
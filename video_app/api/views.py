"""Views of the video API."""

from django.http import FileResponse
from rest_framework.generics import ListAPIView
from rest_framework.views import APIView

from video_app.models import Video
from video_app.utils import get_hls_file

from .serializers import VideoSerializer

PLAYLIST_TYPE = "application/vnd.apple.mpegurl"
SEGMENT_TYPE = "video/MP2T"


class VideoListView(ListAPIView):
    """List all videos, newest first (ordering is set in the model)."""

    queryset = Video.objects.all()
    serializer_class = VideoSerializer


class PlaylistView(APIView):
    """Send the HLS playlist of one video in one resolution."""

    def get(self, request, movie_id, resolution):
        """Return the index.m3u8 file."""
        path = get_hls_file(movie_id, resolution, "index.m3u8")
        return FileResponse(open(path, "rb"), content_type=PLAYLIST_TYPE)


class SegmentView(APIView):
    """Send one HLS video segment."""

    def get(self, request, movie_id, resolution, segment):
        """Return one .ts file."""
        path = get_hls_file(movie_id, resolution, segment)
        return FileResponse(open(path, "rb"), content_type=SEGMENT_TYPE)

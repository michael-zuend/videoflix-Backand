"""Helper functions of the video app."""

from django.http import Http404
from django.shortcuts import get_object_or_404

from .models import Video
from .tasks import RESOLUTIONS, get_hls_dir


def get_hls_file(movie_id, resolution, filename):
    """Return the path of an HLS file or raise 404.

    Only known resolutions and plain file names are accepted, so nobody
    can read files outside the HLS folder (path traversal).
    """
    get_object_or_404(Video, pk=movie_id)
    if resolution not in RESOLUTIONS:
        raise Http404
    folder = get_hls_dir(movie_id, resolution).resolve()
    file_path = (folder / filename).resolve()
    if file_path.parent != folder or not file_path.is_file():
        raise Http404
    return file_path

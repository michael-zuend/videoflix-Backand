"""Background tasks that convert uploaded videos with FFmpeg."""

import subprocess
from pathlib import Path

from django.conf import settings

from .models import Video

RESOLUTIONS = {
    "480p": 480,
    "720p": 720,
    "1080p": 1080,
}


def get_hls_dir(video_id, resolution):
    """Return the folder that holds the HLS files of one resolution."""
    return Path(settings.MEDIA_ROOT) / "hls" / str(video_id) / resolution


def convert_to_hls(source, target_dir, height):
    """Convert the source video into HLS segments with the given height."""
    target_dir.mkdir(parents=True, exist_ok=True)
    command = [
        "ffmpeg", "-y", "-i", source,
        "-vf", f"scale=-2:{height}",
        "-c:v", "libx264", "-c:a", "aac",
        "-pix_fmt", "yuv420p",
        "-hls_time", "10",
        "-hls_playlist_type", "vod",
        "-hls_segment_filename", str(target_dir / "%03d.ts"),
        str(target_dir / "index.m3u8"),
    ]
    subprocess.run(command, check=True, capture_output=True)


def create_thumbnail(video):
    """Save one frame after the first second as thumbnail."""
    relative_path = f"thumbnails/{video.id}.jpg"
    target = Path(settings.MEDIA_ROOT) / relative_path
    target.parent.mkdir(parents=True, exist_ok=True)
    command = [
        "ffmpeg", "-y", "-ss", "1", "-i", video.video_file.path,
        "-frames:v", "1", str(target),
    ]
    subprocess.run(command, check=True, capture_output=True)
    # update() instead of save(), so no post_save signal fires again.
    Video.objects.filter(pk=video.pk).update(thumbnail=relative_path)


def process_video(video_id):
    """Create all HLS resolutions and the thumbnail for one video."""
    video = Video.objects.get(pk=video_id)
    source = video.video_file.path
    for resolution, height in RESOLUTIONS.items():
        convert_to_hls(source, get_hls_dir(video.id, resolution), height)
    create_thumbnail(video)

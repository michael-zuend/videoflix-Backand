"""Background tasks, executed by the Django RQ worker.

Step 7: Convert the uploaded video with FFmpeg into HLS (480p, 720p,
1080p: index.m3u8 + .ts segments) and create the thumbnail.
"""

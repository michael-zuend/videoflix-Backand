

"""Admin configuration for videos (the upload happens here)."""

from django.contrib import admin

from .models import Video


@admin.register(Video)
class VideoAdmin(admin.ModelAdmin):
    """List, search and upload videos in the admin panel."""

    list_display = ["title", "category", "created_at"]
    list_filter = ["category"]
    search_fields = ["title", "description"]
    readonly_fields = ["thumbnail", "created_at"]
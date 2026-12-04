"""Central URL routing of the Videoflix backend.

Step 1: admin/, the auth routes under api/ and the video routes under api/.
Step 1: django-rq dashboard under django-rq/ (optional).
"""

from django.contrib import admin
from django.urls import path

urlpatterns = [
    path("admin/", admin.site.urls),
]

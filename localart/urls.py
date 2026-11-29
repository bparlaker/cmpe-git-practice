from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter

from archive import api

# The router makes the list and detail URLs for each API part, for example
# /api/entries/ and /api/entries/5/.
router = DefaultRouter()
router.register("entries", api.CraftEntryViewSet, basename="api-entry")
router.register("craft-types", api.CraftTypeViewSet, basename="api-craft-type")
router.register("categories", api.CategoryViewSet, basename="api-category")
router.register("tags", api.TagViewSet, basename="api-tag")

urlpatterns = [
    path("admin/", admin.site.urls),
    # Django's ready made login and logout pages.
    path("accounts/", include("django.contrib.auth.urls")),
    # The API, its OpenAPI description and the Swagger UI page.
    path("api/", include(router.urls)),
    path("api/entries/<int:pk>/comments/", api.EntryCommentList.as_view(), name="api-entry-comments"),
    path("api/schema/", SpectacularAPIView.as_view(), name="api-schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="api-schema"), name="api-docs"),
    path("", include("archive.urls")),
    # Uploaded photos. Django normally serves them only in DEBUG mode, but on
    # the free Render plan I have no other server for them, so I serve them
    # here. This is fine for a small class project, not for a big site.
    re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
]

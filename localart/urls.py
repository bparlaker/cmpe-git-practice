from django.contrib import admin
from django.urls import include, path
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
    path("api/entries/<int:pk>/stories/", api.EntryStoryList.as_view(), name="api-entry-stories"),
    path("api/entries/<int:pk>/save/", api.SaveEntry.as_view(), name="api-entry-save"),
    path("api/saved/", api.SavedEntryList.as_view(), name="api-saved"),
    path("api/schema/", SpectacularAPIView.as_view(), name="api-schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="api-schema"), name="api-docs"),
    # The pages of my app. The uploaded photos (/media/...) are also served
    # there, from the database (see archive/storage.py).
    path("", include("archive.urls")),
]

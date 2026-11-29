"""
My small REST API. Everyone can read, logged-in users can write comments.
The Swagger page with all endpoints is at /api/docs/.
"""

from django.db.models import Q
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, viewsets

from .models import Category, CraftEntry, CraftType, Tag
from .serializers import (
    CategorySerializer,
    CommentSerializer,
    CraftEntrySerializer,
    CraftTypeSerializer,
    TagSerializer,
)


@extend_schema(
    parameters=[
        OpenApiParameter("q", str, description="Keyword in the title, story, place or tags"),
        OpenApiParameter("craft_type", int, description="Only entries of this craft type (id)"),
        OpenApiParameter("tag", str, description="Only entries with this tag (name)"),
        OpenApiParameter("color", str, description="Only entries with this color (name)"),
    ]
)
class CraftEntryViewSet(viewsets.ReadOnlyModelViewSet):
    """
    The craft entries. Hidden entries (after a report) are never in the API,
    the same as on the website.
    """

    serializer_class = CraftEntrySerializer

    def get_queryset(self):
        entries = (
            CraftEntry.objects.filter(is_hidden=False)
            .select_related("craft_type", "owner")
            .prefetch_related("values__definition", "colors", "tags", "images")
        )
        params = self.request.query_params
        if params.get("q"):
            q = params["q"]
            entries = entries.filter(
                Q(title__icontains=q)
                | Q(personal_story__icontains=q)
                | Q(place_name__icontains=q)
                | Q(tags__name__icontains=q)
            )
        if params.get("craft_type"):
            entries = entries.filter(craft_type_id=params["craft_type"])
        if params.get("tag"):
            entries = entries.filter(tags__name=params["tag"].lower())
        if params.get("color"):
            entries = entries.filter(colors__name=params["color"].lower())
        # distinct() because one entry can match more than one tag.
        return entries.distinct()


class CraftTypeViewSet(viewsets.ReadOnlyModelViewSet):
    """The craft types with their fields. A program can build its own form from this."""

    queryset = CraftType.objects.select_related("category__parent").prefetch_related("attributes")
    serializer_class = CraftTypeSerializer


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """The category tree: domains (level 1), families (level 2) and craft types (level 3)."""

    queryset = Category.objects.filter(parent=None).prefetch_related("children__craft_types")
    serializer_class = CategorySerializer


class TagViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Tag.objects.all()
    serializer_class = TagSerializer


class EntryCommentList(generics.ListCreateAPIView):
    """
    GET: the comments of one entry, oldest first.
    POST: write a comment (needs a login).
    """

    serializer_class = CommentSerializer

    def get_entry(self):
        # Hidden entries give 404, so nobody can read or comment on them.
        return get_object_or_404(CraftEntry, pk=self.kwargs["pk"], is_hidden=False)

    def get_queryset(self):
        return self.get_entry().comments.select_related("author")

    def perform_create(self, serializer):
        serializer.save(entry=self.get_entry(), author=self.request.user)

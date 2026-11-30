"""
My small REST API. Everyone can read, logged-in users can write comments.
The Swagger page with all endpoints is at /api/docs/.
"""

from django.db.models import Q
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import generics, viewsets

from .models import Category, CraftEntry, CraftType, Tag
from .serializers import (
    CategorySerializer,
    CommentSerializer,
    CraftEntrySerializer,
    CraftTypeSerializer,
    TagSerializer,
)


# Example answers for the Swagger page. They are shortened versions of real
# answers from my demo data, so a reader sees the shape of the JSON quickly.
ENTRY_EXAMPLE = {
    "id": 1,
    "title": "Grandmother's kilim from Kayseri",
    "craft_type": "Kilim",
    "owner": "demo",
    "place_name": "Kayseri",
    "latitude": 38.72,
    "longitude": 35.48,
    "attributes": {
        "Width": {"value": 120.0, "unit": "cm"},
        "Length": {"value": 180.0, "unit": "cm"},
        "Weaving technique": ["slit tapestry"],
        "Dye type": "natural",
        "Patterns": ["elibelinde", "koçboynuzu (ram's horn)"],
    },
    "colors": ["cream", "indigo", "red"],
    "tags": ["dowry", "kayseri"],
    "caption": "120 x 180 cm · wool · cream, indigo, red · Kayseri",
    "personal_story": "My grandmother wove this kilim for her dowry in the 1960s.",
    "images": [],
    "created_at": "2026-11-29T18:53:00+03:00",
    "url": "https://local-art-archive.onrender.com/entries/1/",
}


@extend_schema(
    parameters=[
        OpenApiParameter("q", str, description="Keyword in the title, story, place or tags"),
        OpenApiParameter("craft_type", int, description="Only entries of this craft type (id)"),
        OpenApiParameter("tag", str, description="Only entries with this tag (name)"),
        OpenApiParameter("color", str, description="Only entries with this color (name)"),
    ],
)
@extend_schema_view(
    list=extend_schema(
        examples=[
            OpenApiExample(
                "Kilims with the tag kayseri",
                summary="GET /api/entries/?tag=kayseri",
                value={"count": 1, "next": None, "previous": None, "results": [ENTRY_EXAMPLE]},
                response_only=True,
            )
        ]
    ),
    retrieve=extend_schema(
        examples=[OpenApiExample("One kilim", value=ENTRY_EXAMPLE, response_only=True)]
    ),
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


@extend_schema_view(
    retrieve=extend_schema(
        examples=[
            OpenApiExample(
                "The Kilim craft type",
                summary="GET /api/craft-types/1/ (shortened)",
                value={
                    "id": 1,
                    "name": "Kilim",
                    "category": "Textile Arts > Flat-woven Rugs",
                    "description": "A flat-woven rug without pile.",
                    "is_predefined": True,
                    "entry_count": 3,
                    "attributes": [
                        {
                            "id": 1,
                            "name": "Width",
                            "data_type": "measurement",
                            "unit": "cm",
                            "allowed_values": [],
                            "required": True,
                            "show_in_caption": True,
                        },
                        {
                            "id": 5,
                            "name": "Warp material",
                            "data_type": "single",
                            "unit": "",
                            "allowed_values": ["wool", "goat hair", "cotton"],
                            "required": True,
                            "show_in_caption": True,
                        },
                    ],
                },
                response_only=True,
            )
        ]
    )
)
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


@extend_schema_view(
    post=extend_schema(
        examples=[
            OpenApiExample(
                "Write a comment",
                value={"text": "The same pattern is on my grandmother's kilim in Sivas."},
                request_only=True,
            ),
            OpenApiExample(
                "The saved comment",
                value={
                    "id": 3,
                    "author": "demo",
                    "text": "The same pattern is on my grandmother's kilim in Sivas.",
                    "created_at": "2026-11-29T19:17:14+03:00",
                },
                response_only=True,
                status_codes=["201"],
            ),
        ]
    )
)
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

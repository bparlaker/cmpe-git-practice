"""
My small REST API. Everyone can read, logged-in users can write comments.
The Swagger page with all endpoints is at /api/docs/.
"""

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import generics, permissions, status, viewsets
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .forms import FilterForm
from .models import Category, Color, CraftEntry, CraftType, Favorite, Tag
from .search import filter_entries
from .serializers import (
    CategorySerializer,
    CommentSerializer,
    CraftEntrySerializer,
    CraftTypeSerializer,
    SavedSerializer,
    StorySerializer,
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
    "personal_story": "My grandmother wove this kilim for her dowry in the 1960s, in her village near Kayseri.",
    "images": ["https://local-art-archive.onrender.com/media/entries/kayseri_kilim.jpg"],
    "photo_texts": [
        {"alt_text": "A kilim with a dark indigo field, white borders and red, blue and pink star motifs", "taken_on": None}
    ],
    "video_url": "",
    "parts": [
        {
            "name": "Kilim",
            "piece_count": 1,
            "dimensions_cm": {"width": 120.0, "length": 180.0, "depth": None, "diameter": None},
            "materials": ["wool"],
            "techniques": ["slit tapestry"],
            "colors": ["cream", "indigo", "red"],
            "patterns": ["elibelinde", "koçboynuzu (ram's horn)"],
        },
        {
            "name": "Cushion covers",
            "piece_count": 2,
            "dimensions_cm": {"width": 45.0, "length": 45.0, "depth": None, "diameter": None},
            "materials": ["wool"],
            "techniques": ["slit tapestry"],
            "colors": ["cream", "red"],
            "patterns": ["elibelinde"],
        },
    ],
    "stories": [
        {
            "author": "mehmet",
            "text": "In my grandmother's house in Sivas there was a kilim with the same elibelinde and ram's horn motifs.",
            "created_at": "2026-12-05T22:40:00+03:00",
        }
    ],
    "created_at": "2026-11-29T18:53:00+03:00",
    "url": "https://local-art-archive.onrender.com/entries/1/",
}


@extend_schema(
    parameters=[
        OpenApiParameter("q", str, description="Keyword in the title, craft type, story, place or tags"),
        OpenApiParameter("craft_type", int, description="Only entries of this craft type (id)"),
        OpenApiParameter("tag", str, description="Only entries with this tag (name)"),
        OpenApiParameter("color", str, description="Only entries with this color (name, for example red)"),
        OpenApiParameter("place", str, description="Part of the place name, for example kayseri"),
        OpenApiParameter(
            "area",
            str,
            description="Only pins inside this map area: south,west,north,east (degrees), "
            "for example 38,34,40,38",
        ),
        OpenApiParameter(
            "min_<id> / max_<id> / unit_<id>",
            str,
            description="Needs craft_type. A range for the measurement field with this id, in the given "
            "unit (default: the unit of the field). Example: min_2=1.5&unit_2=m is length from 150 cm.",
        ),
        OpenApiParameter(
            "val_<id>",
            str,
            description="Needs craft_type. Only entries where the choice field with this id has this value, "
            "for example val_9=elibelinde.",
        ),
    ],
)
@extend_schema_view(
    list=extend_schema(
        examples=[
            OpenApiExample(
                "Kilims with the tag kayseri",
                summary="GET /api/entries/?tag=kayseri (shortened)",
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
        # The same filters as the search page (archive/search.py). The page
        # sends the color as an id, the API takes the name, so I translate it.
        params = self.request.query_params.copy()
        color = params.get("color", "")
        if color and not color.isdigit():
            found = Color.objects.filter(name=color.strip().lower()).first()
            # An unknown color name must find nothing, not everything.
            if found is None:
                return entries.none()
            params["color"] = str(found.id)
        if self.action != "list":
            return entries
        form = FilterForm(params)
        if params and not form.is_valid():
            # A wrong value (for example area=abc) is an error, not "all entries".
            raise ValidationError(form.errors)
        return filter_entries(entries, form)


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
        entry = self.get_entry()
        # The same rule as on the website (demo feedback): no comments on your own entry.
        if entry.owner == self.request.user:
            raise PermissionDenied("You cannot comment on your own entry.")
        serializer.save(entry=entry, author=self.request.user)


@extend_schema_view(
    post=extend_schema(
        examples=[
            OpenApiExample(
                "Tell a story about someone else's kilim",
                value={
                    "text": "My grandmother in Sivas had a kilim with the same elibelinde motif. "
                    "She said every weaver changes the motif a little."
                },
                request_only=True,
            ),
            OpenApiExample(
                "The saved story",
                value={
                    "id": 4,
                    "author": "test",
                    "text": "My grandmother in Sivas had a kilim with the same elibelinde motif. "
                    "She said every weaver changes the motif a little.",
                    "created_at": "2026-12-06T14:05:12+03:00",
                },
                response_only=True,
                status_codes=["201"],
            ),
        ]
    )
)
class EntryStoryList(generics.ListCreateAPIView):
    """
    GET: the stories of other users about one entry, oldest first.
    POST: tell your own story about an entry (needs a login, not for your own
    entry, at least 20 characters).
    """

    serializer_class = StorySerializer

    def get_entry(self):
        return get_object_or_404(CraftEntry, pk=self.kwargs["pk"], is_hidden=False)

    def get_queryset(self):
        return self.get_entry().stories.select_related("author")

    def perform_create(self, serializer):
        entry = self.get_entry()
        if entry.owner == self.request.user:
            raise PermissionDenied("This is your entry. Tell your story in the personal story instead.")
        serializer.save(entry=entry, author=self.request.user)


class SaveEntry(APIView):
    """
    POST: save an entry to find it again. DELETE: remove it from the saved
    entries. Only for logged-in users. Saving twice changes nothing.
    """

    permission_classes = [permissions.IsAuthenticated]

    def answer(self, entry, saved, code):
        data = {"entry": entry.id, "saved": saved, "saved_count": entry.favorites.count()}
        return Response(SavedSerializer(data).data, status=code)

    @extend_schema(
        request=None,
        responses={201: SavedSerializer, 200: SavedSerializer},
        examples=[
            OpenApiExample(
                "Saved",
                value={"entry": 1, "saved": True, "saved_count": 3},
                response_only=True,
                status_codes=["201"],
            )
        ],
    )
    def post(self, request, pk):
        entry = get_object_or_404(CraftEntry, pk=pk, is_hidden=False)
        _, created = Favorite.objects.get_or_create(user=request.user, entry=entry)
        return self.answer(entry, True, status.HTTP_201_CREATED if created else status.HTTP_200_OK)

    @extend_schema(request=None, responses={200: SavedSerializer})
    def delete(self, request, pk):
        entry = get_object_or_404(CraftEntry, pk=pk)
        Favorite.objects.filter(user=request.user, entry=entry).delete()
        return self.answer(entry, False, status.HTTP_200_OK)


class SavedEntryList(generics.ListAPIView):
    """The entries the logged-in user saved, the last saved first."""

    serializer_class = CraftEntrySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return (
            CraftEntry.objects.filter(is_hidden=False, favorites__user=self.request.user)
            .select_related("craft_type", "owner")
            .prefetch_related("values__definition", "colors", "tags", "images")
            .order_by("-favorites__created_at")
        )

"""
Serializers turn my models into JSON for the API (and check the data that
comes in, for example a new comment).
"""

from rest_framework import serializers

from .models import AttributeDefinition, Category, Comment, CraftEntry, CraftType, Story, Tag


class AttributeDefinitionSerializer(serializers.ModelSerializer):
    """One field of a craft type, for example "Width" in cm."""

    # The allowed values are saved as text, one per line. In the API I give a list.
    allowed_values = serializers.SerializerMethodField()

    class Meta:
        model = AttributeDefinition
        fields = ["id", "name", "data_type", "unit", "allowed_values", "required", "show_in_caption"]

    def get_allowed_values(self, definition) -> list[str]:
        return definition.choices_list()


class CraftTypeSerializer(serializers.ModelSerializer):
    """A craft type with its full category path and all its fields."""

    category = serializers.StringRelatedField()
    attributes = AttributeDefinitionSerializer(many=True, read_only=True)
    entry_count = serializers.SerializerMethodField()

    class Meta:
        model = CraftType
        fields = ["id", "name", "category", "description", "is_predefined", "entry_count", "attributes"]

    def get_entry_count(self, craft_type) -> int:
        # Hidden entries are not counted, like on the Browse page.
        return craft_type.entries.filter(is_hidden=False).count()


class CategorySerializer(serializers.ModelSerializer):
    """A level 1 category (domain) with its level 2 families and their craft types."""

    families = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ["id", "name", "families"]

    def get_families(self, domain) -> list[dict]:
        return [
            {
                "id": family.id,
                "name": family.name,
                "craft_types": [{"id": t.id, "name": t.name} for t in family.craft_types.all()],
            }
            for family in domain.children.all()
        ]


class TagSerializer(serializers.ModelSerializer):
    entry_count = serializers.SerializerMethodField()

    class Meta:
        model = Tag
        fields = ["id", "name", "is_predefined", "entry_count"]

    def get_entry_count(self, tag) -> int:
        return tag.entries.filter(is_hidden=False).count()


class CommentSerializer(serializers.ModelSerializer):
    """A comment under an entry. Only the text comes from the user."""

    author = serializers.StringRelatedField()

    class Meta:
        model = Comment
        fields = ["id", "author", "text", "created_at"]
        read_only_fields = ["id", "author", "created_at"]

    def validate_text(self, text):
        # The same rule as on the website: only spaces is an empty comment.
        text = text.strip()
        if not text:
            raise serializers.ValidationError("The comment is empty.")
        return text


class CraftEntrySerializer(serializers.ModelSerializer):
    """
    One entry. The attribute values come from to_dict(), the same code as the
    JSON export, so measurements are always in the base unit (cm or g).
    """

    craft_type = serializers.StringRelatedField()
    owner = serializers.StringRelatedField()
    attributes = serializers.SerializerMethodField()
    colors = serializers.StringRelatedField(many=True)
    tags = serializers.StringRelatedField(many=True)
    caption = serializers.SerializerMethodField()
    images = serializers.SerializerMethodField()
    photo_texts = serializers.SerializerMethodField()
    parts = serializers.SerializerMethodField()
    stories = serializers.SerializerMethodField()
    url = serializers.SerializerMethodField()

    class Meta:
        model = CraftEntry
        fields = [
            "id",
            "title",
            "craft_type",
            "owner",
            "place_name",
            "latitude",
            "longitude",
            "attributes",
            "colors",
            "tags",
            "caption",
            "personal_story",
            "images",
            "photo_texts",
            "video_url",
            "parts",
            "stories",
            "created_at",
            "url",
        ]

    def get_attributes(self, entry) -> dict:
        return {v.definition.name: v.export_value() for v in entry.values_in_order()}

    def get_caption(self, entry) -> str:
        return entry.caption()

    def get_images(self, entry) -> list[str]:
        # Full links to the photos, so another program can download them.
        request = self.context.get("request")
        urls = [image.image.url for image in entry.images.all()]
        return [request.build_absolute_uri(u) for u in urls] if request else urls

    def get_photo_texts(self, entry) -> list[dict]:
        # In the same order as "images". I kept "images" a list of links so
        # programs that use the API from the MVP do not break.
        return [
            {"alt_text": image.alt_text, "taken_on": image.taken_on.isoformat() if image.taken_on else None}
            for image in entry.images.all()
        ]

    def get_parts(self, entry) -> list[dict]:
        return [part.to_dict() for part in entry.parts.all()] if entry.has_parts else []

    def get_stories(self, entry) -> list[dict]:
        return [
            {"author": story.author.username, "text": story.text, "created_at": story.created_at.isoformat()}
            for story in entry.stories.select_related("author")
        ]

    def get_url(self, entry) -> str:
        # The link to the entry page on the website.
        request = self.context.get("request")
        path = entry.get_absolute_url()
        return request.build_absolute_uri(path) if request else path


class StorySerializer(serializers.ModelSerializer):
    """A story of another user about an entry. Only the text comes from the user."""

    author = serializers.StringRelatedField()

    class Meta:
        model = Story
        fields = ["id", "author", "text", "created_at"]
        read_only_fields = ["id", "author", "created_at"]

    def validate_text(self, text):
        # The same rules as the story form on the website.
        text = text.strip()
        if len(text) < 20:
            raise serializers.ValidationError("A story needs at least 20 characters.")
        if len(text) > 3000:
            raise serializers.ValidationError("A story can have at most 3000 characters.")
        return text


class SavedSerializer(serializers.Serializer):
    """The answer after saving an entry."""

    entry = serializers.IntegerField()
    saved = serializers.BooleanField()
    saved_count = serializers.IntegerField()

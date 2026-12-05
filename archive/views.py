from urllib.parse import quote

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import Http404, HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import (
    AttributeFormSet,
    CommentForm,
    CraftTypeForm,
    EntryForm,
    FilterForm,
    ImageInfoFormSet,
    PartFormSet,
    ReportForm,
    SignUpForm,
    StoryForm,
)
from .models import (
    AttributeDefinition,
    AttributeValue,
    Category,
    Comment,
    CraftEntry,
    CraftType,
    EntryImage,
    Favorite,
    Material,
    Report,
    Story,
    StoredFile,
    Tag,
    Technique,
)
from .similar import similar_names
from .units import to_base


def visible_entries():
    # Hidden entries (after a report) are never listed for normal users.
    return CraftEntry.objects.filter(is_hidden=False).select_related("craft_type", "owner")


def home(request):
    """The start page: what the archive is, a search box, the craft types and the newest entries."""
    entries = visible_entries()
    craft_types = CraftType.objects.annotate(
        entry_count=Count("entries", filter=Q(entries__is_hidden=False))
    ).order_by("-entry_count", "name")
    context = {
        "entries": entries.prefetch_related("images", "colors")[:9],
        "craft_types": craft_types[:8],
        "stats": {
            "entries": entries.count(),
            "craft_types": CraftType.objects.count(),
            "places": entries.exclude(place_name="").values("place_name").distinct().count(),
            "people": User.objects.filter(entries__is_hidden=False).distinct().count(),
        },
    }
    return render(request, "archive/home.html", context)


def csrf_failure(request, reason=""):
    """
    Django's own CSRF page is technical and in English ("403 CSRF verification
    failed"). A tester saw it when the login form had been open for a long
    time. This page says what happened and what to do.
    """
    return render(request, "archive/csrf_failure.html", status=403)


def signup(request):
    """US-01: a visitor creates an account and is logged in right away."""
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome, {user.username}! Your account is ready.")
            return redirect("home")
    else:
        form = SignUpForm()
    return render(request, "registration/signup.html", {"form": form})


# ---------- Adding, editing and deleting entries ----------


@login_required
def choose_craft_type(request):
    """
    Step 1 of adding an entry: pick the craft type.
    I show the tree as Domain > Family > Craft Type so it matches the wiki.
    """
    domains = Category.objects.filter(parent=None).prefetch_related("children__craft_types")
    # I only show families that have craft types. Empty families made the
    # page long on a phone and the user had to scroll past "No craft types yet".
    tree = []
    for domain in domains:
        families = [family for family in domain.children.all() if family.craft_types.all()]
        if families:
            tree.append((domain, families))
    # Craft types without a family (allowed since the demo feedback).
    others = CraftType.objects.filter(category=None)
    return render(request, "archive/choose_type.html", {"tree": tree, "others": others})


def save_entry(form, entry, user, parts=None, image_infos=None):
    """
    Saves an entry from a valid EntryForm. I use it for adding and for
    editing, so the saving logic is only written once. "parts" and
    "image_infos" are the formsets for the parts and for the photo texts.
    """
    data = form.cleaned_data
    entry.title = data["title"]
    entry.latitude = data["latitude"]
    entry.longitude = data["longitude"]
    entry.place_name = data["place_name"]
    entry.personal_story = data["personal_story"]
    entry.video_url = data.get("video_url", "")
    entry.has_parts = bool(data.get("has_parts"))
    if entry.pk is None:
        entry.owner = user
        entry.craft_type = form.craft_type

    # transaction.atomic: if something fails in the middle, nothing is saved.
    with transaction.atomic():
        entry.save()
        entry.colors.set(data["colors"])

        tags = [Tag.objects.get_or_create(name=name)[0] for name in data["tags"]]
        entry.tags.set(tags)

        # I delete the old values and write them again. It is simple and the
        # number of fields per entry is small.
        entry.values.all().delete()
        for definition, number, text in form.attribute_values():
            AttributeValue.objects.create(entry=entry, definition=definition, number=number, text=text)

        if image_infos is not None:
            image_infos.instance = entry
            image_infos.save()
        for image in data["images"]:
            EntryImage.objects.create(
                entry=entry,
                image=image,
                # Without a text, the title is a better alt text than nothing.
                alt_text=data.get("image_alt_text") or entry.title,
                taken_on=data.get("image_taken_on"),
            )

        if parts is not None:
            parts.instance = entry
            if entry.has_parts:
                parts.save()
            else:
                # "As one object": the parts of an earlier version go away.
                entry.parts.all().delete()
    return entry


def name_lists():
    """The names for the suggestions in the part forms (HTML datalist)."""
    return {
        "material_names": Material.objects.values_list("name", flat=True),
        "technique_names": Technique.objects.values_list("name", flat=True),
    }


def forms_are_valid(form, parts, image_infos=None):
    # The part forms only count when the user chose "by its parts".
    ok = form.is_valid()
    if form.data.get("has_parts") in ("True", "true", "1"):
        ok = parts.is_valid() and ok
    if image_infos is not None:
        ok = image_infos.is_valid() and ok
    return ok


@login_required
def add_entry(request, type_id):
    """US-02 and US-03: fill in the fields of the chosen craft type and drop a pin."""
    craft_type = get_object_or_404(CraftType, pk=type_id)
    if request.method == "POST":
        form = EntryForm(request.POST, request.FILES, craft_type=craft_type)
        parts = PartFormSet(request.POST, instance=CraftEntry(), prefix="parts")
        if forms_are_valid(form, parts):
            entry = save_entry(form, CraftEntry(), request.user, parts=parts)
            messages.success(request, "Your entry is saved.")
            return redirect(entry)
        messages.error(request, "Please fix the fields marked in red.")
    else:
        form = EntryForm(craft_type=craft_type)
        parts = PartFormSet(instance=CraftEntry(), prefix="parts")
    return render(
        request,
        "archive/entry_form.html",
        {"form": form, "parts": parts, "craft_type": craft_type, **name_lists()},
    )


@login_required
def edit_entry(request, pk):
    """FR-3.8: only the owner can edit an entry."""
    entry = get_object_or_404(CraftEntry, pk=pk)
    if entry.owner != request.user:
        return HttpResponseForbidden("You can only edit your own entries.")

    if request.method == "POST":
        form = EntryForm(request.POST, request.FILES, craft_type=entry.craft_type, entry=entry)
        parts = PartFormSet(request.POST, instance=entry, prefix="parts")
        # The photo part is only on the page when the entry has photos.
        image_infos = None
        if "photos-TOTAL_FORMS" in request.POST:
            image_infos = ImageInfoFormSet(request.POST, instance=entry, prefix="photos")
        if forms_are_valid(form, parts, image_infos):
            save_entry(form, entry, request.user, parts=parts, image_infos=image_infos)
            messages.success(request, "Your changes are saved.")
            return redirect(entry)
        messages.error(request, "Please fix the fields marked in red.")
    else:
        form = EntryForm(craft_type=entry.craft_type, entry=entry)
        parts = PartFormSet(instance=entry, prefix="parts")
        image_infos = ImageInfoFormSet(instance=entry, prefix="photos")
    return render(
        request,
        "archive/entry_form.html",
        {
            "form": form,
            "parts": parts,
            "image_infos": image_infos,
            "craft_type": entry.craft_type,
            "entry": entry,
            **name_lists(),
        },
    )


@login_required
def delete_entry(request, pk):
    """FR-3.8: only the owner can delete. I ask once more before deleting."""
    entry = get_object_or_404(CraftEntry, pk=pk)
    if entry.owner != request.user:
        return HttpResponseForbidden("You can only delete your own entries.")
    if request.method == "POST":
        entry.delete()
        messages.success(request, "The entry is deleted.")
        return redirect("profile", username=request.user.username)
    return render(request, "archive/entry_confirm_delete.html", {"entry": entry})


def entry_detail(request, pk):
    """US-04: everyone can see an entry, with a caption under the photo."""
    entry = get_object_or_404(
        CraftEntry.objects.select_related("craft_type__category__parent", "owner"), pk=pk
    )
    # UC-05 alternative flow: a hidden entry is "not available", except for the admin.
    if entry.is_hidden and not request.user.is_staff:
        return render(request, "archive/not_available.html", status=404)
    context = {
        "entry": entry,
        "comments": entry.comments.select_related("author"),
        "parts": entry.parts.prefetch_related("materials", "techniques", "colors") if entry.has_parts else [],
        "stories": entry.stories.select_related("author"),
        # Everybody but the owner can add a story. The owner has the personal story.
        "story_form": StoryForm() if request.user.is_authenticated and request.user != entry.owner else None,
        "is_saved": request.user.is_authenticated and entry.favorites.filter(user=request.user).exists(),
        "saved_count": entry.favorites.count(),
        # The comment box is only for logged-in users (FR-8.1).
        "comment_form": CommentForm() if request.user.is_authenticated and request.user != entry.owner else None,
        # Other entries of the same craft type, so a visitor can go on exploring.
        "related": visible_entries()
        .filter(craft_type=entry.craft_type)
        .exclude(pk=entry.pk)
        .prefetch_related("images")[:3],
    }
    return render(request, "archive/entry_detail.html", context)


# ---------- Comments ----------


@login_required
@require_POST
def add_comment(request, pk):
    """FR-8.1: a logged-in user writes a comment under an entry."""
    entry = get_object_or_404(CraftEntry, pk=pk)
    # Nobody can comment on an entry that the admin has hidden.
    if entry.is_hidden:
        raise Http404
    # Demo feedback: comments are for other people. The owner tells their own
    # side in the personal story, not in a comment under their own entry.
    if entry.owner == request.user:
        messages.error(request, "You cannot comment on your own entry. You can edit its story instead.")
        return redirect(entry.get_absolute_url() + "#comments")
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.entry = entry
        comment.author = request.user
        comment.save()
        messages.success(request, "Your comment is added.")
    else:
        messages.error(request, "The comment is empty.")
    # "#comments" brings the user back down to the comments, not to the top of the page.
    return redirect(entry.get_absolute_url() + "#comments")


@login_required
@require_POST
def delete_comment(request, pk):
    """The author or the admin deletes a comment."""
    comment = get_object_or_404(Comment, pk=pk)
    if not comment.can_be_deleted_by(request.user):
        return HttpResponseForbidden("You can only delete your own comments.")
    entry = comment.entry
    comment.delete()
    messages.success(request, "The comment is deleted.")
    return redirect(entry.get_absolute_url() + "#comments")


# ---------- Saved entries ----------


@login_required
@require_POST
def toggle_favorite(request, pk):
    """Save an entry to find it again, or remove it from the saved entries."""
    entry = get_object_or_404(CraftEntry, pk=pk, is_hidden=False)
    favorite, created = Favorite.objects.get_or_create(user=request.user, entry=entry)
    if created:
        messages.success(request, "Saved. You find your saved entries on your profile.")
    else:
        favorite.delete()
        messages.info(request, "Removed from your saved entries.")
    return redirect(entry)


# ---------- Stories from other users ----------


@login_required
@require_POST
def add_story(request, pk):
    """Demo feedback: other people can also tell a story about an object."""
    entry = get_object_or_404(CraftEntry, pk=pk, is_hidden=False)
    if entry.owner == request.user:
        messages.error(request, "This is your entry. You can edit its story instead.")
        return redirect(entry.get_absolute_url() + "#stories")
    form = StoryForm(request.POST)
    if form.is_valid():
        story = form.save(commit=False)
        story.entry = entry
        story.author = request.user
        story.save()
        messages.success(request, "Thank you, your story is added.")
    else:
        messages.error(request, " ".join(form.errors.get("text", ["The story is not valid."])))
    return redirect(entry.get_absolute_url() + "#stories")


@login_required
@require_POST
def delete_story(request, pk):
    """The author or the admin deletes a story, like a comment."""
    story = get_object_or_404(Story, pk=pk)
    if story.author != request.user and not request.user.is_staff:
        return HttpResponseForbidden("You can only delete your own stories.")
    entry = story.entry
    story.delete()
    messages.success(request, "The story is deleted.")
    return redirect(entry.get_absolute_url() + "#stories")


def stories(request):
    """
    All stories on one page, newest first: the owners' personal stories and
    the stories of other users. A reader can follow a story to its object.
    """
    items = []
    for entry in visible_entries().exclude(personal_story="").prefetch_related("images"):
        items.append({"entry": entry, "author": entry.owner, "text": entry.personal_story, "date": entry.created_at, "own": True})
    for story in Story.objects.filter(entry__is_hidden=False).select_related("entry__craft_type", "author"):
        items.append({"entry": story.entry, "author": story.author, "text": story.text, "date": story.created_at, "own": False})
    items.sort(key=lambda item: item["date"], reverse=True)
    page = Paginator(items, 10).get_page(request.GET.get("page"))
    return render(request, "archive/stories.html", {"page": page})


# ---------- Defining a new craft type ----------


@login_required
def define_craft_type(request):
    """US-05: a user defines a new craft type with its fields and units."""
    if request.method == "POST":
        form = CraftTypeForm(request.POST)
        formset = AttributeFormSet(request.POST, prefix="fields")
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                craft_type = form.save(commit=False)
                craft_type.created_by = request.user
                craft_type.save()
                formset.instance = craft_type
                definitions = formset.save(commit=False)
                for order, definition in enumerate(definitions):
                    definition.order = order
                    definition.save()
            messages.success(request, f'"{craft_type.name}" is ready. Now you can add an entry of this type.')
            return redirect("add_entry", type_id=craft_type.id)
        messages.error(request, "Please fix the fields marked in red.")
    else:
        form = CraftTypeForm()
        formset = AttributeFormSet(prefix="fields")
    return render(request, "archive/craft_type_form.html", {"form": form, "formset": formset})


def similar_craft_types(request):
    """
    A small JSON answer for the craft type form. While the user types the
    name, the page asks this URL for similar existing names.
    """
    name = request.GET.get("name", "")
    names = CraftType.objects.values_list("name", flat=True)
    return JsonResponse({"similar": similar_names(name, names)})


def tag_suggestions(request):
    """
    US-06: tags that start with what the user typed, with how many entries
    use them, for example: kayseri (42 entries).
    """
    text = request.GET.get("q", "").strip().lower()
    if len(text) < 2:
        return JsonResponse({"tags": []})
    tags = (
        Tag.objects.filter(name__istartswith=text)
        .annotate(count=Count("entries"))
        .order_by("-count", "name")[:8]
    )
    return JsonResponse({"tags": [{"name": t.name, "count": t.count} for t in tags]})


# ---------- Browsing, search and the map ----------


def browse(request):
    """US-07: Domain > Family > Craft Type, each type with its number of entries."""
    domains = Category.objects.filter(parent=None).prefetch_related("children")
    counted_types = CraftType.objects.annotate(
        entry_count=Count("entries", filter=Q(entries__is_hidden=False))
    )
    # I group the counted types by their family so the template stays simple.
    types_by_family = {}
    for craft_type in counted_types:
        types_by_family.setdefault(craft_type.category_id, []).append(craft_type)
    tree = []
    for domain in domains:
        families = [(family, types_by_family.get(family.id, [])) for family in domain.children.all()]
        tree.append((domain, families))
    # Craft types without a family are shown in their own group at the end.
    others = [t for t in counted_types if t.category_id is None]
    return render(request, "archive/browse.html", {"tree": tree, "others": others})


def entry_list(request):
    """US-08: keyword search plus filters. Filters can be combined."""
    form = FilterForm(request.GET or None)
    entries = visible_entries()

    if form.is_valid():
        data = form.cleaned_data
        if data["q"]:
            q = data["q"]
            entries = entries.filter(
                Q(title__icontains=q)
                | Q(craft_type__name__icontains=q)
                | Q(tags__name__icontains=q)
                | Q(place_name__icontains=q)
            )
        if data["craft_type"]:
            entries = entries.filter(craft_type=data["craft_type"])
        if data["color"]:
            entries = entries.filter(colors=data["color"])
        if data["tag"]:
            entries = entries.filter(tags__name=data["tag"])
        if data["place"]:
            entries = entries.filter(place_name__icontains=data["place"].strip())
        if data["area"]:
            # The visible part of the map: only the pins inside the box.
            south, west, north, east = data["area"]
            entries = entries.filter(latitude__gte=south, latitude__lte=north)
            if west <= east:
                entries = entries.filter(longitude__gte=west, longitude__lte=east)
            else:
                # The box crosses the 180th meridian (not in Turkey, but correct).
                entries = entries.filter(Q(longitude__gte=west) | Q(longitude__lte=east))

        # One filter call per field. Each filter() looks at its own value row.
        for definition, kind in form.attribute_filters:
            if kind == "measurement":
                unit = data.get(f"unit_{definition.id}") or definition.unit
                low = data.get(f"min_{definition.id}")
                high = data.get(f"max_{definition.id}")
                # 1 m and 100 cm are the same, because I compare base units.
                if low is not None:
                    entries = entries.filter(
                        values__definition=definition, values__number__gte=to_base(low, unit)
                    )
                if high is not None:
                    entries = entries.filter(
                        values__definition=definition, values__number__lte=to_base(high, unit)
                    )
            else:
                chosen = data.get(f"val_{definition.id}")
                if chosen:
                    if definition.data_type == AttributeDefinition.MULTIPLE:
                        # Multiple choice values are saved like "|red|indigo|".
                        entries = entries.filter(
                            values__definition=definition, values__text__contains=f"|{chosen}|"
                        )
                    else:
                        entries = entries.filter(values__definition=definition, values__text=chosen)

    # distinct(): the joins above can return the same entry twice.
    entries = entries.distinct()
    page = Paginator(entries, 12).get_page(request.GET.get("page"))

    # The other GET values without "page", for the next and previous links.
    query = request.GET.copy()
    query.pop("page", None)
    return render(
        request,
        "archive/entry_list.html",
        {"form": form, "page": page, "query": query.urlencode()},
    )


def map_view(request):
    """FR-5.2: all entries as pins on one map."""
    points = [
        {
            "id": e.id,
            "title": e.title,
            "type": e.craft_type.name,
            "place": e.place_name,
            "lat": e.latitude,
            "lng": e.longitude,
            "url": e.get_absolute_url(),
        }
        for e in visible_entries()
    ]
    return render(request, "archive/map.html", {"points": points})


def profile(request, username):
    """FR-1.3: the entries and craft types of one user."""
    person = get_object_or_404(User, username=username)
    entries = visible_entries().filter(owner=person)
    if request.user == person:
        # On my own profile I also see my hidden entries.
        entries = CraftEntry.objects.filter(owner=person)
    # Saved entries are private: only on my own profile.
    saved = []
    if request.user == person:
        saved = [f.entry for f in person.favorites.filter(entry__is_hidden=False).select_related("entry__craft_type")]
    return render(
        request,
        "archive/profile.html",
        {
            "person": person,
            "entries": entries,
            "craft_types": CraftType.objects.filter(created_by=person),
            "saved": saved,
            "stories": person.stories.filter(entry__is_hidden=False).select_related("entry"),
        },
    )


# ---------- JSON export (NFR-8) ----------


def entry_json(request, pk):
    entry = get_object_or_404(visible_entries(), pk=pk)
    return JsonResponse(entry.to_dict(), json_dumps_params={"ensure_ascii": False, "indent": 2})


def export_json(request):
    data = [e.to_dict() for e in visible_entries().prefetch_related("values__definition", "colors", "tags")]
    return JsonResponse(data, safe=False, json_dumps_params={"ensure_ascii": False, "indent": 2})


# ---------- Reports (only the admin sees them) ----------

REPORTABLE = {
    # kind in the URL -> (model, field name on Report)
    "entry": (CraftEntry, "entry"),
    "type": (CraftType, "craft_type"),
    "tag": (Tag, "tag"),
}


@login_required
def report_content(request, kind, pk):
    """
    US-09: a logged in user reports wrong or meaningless data.
    The report goes only to the admin and does not change anything by itself.
    """
    if kind not in REPORTABLE:
        raise Http404
    model, field = REPORTABLE[kind]
    target = get_object_or_404(model, pk=pk)

    # After reporting I send the user back to the page of the reported thing.
    if kind == "entry":
        back = target.get_absolute_url()
    elif kind == "type":
        back = f"/entries/?craft_type={target.pk}"
    else:
        back = "/entries/?tag=" + quote(target.name)

    # UC-09 alternative flow: the same user cannot report the same thing twice.
    already = Report.objects.filter(reporter=request.user, **{field: target}, status=Report.OPEN)
    if already.exists():
        messages.info(request, "You already reported this. The admin will look at it.")
        return redirect(back)

    if request.method == "POST":
        form = ReportForm(request.POST)
        if form.is_valid():
            Report.objects.create(
                reporter=request.user,
                reason=form.cleaned_data["reason"],
                details=form.cleaned_data["details"],
                **{field: target},
            )
            messages.success(request, "Thank you. Your report was sent to the admin.")
            return redirect(back)
    else:
        form = ReportForm()
    return render(request, "archive/report_form.html", {"form": form, "target": target, "kind": kind})


@staff_member_required
def report_queue(request):
    """US-10: the admin sees the open reports, oldest first."""
    reports = Report.objects.filter(status=Report.OPEN).select_related(
        "reporter", "entry", "craft_type", "tag"
    )
    return render(request, "archive/report_queue.html", {"reports": reports})


@staff_member_required
@require_POST
def resolve_report(request, pk):
    """
    The admin decides what to do. UC-10 alternative flow: all open reports
    about the same thing are resolved together.
    """
    report = get_object_or_404(Report, pk=pk)
    action = request.POST.get("action")
    same_target = Report.objects.filter(
        status=Report.OPEN, entry=report.entry, craft_type=report.craft_type, tag=report.tag
    )

    if action == "hide" and report.entry:
        report.entry.is_hidden = True
        report.entry.save()
    elif action == "delete" and report.entry:
        # Deleting the entry also deletes its reports (on_delete=CASCADE).
        report.entry.delete()
        messages.success(request, "The entry is deleted.")
        return redirect("report_queue")
    elif action == "delete" and report.tag:
        report.tag.delete()
        messages.success(request, "The tag is deleted.")
        return redirect("report_queue")
    elif action != "dismiss":
        messages.error(request, "Unknown action.")
        return redirect("report_queue")

    same_target.update(status=Report.RESOLVED, admin_action=action)
    messages.success(request, "The report is resolved.")
    return redirect("report_queue")


def media_file(request, name):
    """
    Sends an uploaded photo from the database (see storage.py).
    The file name never changes, so the browser can keep it for a day.
    """
    stored = get_object_or_404(StoredFile, name=name)
    response = HttpResponse(bytes(stored.content), content_type=stored.content_type)
    response["Content-Length"] = stored.size
    response["Cache-Control"] = "public, max-age=86400"
    return response

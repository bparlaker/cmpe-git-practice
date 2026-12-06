"""
python manage.py load_world_demo_data demo/world.json

Loads a big set of demo entries from a JSON file: crafts from many countries,
with stories, comments, other people's stories and a few reports. The texts
and users are made up for the demo (see docs/demo-data.md).

Every entry gets a real photo from Wikimedia Commons. The command asks the
Commons API for the photo, its author and its licence, makes the photo
smaller and saves the credit next to it, so the entry page can show who made
the photo. An entry is only created when its photo could be downloaded.

It is safe to run again: users, craft types and entries that already exist
are skipped, so every run only adds what is missing. It stops after
"--minutes", the next run goes on.
"""

import io
import json
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from PIL import Image

from archive.models import AttributeDefinition as A
from archive.models import (
    AttributeValue,
    Category,
    Color,
    Comment,
    CraftEntry,
    CraftType,
    EntryImage,
    EntryPart,
    Material,
    Report,
    Story,
    Tag,
    Technique,
    Tool,
)
from archive.periods import period_year
from archive.units import to_base

API = "https://commons.wikimedia.org/w/api.php"
# Wikimedia asks every program to say who it is.
USER_AGENT = "LocalArtArchive/0.9 (student project; https://github.com/bparlaker/cmpe-git-practice)"
# Only photos that can be reused with a credit.
FREE_LICENCES = ("cc0", "cc by", "cc-by", "public domain", "pd", "no restrictions")
TYPE_CODES = {"m": A.MEASUREMENT, "s": A.SINGLE, "mc": A.MULTIPLE, "yn": A.YES_NO, "p": A.PERIOD}


def get(url, tries=3):
    """Downloads a URL. Waits and tries again when the server says "too many requests"."""
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read()
        except Exception:
            time.sleep(3 * (attempt + 1))
    return None


def plain(html):
    """The author on Commons is HTML, I only keep the text."""
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html or "")).strip()


def fetch_photo(photo):
    """
    Returns (jpeg bytes, credit, page url) for a Commons photo, or None.
    "photo" is the page id (a number) or the title ("File:...") on Commons.
    """
    params = {
        "action": "query",
        "format": "json",
        "prop": "imageinfo",
        "iiprop": "url|extmetadata",
        "iiurlwidth": "960",
    }
    if isinstance(photo, int):
        params["pageids"] = str(photo)
    else:
        params["titles"] = photo
    raw = get(API + "?" + urllib.parse.urlencode(params))
    if raw is None:
        return None
    pages = json.loads(raw).get("query", {}).get("pages", {})
    info = next(iter(pages.values()), {}).get("imageinfo")
    if not info:
        return None
    info = info[0]
    meta = info.get("extmetadata", {})
    licence = plain(meta.get("LicenseShortName", {}).get("value", ""))
    if not licence.lower().startswith(FREE_LICENCES):
        return None
    data = get(info.get("thumburl") or info["url"])
    if data is None:
        return None
    try:
        image = Image.open(io.BytesIO(data)).convert("RGB")
    except Exception:
        return None
    image.thumbnail((1000, 1000))
    out = io.BytesIO()
    image.save(out, "JPEG", quality=82)
    author = plain(meta.get("Artist", {}).get("value", ""))[:120] or "unknown author"
    credit = f"{author}, {licence}, via Wikimedia Commons"
    return out.getvalue(), credit[:300], info.get("descriptionurl", "")


def guess_colors(jpeg, how_many=3):
    """
    The main colors of the photo, as names from my color palette. I make the
    photo tiny, count the nearest palette color of every pixel and take the
    most frequent ones. So the colors of a demo entry fit its photo.
    """
    palette = []
    for color in Color.objects.all():
        code = color.hex_code.lstrip("#")
        palette.append((color, tuple(int(code[i : i + 2], 16) for i in (0, 2, 4))))
    if not palette:
        return []
    image = Image.open(io.BytesIO(jpeg)).convert("RGB").resize((24, 24))
    counts = {}
    for pixel in image.getdata():
        nearest = min(palette, key=lambda item: sum((a - b) ** 2 for a, b in zip(item[1], pixel)))[0]
        counts[nearest] = counts.get(nearest, 0) + 1
    ordered = sorted(counts, key=counts.get, reverse=True)
    return ordered[:how_many]


class Command(BaseCommand):
    help = "Loads the big demo data set (entries with photos from Wikimedia Commons)."

    def add_arguments(self, parser):
        parser.add_argument("path")
        parser.add_argument("--minutes", type=float, default=8)

    def user(self, name):
        user, created = User.objects.get_or_create(username=name)
        if created:
            # Demo users cannot log in.
            user.set_unusable_password()
            user.save()
        return user

    def craft_type(self, data):
        family = Category.objects.filter(name=data.get("family") or "", parent__isnull=False).first()
        if family is None and data.get("family") and data.get("domain"):
            # A family (and domain) that is not in the tree yet is created.
            domain, _ = Category.objects.get_or_create(name=data["domain"], parent=None)
            family = Category.objects.create(name=data["family"], parent=domain)
        craft_type, created = CraftType.objects.get_or_create(
            name=data["name"],
            defaults={
                "category": family,
                "description": data.get("description", ""),
                "still_practiced": data.get("still", "unknown"),
                "is_predefined": True,
            },
        )
        if created:
            for order, field in enumerate(data["fields"]):
                name, code, unit, choices, required, caption = (list(field) + ["", [], False, False])[:6]
                A.objects.create(
                    craft_type=craft_type,
                    name=name,
                    data_type=TYPE_CODES[code],
                    unit=unit,
                    allowed_values="\n".join(choices),
                    required=bool(required),
                    show_in_caption=bool(caption),
                    order=order,
                )
        return craft_type

    @transaction.atomic
    def add_entry(self, data, photo, number):
        jpeg, credit, source_url = photo
        craft_type = CraftType.objects.get(name=data["type"])
        entry = CraftEntry.objects.create(
            title=data["title"],
            craft_type=craft_type,
            owner=self.user(data["owner"]),
            place_name=data.get("place", ""),
            latitude=data["lat"],
            longitude=data["lng"],
            personal_story=data.get("story", ""),
        )
        definitions = {d.name: d for d in craft_type.attributes.all()}
        for name, value in data.get("values", {}).items():
            d = definitions.get(name)
            if d is None:
                continue
            if d.data_type == A.MEASUREMENT:
                number_value, unit = value if isinstance(value, list) else (value, d.unit)
                AttributeValue.objects.create(entry=entry, definition=d, number=to_base(number_value, unit))
            elif d.data_type == A.MULTIPLE:
                values = value if isinstance(value, list) else [value]
                AttributeValue.objects.create(entry=entry, definition=d, text="|" + "|".join(values) + "|")
            elif d.data_type == A.PERIOD:
                AttributeValue.objects.create(entry=entry, definition=d, text=str(value), number=period_year(str(value)))
            else:
                AttributeValue.objects.create(entry=entry, definition=d, text=str(value))

        for order, item in enumerate(data.get("parts", [])):
            part = EntryPart.objects.create(
                entry=entry,
                name=item["name"],
                piece_count=item.get("count", 1),
                width=item.get("width"),
                length=item.get("length"),
                depth=item.get("depth"),
                diameter=item.get("diameter"),
                patterns=item.get("patterns", ""),
                order=order,
            )
            part.materials.set([Material.objects.get_or_create(name=n)[0] for n in item.get("materials", [])])
            part.techniques.set([Technique.objects.get_or_create(name=n)[0] for n in item.get("techniques", [])])
            part.tools.set([Tool.objects.get_or_create(name=n)[0] for n in item.get("tools", [])])
        if data.get("parts"):
            entry.has_parts = True
            entry.save(update_fields=["has_parts"])

        if data.get("colors"):
            entry.colors.set(Color.objects.filter(name__in=data["colors"]))
        else:
            entry.colors.set(guess_colors(jpeg))
        entry.tags.set([Tag.objects.get_or_create(name=t.strip().lower())[0] for t in data.get("tags", [])])

        image = EntryImage(
            entry=entry, alt_text=data.get("alt") or data["title"], credit=credit, source_url=source_url
        )
        image.image.save(f"world_{number:04d}.jpg", ContentFile(jpeg), save=True)

        # The entries should not all be "added today": the date comes from the
        # file, comments and stories follow a few days later.
        when = timezone.make_aware(datetime.strptime(data.get("date", "2026-11-01"), "%Y-%m-%d")) + timedelta(
            hours=9 + number % 11, minutes=(number * 7) % 60
        )
        CraftEntry.objects.filter(pk=entry.pk).update(created_at=when)
        for i, (name, text) in enumerate(data.get("comments", []), start=1):
            comment = Comment.objects.create(entry=entry, author=self.user(name), text=text)
            Comment.objects.filter(pk=comment.pk).update(created_at=when + timedelta(days=i, hours=i * 3))
        for i, (name, text) in enumerate(data.get("stories", []), start=2):
            story = Story.objects.create(entry=entry, author=self.user(name), text=text)
            Story.objects.filter(pk=story.pk).update(created_at=when + timedelta(days=i * 2))
        for name, reason, details in data.get("reports", []):
            Report.objects.create(reporter=self.user(name), entry=entry, reason=reason, details=details)
        return entry

    def handle(self, *args, **options):
        path = Path(options["path"])
        if not path.exists():
            self.stdout.write(f"No demo data file at {path}, nothing to do.")
            return
        data = json.loads(path.read_text(encoding="utf-8"))
        deadline = time.time() + options["minutes"] * 60

        for name in data.get("users", []):
            self.user(name)
        for craft_type in data.get("craft_types", []):
            self.craft_type(craft_type)

        added = skipped = failed = 0
        for number, item in enumerate(data.get("entries", []), start=1):
            if CraftEntry.objects.filter(title=item["title"], owner__username=item["owner"]).exists():
                skipped += 1
                continue
            if time.time() > deadline:
                self.stdout.write("Time is up, the next run goes on.")
                break
            photo = fetch_photo(item["photo"])
            if photo is None:
                failed += 1
                continue
            try:
                self.add_entry(item, photo, number)
                added += 1
            except Exception as error:  # one broken entry must not stop the others
                failed += 1
                self.stdout.write(f"  could not add {item.get('title')}: {error}")
            # Be polite to Wikimedia: not more than about two photos per second.
            time.sleep(0.4)

        if options["verbosity"] > 0:
            self.stdout.write(
                self.style.SUCCESS(f"World demo data: {added} added, {skipped} already there, {failed} without photo.")
            )

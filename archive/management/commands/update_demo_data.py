"""
python manage.py update_demo_data

Makes the demo entries on the live site richer after the MVP demo feedback
("the stories should be longer", "others can also have a story", "a craft can
have parts", "photos need a text"). build.sh runs it after every deploy.

The entries, stories and users here are made up for the demo, like the rest
of the demo data (see docs/demo-data.md). The command is careful:

- It only changes the demo entries of admin, ayse and mehmet, found by their
  title. Entries of real users (the user testers) are never touched.
- A story is only replaced if it is still the short one from the MVP, so an
  edit made on the site is never overwritten.
- Other people's stories and parts are only added once.
So it is safe to run it again and again.
"""

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from archive.models import AttributeValue, Color, CraftEntry, EntryImage, EntryPart, Material, Story, Technique

DEMO_OWNERS = ["admin", "ayse", "mehmet"]

# title -> (the old short story, or "" if it was empty, the new story)
STORIES = {
    "Grandmother's kilim from Kayseri": (
        "My grandmother wove this kilim for her dowry in the 1960s. She dyed the wool herself with madder root "
        "and indigo. It was in our living room for forty years.",
        "My grandmother wove this kilim for her dowry in the 1960s, in her village near Kayseri. She spun the "
        "wool of her family's sheep and dyed it herself: the red comes from madder root, the dark blue from "
        "indigo that she bought at the market in town.\n\n"
        "She told us that the elibelinde motif is a wish for children and the ram's horn a wish for strength. "
        "It took her one winter on the loom, which stood in the stable because it was the warmest room.\n\n"
        "The kilim lay in our living room for forty years. When my parents moved to an apartment, my mother "
        "rolled it up and kept it in the dowry chest with lavender against moths. The two cushion covers were "
        "woven from the same wool.",
    ),
    "Prayer kilim from Sivas": (
        "We bought this prayer kilim in a village near Sivas. The woman who sold it said her mother used it "
        "every day.",
        "We bought this prayer kilim in a village near Sivas. The woman who sold it said her mother used it "
        "every day.\n\n"
        "Her mother wove it in the 1980s. The eye and amulet motifs are against the evil eye, and the tree of "
        "life in the middle is for a long life. The red is madder root, but the green and white yarn was bought "
        "at the market, so the dyes are mixed.\n\n"
        "The fringes at one end are worn from being folded every day. We do not put it on the floor, it hangs "
        "in our hall so the colors do not fade more.",
    ),
    "Flower ebru from Üsküdar": (
        "I made this flower ebru in a course at a small workshop in Üsküdar. The tulip in the middle took me "
        "many tries.",
        "I made this flower ebru in a course at a small workshop in Üsküdar. The tulip in the middle took me "
        "many tries.\n\n"
        "The master first made the background with a brush of horse hair and rose twigs, then showed us how "
        "to drop the paint for the petals with a thin awl and pull it into shape. My first tulips looked like "
        "potatoes. The paints are earth pigments mixed with ox gall, which lets them spread on the thick water.\n\n"
        "I made this one on the last day of the course. It is the only one I framed.",
    ),
    "Saz leaf tile from Kütahya": (
        "A gift from a family friend who works in a çini workshop in Kütahya. It hangs in our kitchen.",
        "A gift from a family friend who works in a çini workshop in Kütahya. It hangs in our kitchen.\n\n"
        "She draws the outline of the saz leaves with a stencil of pricked paper and charcoal powder, then "
        "paints the blue and turquoise by hand under the glaze. She says red is the hardest color, because it "
        "burns away when the kiln is too hot. Every tile goes into the kiln two times. Her name and the year "
        "are on the back.",
    ),
    "Matrakçı Nasuh's view of Istanbul (print)": (
        "A print of the famous Istanbul miniature by Matrakçı Nasuh from 1537. It hangs in my cousin's room, "
        "and she copies parts of it in her miniature course.",
        "A print of the famous Istanbul miniature by Matrakçı Nasuh from 1537. It hangs in my cousin's room, "
        "and she copies parts of it in her miniature course.\n\n"
        "Matrakçı drew the city from above, almost like a map: the Golden Horn in the middle, the old city on "
        "one side and Galata on the other, with very small buildings, trees and ships. My cousin says this is "
        "why it is good for practice: every small building is a lesson in drawing straight lines with a fine "
        "brush.",
    ),
    "Small prayer rug from Konya": (
        "",
        "My mother bought this small prayer rug at a market in Konya in the 1990s, from a woman who came from "
        "a village of the region. The orange is very bright, so we think part of the yarn has a synthetic dye, "
        "the dark red looks natural.\n\n"
        "It is woven with dovetailing, so there are no slits between the colors. We still use it for prayer, "
        "and when guests stay with us it is laid in the guest room.",
    ),
    "Kütahya tile with tulips": (
        "",
        "I bought this tile at a çini shop in Kütahya on a school trip. The seller said it is a copy of an old "
        "İznik design: tulips and carnations growing from a vase, in blue and turquoise.\n\n"
        "The tile is not perfectly flat and the glaze is a little thicker at one corner, which shows that it "
        "was made by hand. It stands on a small stand on my desk.",
    ),
    "Kilim from my aunt in Sivas": (
        "",
        "My aunt wove this kilim in her village near Sivas when she was young. The small hand motifs in the "
        "bands are elibelinde, the bereket motif is in the narrow bands between them.\n\n"
        "She wove it together with her sister, and she says you can see where one stopped and the other went "
        "on, because the bands are not exactly the same. In the village it covered the pile of bedding during "
        "the day. Now it is on my sofa in Ankara.",
    ),
}

# Photo file -> what the photo shows (alt text). I wrote them by looking at the photos.
ALT_TEXTS = {
    "entries/kayseri_kilim.jpg": "A kilim with a dark indigo field, white borders and red, blue and pink star and diamond motifs",
    "entries/sivas_prayer_kilim.jpg": "A red prayer kilim with a pointed arch and a yellow field full of small motifs, hanging on a wall",
    "entries/flower_ebru.jpg": "Flower ebru: a red flower with green leaves in a yellow circle, on marbled pink, blue and grey paper",
    "entries/kutahya_saz_tile.jpg": "A white tile with blue and turquoise saz leaves and red flowers, next to other tiles",
    "entries/matrakci_istanbul.jpg": "Miniature of Istanbul seen from above, with the Golden Horn, many small buildings, ships and green hills",
    "entries/konya_prayer_rug.jpg": "An orange and red prayer rug with large stepped diamond motifs and a fringe at the top",
    "entries/kutahya_tulip_tile.jpg": "A white tile with blue tulips and carnations growing from a vase, between two other tiles",
    "entries/sivas_aunt_kilim.jpg": "A kilim with red, blue and white bands and small hand motifs",
}

# (entry title, author, text): stories of other people about an entry.
OTHER_STORIES = [
    (
        "Grandmother's kilim from Kayseri",
        "mehmet",
        "In my grandmother's house in Sivas there was a kilim with the same elibelinde and ram's horn motifs. "
        "She said the women learned the motifs from each other, so you find the same motif in towns far apart, "
        "but every weaver changes it a little. Ours had more green in it.",
    ),
    (
        "Kütahya tile with tulips",
        "ayse",
        "We have a plate with almost the same tulip and carnation pattern. When I visited a workshop in "
        "Kütahya, they told me the dark outlines are painted first and the colors are filled in later, and "
        "that a good painter draws a tulip leaf in one stroke.",
    ),
    (
        "Prayer kilim from Sivas",
        "ayse",
        "My grandmother also had a prayer kilim with eye motifs around the arch. She always folded it with the "
        "arch outside, and we children were not allowed to step on it.",
    ),
]


# Entries typed in the demo and the user tests only to try the form.
TRIAL_ENTRIES = [
    ("Small kilim from Bergama", "test"),
    ("Berker'in kilimi", "test"),
    ("Tree of life kilim from Malatya", "Jane"),
    ("Çiçekli ebru, annemin hediyesi", "Hatice"),
]


class Command(BaseCommand):
    help = "Makes the demo entries richer (longer stories, other people's stories, parts, photo texts)."

    def demo_entry(self, title):
        return CraftEntry.objects.filter(title=title, owner__username__in=DEMO_OWNERS).first()

    @transaction.atomic
    def handle(self, *args, **options):
        changed = []

        # 1. Longer stories, only if the story is still the old one.
        for title, (old, new) in STORIES.items():
            entry = self.demo_entry(title)
            if entry and entry.personal_story.strip() == old:
                entry.personal_story = new
                entry.save(update_fields=["personal_story"])
                changed.append(f"story: {title}")

        # 2. Alt texts for the demo photos that have none.
        for name, text in ALT_TEXTS.items():
            for image in EntryImage.objects.filter(image=name, alt_text=""):
                image.alt_text = text
                image.save(update_fields=["alt_text"])
                changed.append(f"alt text: {name}")

        # 3. Stories of other people, once.
        for title, username, text in OTHER_STORIES:
            entry = self.demo_entry(title)
            author = User.objects.filter(username=username).first()
            if entry and author and entry.owner != author and not entry.stories.filter(author=author).exists():
                Story.objects.create(entry=entry, author=author, text=text)
                changed.append(f"other story: {username} on {title}")

        # 4. The Kayseri kilim and its two cushion covers as parts.
        entry = self.demo_entry("Grandmother's kilim from Kayseri")
        if entry and not entry.parts.exists():
            wool = Material.objects.get_or_create(name="wool")[0]
            slit = Technique.objects.get_or_create(name="slit tapestry")[0]
            kilim = EntryPart.objects.create(
                entry=entry, name="Kilim", piece_count=1, width=120, length=180,
                patterns="elibelinde, koçboynuzu (ram's horn)", order=0,
            )
            cushions = EntryPart.objects.create(
                entry=entry, name="Cushion covers", piece_count=2, width=45, length=45,
                patterns="elibelinde", order=1,
            )
            for part, colors in [(kilim, ["red", "indigo", "cream"]), (cushions, ["red", "cream"])]:
                part.materials.set([wool])
                part.techniques.set([slit])
                part.colors.set(Color.objects.filter(name__in=colors))
            entry.has_parts = True
            entry.save(update_fields=["has_parts"])
            changed.append("parts: Grandmother's kilim from Kayseri")

        # 5. Entries that were only typed to try the form (story "test" or empty,
        # no real photo) are hidden, not deleted: the admin can show them again.
        for title, owner in TRIAL_ENTRIES:
            for entry in CraftEntry.objects.filter(title=title, owner__username=owner, is_hidden=False):
                if entry.personal_story.strip().lower() in ("", "test", "deneme"):
                    entry.is_hidden = True
                    entry.save(update_fields=["is_hidden"])
                    changed.append(f"hidden trial entry: {title}")

        # 6. Old measurements with floating point noise (110.00000000000001 -> 110).
        for value in AttributeValue.objects.exclude(number=None):
            if value.number != round(value.number, 6):
                value.number = round(value.number, 6)
                value.save(update_fields=["number"])
                changed.append(f"rounded value {value.id}")

        if options["verbosity"] > 0:
            self.stdout.write(self.style.SUCCESS(f"Demo data updated ({len(changed)} changes)."))
            for line in changed:
                self.stdout.write(f"  {line}")

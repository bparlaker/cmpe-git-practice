"""
My tests. I run them with:  python manage.py test

They check the main things of the prototype (units, sign up, adding a
kilim entry, the detail page), of the MVP (similar names, craft types,
search, editing, reports and the JSON export) and of the final release
(comments and more checks for every user story).
"""

import io

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import Category, Color, Comment, CraftEntry, CraftType, EntryPart, Material, Report, Story, StoredFile, Tag
from .similar import similar_names
from .units import from_base, to_base


def make_test_image(name="kilim.png"):
    # A tiny red PNG made in memory, so I do not need a real photo file.
    buffer = io.BytesIO()
    Image.new("RGB", (20, 20), "red").save(buffer, format="PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


class UnitTests(TestCase):
    def test_length_is_saved_in_cm(self):
        self.assertEqual(to_base(1.2, "m"), 120)
        self.assertEqual(to_base(120, "cm"), 120)
        self.assertEqual(to_base(50, "mm"), 5)

    def test_weight_is_saved_in_grams(self):
        self.assertEqual(to_base(2, "kg"), 2000)

    def test_back_from_base_unit(self):
        self.assertEqual(from_base(120, "m"), 1.2)


class SignUpTests(TestCase):
    def test_sign_up_logs_the_user_in(self):
        response = self.client.post(
            reverse("signup"),
            {
                "username": "berker",
                "email": "berker@example.com",
                "password1": "a-long-password-123",
                "password2": "a-long-password-123",
            },
        )
        self.assertRedirects(response, reverse("home"))
        self.assertTrue(User.objects.filter(username="berker").exists())
        # The password must not be saved as plain text (NFR-3).
        self.assertNotEqual(User.objects.get(username="berker").password, "a-long-password-123")

    def test_used_username_shows_an_error(self):
        User.objects.create_user("berker", "first@example.com", "pass12345!")
        response = self.client.post(
            reverse("signup"),
            {
                "username": "berker",
                "email": "other@example.com",
                "password1": "a-long-password-123",
                "password2": "a-long-password-123",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.count(), 1)


class KilimTestData(TestCase):
    """
    Only the shared test data and helpers, no tests. Before, my other test
    classes inherited from KilimEntryTests, so Django ran those tests again
    for every class. Now every class uses this base and each test runs once.
    """

    @classmethod
    def setUpTestData(cls):
        # The same starting data as on the real site.
        call_command("load_initial_data", verbosity=0)
        cls.kilim = CraftType.objects.get(name="Kilim")
        cls.user = User.objects.create_user("berker", "b@example.com", "pass12345!")

    def field(self, name):
        # Form field name of a kilim attribute, for example "attr_3".
        return "attr_%d" % self.kilim.attributes.get(name=name).id

    def kilim_data(self):
        data = {
            "title": "Grandmother's kilim from Kayseri",
            "latitude": "38.72",
            "longitude": "35.48",
            "place_name": "Kayseri",
            "tags": "kayseri, dowry",
            "personal_story": "My grandmother wove this for her dowry.",
            self.field("Width"): "1.2",
            self.field("Width") + "_unit": "m",
            self.field("Length"): "180",
            self.field("Length") + "_unit": "cm",
            self.field("Weaving technique"): ["slit tapestry"],
            self.field("Warp material"): "wool",
            self.field("Weft material"): ["wool"],
            self.field("Dye type"): "natural",
            self.field("Patterns"): ["elibelinde", "su yolu (waterway)"],
            "colors": [Color.objects.get(name="red").id, Color.objects.get(name="indigo").id],
            "images": make_test_image(),
        }
        return data

    def add_kilim(self, user=None, **changes):
        self.client.force_login(user or self.user)
        data = self.kilim_data()
        data.update(changes)
        self.client.post(reverse("add_entry", args=[self.kilim.id]), data)
        return CraftEntry.objects.latest("id")


class KilimEntryTests(KilimTestData):
    def test_add_entry_needs_login(self):
        response = self.client.get(reverse("add_entry", args=[self.kilim.id]))
        self.assertEqual(response.status_code, 302)

    def test_form_shows_only_kilim_fields(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("add_entry", args=[self.kilim.id]))
        self.assertContains(response, "Weaving technique")
        # A field of another craft type (Ebru) must not be on the kilim form.
        self.assertNotContains(response, "Ebru style")

    def test_add_kilim_entry(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("add_entry", args=[self.kilim.id]), self.kilim_data())
        entry = CraftEntry.objects.get()
        self.assertRedirects(response, entry.get_absolute_url())

        # 1.2 m must be saved as 120 cm.
        width = entry.values.get(definition__name="Width")
        self.assertEqual(width.number, 120)
        self.assertEqual(entry.colors.count(), 2)
        self.assertEqual(entry.tags.count(), 2)
        self.assertEqual(entry.images.count(), 1)

    def test_missing_required_field_is_not_saved(self):
        self.client.force_login(self.user)
        data = self.kilim_data()
        del data[self.field("Width")]
        response = self.client.post(reverse("add_entry", args=[self.kilim.id]), data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(CraftEntry.objects.count(), 0)

    def test_missing_pin_is_not_saved(self):
        self.client.force_login(self.user)
        data = self.kilim_data()
        del data["latitude"]
        response = self.client.post(reverse("add_entry", args=[self.kilim.id]), data)
        self.assertContains(response, "Please drop a pin on the map.")

    def test_detail_page_shows_caption(self):
        self.client.force_login(self.user)
        self.client.post(reverse("add_entry", args=[self.kilim.id]), self.kilim_data())
        self.client.logout()

        # A visitor (not logged in) can see the entry.
        entry = CraftEntry.objects.get()
        response = self.client.get(entry.get_absolute_url())
        self.assertContains(response, "120 x 180 cm")
        self.assertContains(response, "Kayseri")
        self.assertContains(response, "My grandmother wove this")



class SimilarNameTests(TestCase):
    def test_typo_is_found(self):
        self.assertEqual(similar_names("Kilm", ["Kilim", "Ebru"]), ["Kilim"])

    def test_turkish_letters_and_case_are_ignored(self):
        self.assertEqual(similar_names("cinni", ["Çini"]), ["Çini"])

    def test_exact_same_name_is_not_similar(self):
        self.assertEqual(similar_names("Kilim", ["kilim"]), [])


class MvpTests(KilimTestData):
    """I reuse the kilim test data from KilimTestData."""

    def test_define_craft_type_suggests_similar_name(self):
        self.client.force_login(self.user)
        data = {
            "name": "Kilm",
            "category": self.kilim.category.id,
            "description": "",
            "fields-TOTAL_FORMS": "1",
            "fields-INITIAL_FORMS": "0",
            "fields-MIN_NUM_FORMS": "1",
            "fields-MAX_NUM_FORMS": "1000",
            "fields-0-name": "Width",
            "fields-0-data_type": "measurement",
            "fields-0-unit": "cm",
        }
        response = self.client.post(reverse("define_craft_type"), data)
        self.assertContains(response, "Similar types already exist: Kilim")
        self.assertFalse(CraftType.objects.filter(name="Kilm").exists())

        # With the box ticked, the new type is saved.
        data["confirm_new_name"] = "on"
        self.client.post(reverse("define_craft_type"), data)
        self.assertTrue(CraftType.objects.filter(name="Kilm").exists())

    def test_measurement_field_needs_a_unit(self):
        self.client.force_login(self.user)
        data = {
            "name": "Felt",
            "category": self.kilim.category.id,
            "fields-TOTAL_FORMS": "1",
            "fields-INITIAL_FORMS": "0",
            "fields-MIN_NUM_FORMS": "1",
            "fields-MAX_NUM_FORMS": "1000",
            "fields-0-name": "Width",
            "fields-0-data_type": "measurement",
            "fields-0-unit": "",
        }
        response = self.client.post(reverse("define_craft_type"), data)
        self.assertContains(response, "A measurement needs a unit.")

    def test_tag_typo_asks_did_you_mean(self):
        Tag.objects.create(name="kayseri")
        self.client.force_login(self.user)
        data = self.kilim_data()
        data["tags"] = "kaysery"
        response = self.client.post(reverse("add_entry", args=[self.kilim.id]), data)
        self.assertContains(response, "did you mean")
        self.assertEqual(CraftEntry.objects.count(), 0)

    def test_tag_suggestions(self):
        self.add_kilim()
        response = self.client.get(reverse("tag_suggestions"), {"q": "kay"})
        self.assertEqual(response.json()["tags"][0]["name"], "kayseri")

    def test_filter_by_length_works_across_units(self):
        self.add_kilim()  # 180 cm long
        kilim_id = str(self.kilim.id)
        length_id = self.kilim.attributes.get(name="Length").id
        found = self.client.get(
            reverse("entry_list"), {"craft_type": kilim_id, f"min_{length_id}": "1.5", f"unit_{length_id}": "m"}
        )
        self.assertEqual(found.context["page"].paginator.count, 1)
        not_found = self.client.get(
            reverse("entry_list"), {"craft_type": kilim_id, f"min_{length_id}": "2", f"unit_{length_id}": "m"}
        )
        self.assertEqual(not_found.context["page"].paginator.count, 0)

    def test_filter_by_pattern(self):
        self.add_kilim()
        pattern_id = self.kilim.attributes.get(name="Patterns").id
        response = self.client.get(
            reverse("entry_list"), {"craft_type": self.kilim.id, f"val_{pattern_id}": "elibelinde"}
        )
        self.assertEqual(response.context["page"].paginator.count, 1)

    def test_only_owner_can_edit_and_delete(self):
        entry = self.add_kilim()
        other = User.objects.create_user("ayse", "a@example.com", "pass12345!")
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse("edit_entry", args=[entry.id])).status_code, 403)
        self.assertEqual(self.client.post(reverse("delete_entry", args=[entry.id])).status_code, 403)

        self.client.force_login(self.user)
        self.client.post(reverse("delete_entry", args=[entry.id]))
        self.assertEqual(CraftEntry.objects.count(), 0)

    def test_report_goes_only_to_admin_and_changes_nothing(self):
        entry = self.add_kilim()
        other = User.objects.create_user("ayse", "a@example.com", "pass12345!")
        self.client.force_login(other)
        self.client.post(reverse("report_content", args=["entry", entry.id]), {"reason": "wrong_value"})

        report = Report.objects.get()
        self.assertEqual(report.status, Report.OPEN)
        entry.refresh_from_db()
        self.assertFalse(entry.is_hidden)

        # A normal user cannot open the report queue.
        self.assertEqual(self.client.get(reverse("report_queue")).status_code, 302)

        # The admin hides the entry, and the report is resolved.
        admin = User.objects.create_user("admin", "admin@example.com", "pass12345!", is_staff=True)
        self.client.force_login(admin)
        self.client.post(reverse("resolve_report", args=[report.id]), {"action": "hide"})
        entry.refresh_from_db()
        self.assertTrue(entry.is_hidden)
        self.assertEqual(Report.objects.get().status, Report.RESOLVED)

        # Now a visitor sees "not available".
        self.client.logout()
        self.assertEqual(self.client.get(entry.get_absolute_url()).status_code, 404)

    def test_same_user_cannot_report_twice(self):
        entry = self.add_kilim()
        other = User.objects.create_user("ayse", "a@example.com", "pass12345!")
        self.client.force_login(other)
        url = reverse("report_content", args=["entry", entry.id])
        self.client.post(url, {"reason": "wrong_value"})
        self.client.post(url, {"reason": "meaningless"})
        self.assertEqual(Report.objects.count(), 1)

    def test_json_export(self):
        entry = self.add_kilim()
        data = self.client.get(reverse("entry_json", args=[entry.id])).json()
        self.assertEqual(data["attributes"]["Width"], {"value": 120, "unit": "cm"})
        self.assertIn("elibelinde", data["attributes"]["Patterns"])

    def test_browse_shows_entry_count(self):
        self.add_kilim()
        response = self.client.get(reverse("browse"))
        self.assertContains(response, "Kilim")
        self.assertContains(response, '<span class="badge text-bg-light">1</span>', html=True)


class CommentTests(TestCase):
    """FR-8.1: comments under an entry."""

    @classmethod
    def setUpTestData(cls):
        call_command("load_initial_data", verbosity=0)
        cls.owner = User.objects.create_user("berker", "b@example.com", "pass12345!")
        cls.other = User.objects.create_user("ayse", "a@example.com", "pass12345!")
        cls.admin = User.objects.create_user("admin", "admin@example.com", "pass12345!", is_staff=True)
        # A simple entry without attribute values is enough for comments.
        cls.entry = CraftEntry.objects.create(
            title="Grandmother's kilim",
            craft_type=CraftType.objects.get(name="Kilim"),
            owner=cls.owner,
            latitude=38.72,
            longitude=35.48,
        )

    def comment_url(self):
        return reverse("add_comment", args=[self.entry.id])

    def test_logged_in_user_can_comment(self):
        self.client.force_login(self.other)
        response = self.client.post(self.comment_url(), {"text": "My grandmother had one like this."})
        self.assertRedirects(response, self.entry.get_absolute_url() + "#comments")
        comment = Comment.objects.get()
        self.assertEqual(comment.author, self.other)
        # The comment shows on the detail page with its author.
        page = self.client.get(self.entry.get_absolute_url())
        self.assertContains(page, "My grandmother had one like this.")
        self.assertContains(page, "Comments (1)")

    def test_visitor_cannot_comment(self):
        response = self.client.post(self.comment_url(), {"text": "hello"})
        # A visitor is sent to the login page and nothing is saved.
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)
        self.assertFalse(Comment.objects.exists())

    def test_empty_comment_is_not_saved(self):
        self.client.force_login(self.other)
        self.client.post(self.comment_url(), {"text": "    "})
        self.assertFalse(Comment.objects.exists())

    def test_only_author_or_admin_can_delete(self):
        comment = Comment.objects.create(entry=self.entry, author=self.other, text="nice")
        delete_url = reverse("delete_comment", args=[comment.id])
        # The owner of the entry is not the author of the comment, so no.
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post(delete_url).status_code, 403)
        # The admin can delete it.
        self.client.force_login(self.admin)
        self.client.post(delete_url)
        self.assertFalse(Comment.objects.exists())

    def test_no_comments_on_hidden_entry(self):
        self.entry.is_hidden = True
        self.entry.save()
        self.client.force_login(self.other)
        response = self.client.post(self.comment_url(), {"text": "hello"})
        self.assertEqual(response.status_code, 404)


class FinalReleaseTests(KilimTestData):
    """More tests for the final release (issue #37). They reuse the kilim data."""

    def make_user(self, name, staff=False):
        return User.objects.create_user(name, f"{name}@example.com", "pass12345!", is_staff=staff)

    def test_owner_can_edit_the_title(self):
        entry = self.add_kilim()
        data = self.kilim_data()
        data["title"] = "Kilim from Kayseri (fixed title)"
        # When I edit, I do not have to upload the photo again.
        del data["images"]
        self.client.post(reverse("edit_entry", args=[entry.id]), data)
        entry.refresh_from_db()
        self.assertEqual(entry.title, "Kilim from Kayseri (fixed title)")

    def test_wrong_image_type_is_refused(self):
        self.client.force_login(self.user)
        data = self.kilim_data()
        # A real picture, but saved as .bmp. Only JPG and PNG are allowed (NFR-4).
        data["images"] = make_test_image("kilim.bmp")
        response = self.client.post(reverse("add_entry", args=[self.kilim.id]), data)
        self.assertContains(response, "is not a JPG or PNG file")
        self.assertFalse(CraftEntry.objects.exists())

    def test_keyword_search(self):
        self.add_kilim()
        found = self.client.get(reverse("entry_list"), {"q": "kayseri"})
        self.assertContains(found, "Grandmother&#x27;s kilim from Kayseri")
        not_found = self.client.get(reverse("entry_list"), {"q": "ebru from izmir"})
        self.assertNotContains(not_found, "Grandmother&#x27;s kilim from Kayseri")

    def test_hidden_entry_is_not_listed_anywhere(self):
        entry = self.add_kilim()
        entry.is_hidden = True
        entry.save()
        self.client.logout()
        # Not in the list, not on the map and not in the JSON export.
        self.assertNotContains(self.client.get(reverse("entry_list")), entry.title.replace("'", "&#x27;"))
        self.assertNotContains(self.client.get(reverse("map")), entry.get_absolute_url())
        self.assertEqual(self.client.get(reverse("export_json")).json(), [])
        # But the owner still sees it on their own profile.
        self.client.force_login(self.user)
        profile = self.client.get(reverse("profile", args=[self.user.username]))
        self.assertContains(profile, entry.get_absolute_url())

    def test_map_has_a_pin_for_each_entry(self):
        entry = self.add_kilim()
        response = self.client.get(reverse("map"))
        self.assertEqual(len(response.context["points"]), 1)
        self.assertEqual(response.context["points"][0]["lat"], entry.latitude)

    def test_two_reports_on_the_same_entry_are_resolved_together(self):
        entry = self.add_kilim()
        url = reverse("report_content", args=["entry", entry.id])
        for name in ["ayse", "mehmet"]:
            self.client.force_login(self.make_user(name))
            self.client.post(url, {"reason": "wrong_value"})
        self.assertEqual(Report.objects.filter(status=Report.OPEN).count(), 2)

        # The admin dismisses one report, so both are closed and the entry stays visible.
        self.client.force_login(self.make_user("admin", staff=True))
        first = Report.objects.first()
        self.client.post(reverse("resolve_report", args=[first.id]), {"action": "dismiss"})
        self.assertEqual(Report.objects.filter(status=Report.OPEN).count(), 0)
        entry.refresh_from_db()
        self.assertFalse(entry.is_hidden)

    def test_logout_only_works_with_post(self):
        # Logging out changes the session, so a simple link (GET) must not do it.
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.client.post(reverse("logout"))
        self.assertEqual(self.client.get(reverse("choose_craft_type")).status_code, 302)


class ApiTests(KilimTestData):
    """The REST API and its documentation (Swagger)."""

    def test_entry_list_and_detail(self):
        entry = self.add_kilim()
        self.client.logout()
        data = self.client.get("/api/entries/").json()
        self.assertEqual(data["count"], 1)
        first = data["results"][0]
        self.assertEqual(first["title"], entry.title)
        self.assertEqual(first["craft_type"], "Kilim")
        # The width was given as 1.2 m and comes back in the base unit.
        self.assertEqual(first["attributes"]["Width"], {"value": 120.0, "unit": "cm"})

        detail = self.client.get(f"/api/entries/{entry.id}/").json()
        self.assertEqual(detail["tags"], ["dowry", "kayseri"])

    def test_filter_entries(self):
        self.add_kilim()
        self.assertEqual(self.client.get("/api/entries/", {"tag": "kayseri"}).json()["count"], 1)
        self.assertEqual(self.client.get("/api/entries/", {"color": "green"}).json()["count"], 0)
        self.assertEqual(self.client.get("/api/entries/", {"q": "dowry"}).json()["count"], 1)

    def test_hidden_entry_is_not_in_the_api(self):
        entry = self.add_kilim()
        entry.is_hidden = True
        entry.save()
        self.assertEqual(self.client.get("/api/entries/").json()["count"], 0)
        self.assertEqual(self.client.get(f"/api/entries/{entry.id}/").status_code, 404)

    def test_craft_type_has_its_fields(self):
        data = self.client.get(f"/api/craft-types/{self.kilim.id}/").json()
        names = [a["name"] for a in data["attributes"]]
        self.assertIn("Weaving technique", names)
        self.assertEqual(data["category"], "Textile Arts > Flat-woven Rugs")

    def test_comment_needs_login(self):
        entry = self.add_kilim()
        self.client.logout()
        url = f"/api/entries/{entry.id}/comments/"
        self.assertEqual(self.client.post(url, {"text": "nice"}).status_code, 403)
        # Another user, because nobody comments on their own entry.
        other = User.objects.create_user("ayse", "a@example.com", "pass12345!")
        self.client.force_login(other)
        response = self.client.post(url, {"text": "My aunt has the same one."})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["author"], "ayse")
        self.assertEqual(len(self.client.get(url).json()["results"]), 1)

    def test_api_cannot_change_entries(self):
        # The API only reads entries. Adding and editing is done on the website.
        entry = self.add_kilim()
        response = self.client.delete(f"/api/entries/{entry.id}/")
        self.assertEqual(response.status_code, 405)

    def test_swagger_page_and_schema(self):
        self.assertEqual(self.client.get("/api/docs/").status_code, 200)
        schema = self.client.get("/api/schema/")
        self.assertEqual(schema.status_code, 200)
        self.assertIn(b"/api/entries/{id}/comments/", schema.content)


class AccountAndUploadTests(KilimTestData):
    """Checks for requirements that had no test of their own (FR-1.2, NFR-3, NFR-4)."""

    def test_log_in_with_the_form(self):
        # FR-1.2: the real login page, not force_login.
        response = self.client.post(
            reverse("login"), {"username": "berker", "password": "pass12345!"}
        )
        self.assertRedirects(response, reverse("home"))
        self.assertContains(self.client.get(reverse("home")), "Log out")

    def test_wrong_password_does_not_log_in(self):
        response = self.client.post(reverse("login"), {"username": "berker", "password": "wrong"})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_password_is_stored_hashed(self):
        # NFR-3: the database never has the password itself.
        self.user.refresh_from_db()
        self.assertNotEqual(self.user.password, "pass12345!")
        self.assertTrue(self.user.password.startswith("pbkdf2_sha256$"))
        self.assertTrue(self.user.check_password("pass12345!"))

    @override_settings(MAX_IMAGE_SIZE=10)
    def test_too_big_image_is_refused(self):
        # NFR-4: I make the limit 10 bytes for this test, so I do not need a 5 MB file.
        self.client.force_login(self.user)
        response = self.client.post(reverse("add_entry", args=[self.kilim.id]), self.kilim_data())
        self.assertContains(response, "is bigger than 5 MB")
        self.assertFalse(CraftEntry.objects.exists())


class PhotoStorageTests(KilimTestData):
    """
    The photos are saved in the database (archive/storage.py), because the
    disk on the free Render plan is reset when the server sleeps (NFR-1).
    """

    def test_photo_is_saved_in_the_database(self):
        entry = self.add_kilim()
        name = entry.images.get().image.name
        self.assertTrue(name.startswith("entries/"))
        self.assertTrue(StoredFile.objects.filter(name=name, content_type="image/png").exists())

    def test_photo_url_sends_the_photo(self):
        entry = self.add_kilim()
        image = entry.images.get().image
        response = self.client.get(image.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")
        self.assertEqual(response.content, bytes(StoredFile.objects.get(name=image.name).content))

    def test_two_photos_with_the_same_name_are_both_kept(self):
        first = self.add_kilim().images.get().image.name
        second = self.add_kilim().images.get().image.name
        self.assertNotEqual(first, second)
        self.assertEqual(StoredFile.objects.count(), 2)

    def test_unknown_photo_gives_404(self):
        self.assertEqual(self.client.get("/media/entries/nothing.jpg").status_code, 404)


class MapTests(TestCase):
    def test_pages_send_the_site_as_referer(self):
        # OpenStreetMap blocks map tiles without a Referer, so the pages must
        # allow the browser to send at least the site address.
        response = self.client.get(reverse("map"))
        self.assertEqual(response["Referrer-Policy"], "strict-origin-when-cross-origin")


class PhoneLayoutTests(KilimTestData):
    """The small fixes after the walkthrough on a phone-sized screen (docs/user-tests.md)."""

    def test_menu_button_has_a_label(self):
        self.assertContains(self.client.get(reverse("home")), 'aria-label="Open the menu"')

    def test_families_without_craft_types_are_hidden(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("choose_craft_type"))
        self.assertContains(response, "Kilim")
        self.assertNotContains(response, "No craft types yet")

    def test_search_opens_at_the_results(self):
        response = self.client.get(reverse("entry_list"))
        self.assertContains(response, 'action="#results"')
        self.assertContains(response, 'id="results"')

    def test_fields_come_before_comments(self):
        entry = self.add_kilim()
        html = self.client.get(entry.get_absolute_url()).content.decode()
        self.assertLess(html.index("Attributes"), html.index('id="comments"'))


class DemoFeedbackTests(KilimTestData):
    """The changes after the MVP demo on 01.12 and the user tests (docs/user-tests.md)."""

    def define_type(self, **changes):
        data = {
            "name": "Copper coffee pot",
            "category": "",
            "description": "",
            "fields-TOTAL_FORMS": "1",
            "fields-INITIAL_FORMS": "0",
            "fields-MIN_NUM_FORMS": "1",
            "fields-MAX_NUM_FORMS": "1000",
            "fields-0-name": "Height",
            "fields-0-data_type": "measurement",
            "fields-0-unit": "cm",
        }
        data.update(changes)
        self.client.force_login(self.user)
        return self.client.post(reverse("define_craft_type"), data)

    def test_report_can_explain_what_is_wrong(self):
        entry = self.add_kilim()
        other = User.objects.create_user("ayse", "a@example.com", "pass12345!")
        self.client.force_login(other)
        self.client.post(
            reverse("report_content", args=["entry", entry.id]),
            {"reason": "wrong_value", "details": "The width cannot be 1200 cm."},
        )
        self.assertEqual(Report.objects.get().details, "The width cannot be 1200 cm.")
        # The admin reads the explanation in the queue.
        admin = User.objects.create_user("admin", "admin@example.com", "pass12345!", is_staff=True)
        self.client.force_login(admin)
        self.assertContains(self.client.get(reverse("report_queue")), "The width cannot be 1200 cm.")

    def test_owner_cannot_comment_on_own_entry(self):
        entry = self.add_kilim()  # the owner is self.user and stays logged in
        self.client.post(reverse("add_comment", args=[entry.id]), {"text": "Mine is the best."})
        self.assertFalse(Comment.objects.exists())
        # The comment box is not even shown to the owner.
        self.assertNotContains(self.client.get(entry.get_absolute_url()), "Add comment")

    def test_filter_accepts_a_decimal_comma(self):
        self.add_kilim()  # 180 cm long
        length_id = self.kilim.attributes.get(name="Length").id
        response = self.client.get(
            reverse("entry_list"), {"craft_type": self.kilim.id, f"min_{length_id}": "1,5", f"unit_{length_id}": "m"}
        )
        self.assertEqual(response.context["page"].paginator.count, 1)
        response = self.client.get(
            reverse("entry_list"), {"craft_type": self.kilim.id, f"min_{length_id}": "1,9", f"unit_{length_id}": "m"}
        )
        self.assertEqual(response.context["page"].paginator.count, 0)

    def test_entry_form_accepts_a_decimal_comma(self):
        entry = self.add_kilim(**{self.field("Width"): "1,05", self.field("Width") + "_unit": "m"})
        self.assertEqual(entry.values.get(definition__name="Width").number, 105)

    def test_craft_type_without_a_family(self):
        self.define_type()
        coffee_pot = CraftType.objects.get(name="Copper coffee pot")
        self.assertIsNone(coffee_pot.category)
        self.assertEqual(coffee_pot.path(), "Other crafts > Copper coffee pot")
        # It is listed under "Other crafts" on the Browse page and in step 1 of Add entry.
        self.assertContains(self.client.get(reverse("browse")), "Copper coffee pot")
        self.assertContains(self.client.get(reverse("choose_craft_type")), "Copper coffee pot")

    def test_no_short_name_type_any_more(self):
        response = self.define_type(**{"fields-0-name": "Maker", "fields-0-data_type": "short_text", "fields-0-unit": ""})
        self.assertFalse(CraftType.objects.filter(name="Copper coffee pot").exists())
        self.assertContains(response, "Select a valid choice")
        # The predefined types use the choice "Made by" instead of a free name.
        made_by = self.kilim.attributes.get(name="Made by")
        self.assertEqual(made_by.data_type, "single")
        self.assertIn("unknown", made_by.choices_list())

    def test_more_dimensions_for_tiles(self):
        cini = CraftType.objects.get(name="Çini")
        self.assertTrue(cini.attributes.filter(name="Thickness", unit="mm").exists())
        self.assertTrue(cini.attributes.filter(name="Diameter", unit="cm").exists())

    @override_settings(DEBUG=False)
    def test_friendly_page_when_the_form_is_too_old(self):
        client = self.client_class(enforce_csrf_checks=True)
        response = client.post(reverse("login"), {"username": "berker", "password": "pass12345!"})
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "This form was open for too long", status_code=403)

    def test_home_page_shows_numbers_and_craft_types(self):
        self.add_kilim()
        response = self.client.get(reverse("home"))
        self.assertEqual(response.context["stats"]["entries"], 1)
        self.assertContains(response, "Explore by craft type")

    def test_entry_page_shows_related_entries(self):
        first = self.add_kilim(title="Kilim one")
        self.add_kilim(title="Kilim two")
        self.assertContains(self.client.get(first.get_absolute_url()), "Kilim two")


class FinalPartTwoTests(KilimTestData):
    """
    The bigger changes from the demo feedback and the ideas from the other
    demos: parts, stories of other users, photo texts, location search,
    related search, video link and "still made today".
    """

    def parts_data(self, *parts):
        # The POST data of the part formset, like the browser sends it.
        data = {
            "has_parts": "True",
            "parts-TOTAL_FORMS": str(len(parts)),
            "parts-INITIAL_FORMS": "0",
            "parts-MIN_NUM_FORMS": "0",
            "parts-MAX_NUM_FORMS": "30",
        }
        for i, part in enumerate(parts):
            for key, value in part.items():
                data[f"parts-{i}-{key}"] = value
        return data

    def test_entry_with_parts_saves_each_part_in_cm(self):
        parts = self.parts_data(
            {"name": "Main kilim", "piece_count": "1", "width": "1,2", "length": "1.8", "unit": "m",
             "materials_text": "wool, Goat hair", "techniques_text": "slit tapestry",
             "colors": [Color.objects.get(name="red").id], "patterns": "elibelinde"},
            {"name": "Cushion cover", "piece_count": "4", "width": "40", "length": "40", "depth": "12",
             "unit": "cm", "materials_text": "wool", "techniques_text": "", "patterns": ""},
        )
        entry = self.add_kilim(title="Kilim set with cushions", **parts)
        self.assertTrue(entry.has_parts)
        main, cushion = entry.parts.all()
        # 1,2 m with a comma is 120 cm, like the other measurements.
        self.assertEqual(main.width, 120)
        self.assertEqual(main.length, 180)
        self.assertEqual(sorted(m.name for m in main.materials.all()), ["goat hair", "wool"])
        self.assertEqual(cushion.piece_count, 4)
        self.assertEqual(cushion.depth, 12)
        # "wool" is one Material, used by both parts.
        self.assertEqual(Material.objects.filter(name="wool").count(), 1)
        page = self.client.get(entry.get_absolute_url())
        self.assertContains(page, "Cushion cover")
        self.assertContains(page, "4 pieces")
        self.assertContains(page, "40 x 40 cm, depth 12 cm")

    def test_part_without_a_name_is_an_error(self):
        self.client.force_login(self.user)
        data = self.kilim_data()
        data.update(self.parts_data({"name": "", "width": "10", "unit": "cm", "piece_count": "1"}))
        response = self.client.post(reverse("add_entry", args=[self.kilim.id]), data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(CraftEntry.objects.exists())

    def test_whole_object_ignores_the_part_forms(self):
        data = self.parts_data({"name": "Forgotten part", "piece_count": "1", "unit": "cm"})
        data["has_parts"] = "False"
        entry = self.add_kilim(**data)
        self.assertFalse(entry.has_parts)
        self.assertFalse(EntryPart.objects.exists())

    def test_parts_are_in_the_api_and_export(self):
        entry = self.add_kilim(**self.parts_data({"name": "Fringe", "piece_count": "2", "length": "8", "unit": "cm"}))
        data = self.client.get(f"/api/entries/{entry.id}/").json()
        self.assertEqual(data["parts"][0]["name"], "Fringe")
        self.assertEqual(data["parts"][0]["dimensions_cm"]["length"], 8)
        export = self.client.get(reverse("entry_json", args=[entry.id])).json()
        self.assertEqual(export["parts"][0]["piece_count"], 2)

    def test_other_user_can_add_a_story(self):
        entry = self.add_kilim()
        other = User.objects.create_user("ayse", "a@example.com", "pass12345!")
        self.client.force_login(other)
        text = "We had the same kilim in our village house, my mother used it in winter."
        response = self.client.post(reverse("add_story", args=[entry.id]), {"text": text})
        self.assertRedirects(response, entry.get_absolute_url() + "#stories", fetch_redirect_response=False)
        self.assertEqual(Story.objects.get().author, other)
        self.assertContains(self.client.get(reverse("stories")), "same kilim in our village")

    def test_owner_cannot_add_a_story_to_own_entry(self):
        entry = self.add_kilim()
        self.client.post(reverse("add_story", args=[entry.id]), {"text": "x" * 40})
        self.assertFalse(Story.objects.exists())

    def test_too_short_story_is_refused(self):
        entry = self.add_kilim()
        other = User.objects.create_user("ayse", "a@example.com", "pass12345!")
        self.client.force_login(other)
        self.client.post(reverse("add_story", args=[entry.id]), {"text": "nice"})
        self.assertFalse(Story.objects.exists())

    def test_only_author_or_admin_deletes_a_story(self):
        entry = self.add_kilim()
        other = User.objects.create_user("ayse", "a@example.com", "pass12345!")
        story = Story.objects.create(entry=entry, author=other, text="A story long enough to keep.")
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(reverse("delete_story", args=[story.id])).status_code, 403)
        self.client.force_login(other)
        self.client.post(reverse("delete_story", args=[story.id]))
        self.assertFalse(Story.objects.exists())

    def test_photo_gets_alt_text_and_date(self):
        entry = self.add_kilim(image_alt_text="The kilim on the guest room floor", image_taken_on="1998-07-15")
        image = entry.images.get()
        self.assertEqual(image.alt_text, "The kilim on the guest room floor")
        self.assertEqual(str(image.taken_on), "1998-07-15")
        page = self.client.get(entry.get_absolute_url())
        self.assertContains(page, 'alt="The kilim on the guest room floor"')
        self.assertContains(page, "photo from July 1998")

    def test_photo_without_text_uses_the_title(self):
        entry = self.add_kilim()
        self.assertEqual(entry.images.get().alt_text, "Grandmother's kilim from Kayseri")

    def test_owner_can_change_photo_text_and_delete_a_photo(self):
        entry = self.add_kilim()
        image = entry.images.get()
        data = self.kilim_data()
        data.pop("images")
        data.update({
            "photos-TOTAL_FORMS": "1", "photos-INITIAL_FORMS": "1",
            "photos-MIN_NUM_FORMS": "0", "photos-MAX_NUM_FORMS": "1000",
            "photos-0-id": str(image.id), "photos-0-alt_text": "Close view of the motifs",
            "photos-0-taken_on": "",
        })
        self.client.post(reverse("edit_entry", args=[entry.id]), data)
        image.refresh_from_db()
        self.assertEqual(image.alt_text, "Close view of the motifs")
        data["photos-0-DELETE"] = "on"
        self.client.post(reverse("edit_entry", args=[entry.id]), data)
        self.assertFalse(entry.images.exists())

    def test_search_by_place_name(self):
        self.add_kilim(title="Kayseri kilim")
        self.add_kilim(title="Sivas kilim", place_name="Sivas", latitude="39.75", longitude="37.02")
        response = self.client.get(reverse("entry_list"), {"place": "sivas"})
        self.assertContains(response, "Sivas kilim")
        self.assertNotContains(response, "Kayseri kilim")

    def test_search_inside_a_map_area(self):
        self.add_kilim(title="Kayseri kilim")
        self.add_kilim(title="Bergama kilim", place_name="Bergama", latitude="39.12", longitude="27.18")
        # A box around Kayseri only.
        response = self.client.get(reverse("entry_list"), {"area": "38,34,39.5,36.5"})
        self.assertContains(response, "Kayseri kilim")
        self.assertNotContains(response, "Bergama kilim")

    def test_wrong_map_area_does_not_crash(self):
        response = self.client.get(reverse("entry_list"), {"area": "north,of,here"})
        self.assertEqual(response.status_code, 200)

    def test_values_link_to_related_search(self):
        entry = self.add_kilim()
        patterns = self.kilim.attributes.get(name="Patterns")
        page = self.client.get(entry.get_absolute_url()).content.decode()
        self.assertIn(f"val_{patterns.id}=elibelinde", page)
        # And the link really finds the entry.
        response = self.client.get(reverse("entry_list"), {"craft_type": self.kilim.id, f"val_{patterns.id}": "elibelinde"})
        self.assertContains(response, f'href="{entry.get_absolute_url()}"')

    def test_youtube_link_becomes_a_player(self):
        entry = self.add_kilim(video_url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        self.assertEqual(entry.video_embed_url(), "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ")
        self.assertContains(self.client.get(entry.get_absolute_url()), "youtube-nocookie.com/embed/dQw4w9WgXcQ")
        other = self.add_kilim(video_url="https://vimeo.com/12345")
        self.assertEqual(other.video_embed_url(), "")
        self.assertContains(self.client.get(other.get_absolute_url()), "Watch the video")

    def test_still_practiced_is_shown(self):
        self.assertEqual(self.kilim.still_practiced, "yes")
        entry = self.add_kilim()
        self.assertContains(self.client.get(entry.get_absolute_url()), "Yes, it is still made")

    def test_number_boxes_accept_a_comma_in_the_browser(self):
        # type="number" would block "1,5" in the browser before it reaches the server.
        response = self.client.get(reverse("entry_list"), {"craft_type": self.kilim.id})
        self.assertContains(response, 'name="min_2" inputmode="decimal"')

    def test_color_boxes_show_the_color(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("add_entry", args=[self.kilim.id]))
        self.assertContains(response, "--swatch: #b22222")


class DemoDataCommandTests(KilimTestData):
    """update_demo_data runs on every deploy, so it must be careful and repeatable."""

    def test_meter_values_have_no_floating_point_noise(self):
        self.assertEqual(to_base(1.1, "m"), 110)
        self.assertEqual(to_base(1.05, "m"), 105)

    def test_command_updates_only_demo_entries_and_only_once(self):
        admin = User.objects.create_user("admin", "a@example.com", "pass12345!")
        User.objects.create_user("mehmet", "m@example.com", "pass12345!")
        old = (
            "My grandmother wove this kilim for her dowry in the 1960s. She dyed the wool herself with madder root "
            "and indigo. It was in our living room for forty years."
        )
        demo = self.add_kilim(user=admin, personal_story=old)
        # The same title, but from a real user: it must not change.
        real = self.add_kilim(user=self.user, personal_story=old)

        call_command("update_demo_data", verbosity=0)
        call_command("update_demo_data", verbosity=0)

        demo.refresh_from_db()
        real.refresh_from_db()
        self.assertIn("one winter on the loom", demo.personal_story)
        self.assertEqual(real.personal_story, old)
        self.assertTrue(demo.has_parts)
        self.assertEqual(demo.parts.count(), 2)
        # Run twice, but mehmet's story is there only once.
        self.assertEqual(demo.stories.filter(author__username="mehmet").count(), 1)

    def test_command_keeps_a_story_edited_on_the_site(self):
        admin = User.objects.create_user("admin", "a@example.com", "pass12345!")
        demo = self.add_kilim(user=admin, personal_story="My own new text.")
        call_command("update_demo_data", verbosity=0)
        demo.refresh_from_db()
        self.assertEqual(demo.personal_story, "My own new text.")


class FavoriteTests(KilimTestData):
    def test_save_and_unsave_an_entry(self):
        entry = self.add_kilim()
        other = User.objects.create_user("ayse", "a@example.com", "pass12345!")
        self.client.force_login(other)
        self.client.post(reverse("toggle_favorite", args=[entry.id]))
        self.assertTrue(entry.favorites.filter(user=other).exists())
        self.assertContains(self.client.get(reverse("profile", args=["ayse"])), entry.get_absolute_url())
        self.client.post(reverse("toggle_favorite", args=[entry.id]))
        self.assertFalse(entry.favorites.exists())

    def test_saved_entries_are_private(self):
        entry = self.add_kilim()
        other = User.objects.create_user("ayse", "a@example.com", "pass12345!")
        self.client.force_login(other)
        self.client.post(reverse("toggle_favorite", args=[entry.id]))
        self.client.force_login(self.user)
        self.assertNotContains(self.client.get(reverse("profile", args=["ayse"])), "Saved entries")

    def test_saving_needs_login_and_post(self):
        entry = self.add_kilim()
        self.client.logout()
        self.assertEqual(self.client.post(reverse("toggle_favorite", args=[entry.id])).status_code, 302)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("toggle_favorite", args=[entry.id])).status_code, 405)


class FinalApiTests(KilimTestData):
    """The API for the features after the MVP (final release API scenarios)."""

    def test_api_area_and_measurement_filter(self):
        self.add_kilim(title="Kayseri kilim")
        self.add_kilim(title="Bergama kilim", place_name="Bergama", latitude="39.12", longitude="27.18")
        length = self.kilim.attributes.get(name="Length").id
        data = self.client.get(
            "/api/entries/",
            {"craft_type": self.kilim.id, "area": "38,34,39.5,36.5", f"min_{length}": "1.5", f"unit_{length}": "m"},
        ).json()
        self.assertEqual([e["title"] for e in data["results"]], ["Kayseri kilim"])
        # 1.9 m is longer than the 180 cm kilim, so nothing is found.
        data = self.client.get(
            "/api/entries/", {"craft_type": self.kilim.id, f"min_{length}": "1.9", f"unit_{length}": "m"}
        ).json()
        self.assertEqual(data["count"], 0)

    def test_api_place_and_choice_filter(self):
        self.add_kilim(title="Kayseri kilim")
        patterns = self.kilim.attributes.get(name="Patterns").id
        self.assertEqual(self.client.get("/api/entries/", {"place": "kayseri"}).json()["count"], 1)
        data = self.client.get("/api/entries/", {"craft_type": self.kilim.id, f"val_{patterns}": "elibelinde"}).json()
        self.assertEqual(data["count"], 1)
        data = self.client.get("/api/entries/", {"craft_type": self.kilim.id, f"val_{patterns}": "bereket"}).json()
        self.assertEqual(data["count"], 0)

    def test_api_wrong_area_is_an_error(self):
        self.assertEqual(self.client.get("/api/entries/", {"area": "north"}).status_code, 400)

    def test_api_unknown_color_finds_nothing(self):
        self.add_kilim()
        self.assertEqual(self.client.get("/api/entries/", {"color": "purple"}).json()["count"], 0)
        self.assertEqual(self.client.get("/api/entries/", {"color": "red"}).json()["count"], 1)

    def test_api_story(self):
        entry = self.add_kilim()
        url = f"/api/entries/{entry.id}/stories/"
        text = "My grandmother in Sivas had a kilim with the same motif."
        # The owner cannot add a story to their own entry.
        self.assertEqual(self.client.post(url, {"text": text}).status_code, 403)
        other = User.objects.create_user("ayse", "a@example.com", "pass12345!")
        self.client.force_login(other)
        self.assertEqual(self.client.post(url, {"text": "too short"}).status_code, 400)
        response = self.client.post(url, {"text": text})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["author"], "ayse")
        self.assertEqual(self.client.get(f"/api/entries/{entry.id}/").json()["stories"][0]["text"], text)

    def test_api_owner_cannot_comment(self):
        entry = self.add_kilim()
        response = self.client.post(f"/api/entries/{entry.id}/comments/", {"text": "My own kilim."})
        self.assertEqual(response.status_code, 403)

    def test_api_save_and_list_saved(self):
        entry = self.add_kilim()
        url = f"/api/entries/{entry.id}/save/"
        self.client.logout()
        self.assertEqual(self.client.post(url).status_code, 403)
        other = User.objects.create_user("ayse", "a@example.com", "pass12345!")
        self.client.force_login(other)
        self.assertEqual(self.client.post(url).status_code, 201)
        self.assertEqual(self.client.post(url).json(), {"entry": entry.id, "saved": True, "saved_count": 1})
        self.assertEqual(self.client.get("/api/saved/").json()["results"][0]["id"], entry.id)
        self.assertEqual(self.client.delete(url).json()["saved"], False)
        self.assertEqual(self.client.get("/api/saved/").json()["count"], 0)

    def test_new_endpoints_are_in_the_api_docs(self):
        schema = self.client.get("/api/schema/").content
        for path in [b"/api/entries/{id}/stories/", b"/api/entries/{id}/save/", b"/api/saved/", b"area"]:
            self.assertIn(path, schema)


class WorldDemoDataTests(KilimTestData):
    """The loader of the big demo data set. The photo download is replaced by a small picture."""

    DATA = {
        "users": ["amara", "kenji"],
        "craft_types": [
            {
                "name": "Kente cloth",
                "family": "Strip Weaving",
                "domain": "Textile Arts",
                "description": "Strip-woven cloth of the Asante and Ewe.",
                "still": "yes",
                "fields": [
                    ["Width", "m", "cm", [], True, True],
                    ["Fibre", "s", "", ["cotton", "silk", "rayon"], True, True],
                    ["Motifs", "mc", "", ["adwinasa", "sika futoro"]],
                    ["Woven in", "p"],
                ],
            }
        ],
        "entries": [
            {
                "type": "Kente cloth",
                "title": "My father's kente from Bonwire",
                "owner": "amara",
                "place": "Bonwire",
                "lat": 6.78,
                "lng": -1.47,
                "tags": ["ghana", "wedding"],
                "values": {"Width": [1.2, "m"], "Fibre": "cotton", "Motifs": ["adwinasa"], "Woven in": "1975-1978"},
                "parts": [{"name": "Strip", "count": 24, "width": 10, "materials": ["cotton"], "tools": ["strip loom"]}],
                "story": "My father wore this cloth at his wedding in 1978.",
                "photo": 123,
                "date": "2026-10-20",
                "comments": [["kenji", "The strips are so even."]],
                "stories": [["kenji", "I saw weavers in Bonwire work on a cloth like this."]],
                "reports": [["kenji", "wrong_value", "The width looks too small for a man's cloth."]],
            }
        ],
    }

    def run_loader(self, photo):
        import json
        import tempfile
        from unittest import mock

        from archive.management.commands import load_world_demo_data as loader

        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(self.DATA, f)
        with mock.patch.object(loader, "fetch_photo", return_value=photo), mock.patch.object(loader.time, "sleep"):
            call_command("load_world_demo_data", f.name, verbosity=0)

    def photo(self):
        out = io.BytesIO()
        Image.new("RGB", (60, 40), (178, 34, 34)).save(out, "JPEG")
        return out.getvalue(), "A. Photographer, CC BY-SA 4.0, via Wikimedia Commons", "https://commons.wikimedia.org/wiki/File:X.jpg"

    def test_loader_adds_everything_once(self):
        self.run_loader(self.photo())
        self.run_loader(self.photo())
        entry = CraftEntry.objects.get(title="My father's kente from Bonwire")
        self.assertEqual(entry.values.get(definition__name="Width").number, 120)
        self.assertEqual(entry.images.get().credit, "A. Photographer, CC BY-SA 4.0, via Wikimedia Commons")
        # The photo is red, so the guessed color is red.
        self.assertIn("red", [c.name for c in entry.colors.all()])
        self.assertEqual(entry.comments.count(), 1)
        self.assertEqual(entry.stories.count(), 1)
        self.assertEqual(entry.craft_type.path(), "Textile Arts > Strip Weaving > Kente cloth")
        self.assertEqual(entry.values.get(definition__name="Woven in").number, 1975)
        self.assertEqual(entry.parts.get().piece_count, 24)
        self.assertEqual(entry.parts.get().tools.get().name, "strip loom")
        self.assertEqual(Report.objects.filter(entry=entry).count(), 1)
        self.assertEqual(str(entry.created_at.date()), "2026-10-20")
        self.assertFalse(User.objects.get(username="amara").has_usable_password())
        page = self.client.get(entry.get_absolute_url())
        self.assertContains(page, "A. Photographer, CC BY-SA 4.0")

    def test_no_photo_means_no_entry(self):
        self.run_loader(None)
        self.assertFalse(CraftEntry.objects.filter(title="My father's kente from Bonwire").exists())

    def test_missing_file_is_not_an_error(self):
        call_command("load_world_demo_data", "/tmp/does-not-exist.json", verbosity=0)


class FreezeFeatureTests(KilimTestData):
    """
    The last features before the code freeze: any craft can be defined (new
    family and domain, many fields, more units), periods are structured, parts
    have tools, the keyword looks everywhere, and two entries can be compared.
    """

    def type_data(self, **changes):
        data = {
            "name": "Oud",
            "description": "A short-necked lute.",
            "still_practiced": "yes",
            "fields-TOTAL_FORMS": "3",
            "fields-INITIAL_FORMS": "0",
            "fields-MIN_NUM_FORMS": "1",
            "fields-MAX_NUM_FORMS": "60",
            "fields-0-name": "Number of strings",
            "fields-0-data_type": "measurement",
            "fields-0-unit": "pcs",
            "fields-1-name": "Body wood",
            "fields-1-data_type": "multiple",
            "fields-1-allowed_values": "walnut\nmulberry\nrosewood",
            "fields-2-name": "Made in",
            "fields-2-data_type": "period",
        }
        data.update(changes)
        return data

    def test_new_family_and_domain_for_a_niche_craft(self):
        self.client.force_login(self.user)
        data = self.type_data(new_family="Lutes", new_domain="Musical Instruments")
        response = self.client.post(reverse("define_craft_type"), data)
        oud = CraftType.objects.get(name="Oud")
        self.assertRedirects(response, reverse("add_entry", args=[oud.id]))
        self.assertEqual(oud.path(), "Musical Instruments > Lutes > Oud")
        self.assertEqual(oud.attributes.get(name="Number of strings").unit, "pcs")
        # The new family is in the browse tree and can be used by the next type.
        self.assertContains(self.client.get(reverse("browse")), "Lutes")

    def test_new_family_needs_a_domain_and_warns_about_similar_names(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("define_craft_type"), self.type_data(new_family="Lutes"))
        self.assertContains(response, "Say which domain")
        # "Potery" is almost the existing family "Pottery".
        data = self.type_data(new_family="Potery", new_domain="Ceramics and Tiles")
        response = self.client.post(reverse("define_craft_type"), data)
        self.assertContains(response, "A similar family already exists")
        self.assertFalse(CraftType.objects.filter(name="Oud").exists())
        # An existing family typed again is simply used.
        data = self.type_data(new_family="pottery", new_domain="Ceramics and Tiles")
        self.client.post(reverse("define_craft_type"), data)
        self.assertEqual(CraftType.objects.get(name="Oud").category.name, "Pottery")
        self.assertEqual(Category.objects.filter(name__iexact="pottery").count(), 1)

    def test_craft_type_page_can_add_more_fields(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("define_craft_type"))
        self.assertContains(response, 'id="add-field"')
        self.assertContains(response, "fields-__prefix__-name")

    def test_new_units(self):
        self.assertEqual(to_base(2, "l"), 2000)
        self.assertEqual(to_base(10, "in"), 25.4)
        self.assertEqual(to_base(11, "pcs"), 11)
        self.assertEqual(from_base(453.592, "lb"), 1)

    def test_period_is_structured(self):
        period = self.field("Production period")
        self.client.force_login(self.user)
        # Any text is not accepted any more.
        response = self.client.post(
            reverse("add_entry", args=[self.kilim.id]), {**self.kilim_data(), period: "a long time ago"}
        )
        self.assertContains(response, "Write a year (1965)")
        self.assertFalse(CraftEntry.objects.exists())
        for typed, kind, saved, year in [
            ("1965", "", "1965", 1965),
            ("1950 - 1970", "", "1950-1970", 1950),
            ("23.04.1965", "", "1965-04-23", 1965),
            ("19", "century", "19th century", 1800),
            ("", "unknown", "unknown", None),
        ]:
            entry = self.add_kilim(title="Kilim " + (typed or "unknown"), **{period: typed, period + "_unit": kind})
            value = entry.values.get(definition__name="Production period")
            self.assertEqual((value.text, value.number), (saved, year))

    def test_filter_by_years(self):
        period = self.kilim.attributes.get(name="Production period").id
        self.add_kilim(title="Old kilim", **{f"attr_{period}": "1890-1900"})
        self.add_kilim(title="New kilim", **{f"attr_{period}": "1975"})
        response = self.client.get(
            reverse("entry_list"), {"craft_type": self.kilim.id, f"pmin_{period}": "1950", f"pmax_{period}": "1980"}
        )
        self.assertContains(response, "New kilim")
        self.assertNotContains(response, "Old kilim")

    def part(self, **changes):
        data = {
            "has_parts": "True",
            "parts-TOTAL_FORMS": "1",
            "parts-INITIAL_FORMS": "0",
            "parts-MIN_NUM_FORMS": "0",
            "parts-MAX_NUM_FORMS": "30",
            "parts-0-name": "Saddle bag",
            "parts-0-piece_count": "2",
            "parts-0-unit": "cm",
            "parts-0-materials_text": "goat hair",
            "parts-0-techniques_text": "cicim",
            "parts-0-tools_text": "ground loom, kirkit comb",
        }
        data.update(changes)
        return data

    def test_parts_have_tools_and_everything_is_searchable(self):
        entry = self.add_kilim(title="Nomad set", **self.part())
        self.add_kilim(title="Plain kilim")
        self.assertEqual(sorted(t.name for t in entry.parts.get().tools.all()), ["ground loom", "kirkit comb"])
        self.assertContains(self.client.get(entry.get_absolute_url()), "ground loom")
        url = reverse("entry_list")

        def titles(**params):
            page = self.client.get(url, params).content.decode()
            return ("Nomad set" in page, "Plain kilim" in page)

        # The keyword looks in parts, tools, field values and the place, and every word must match.
        self.assertEqual(titles(q="kirkit"), (True, False))
        self.assertEqual(titles(q="goat hair Kayseri elibelinde"), (True, False))
        self.assertEqual(titles(q="goat hair Sivas"), (False, False))
        self.assertEqual(titles(q="natural"), (True, True))
        self.assertEqual(titles(tool="ground loom"), (True, False))
        self.assertEqual(titles(material="goat"), (True, False))
        self.assertEqual(titles(technique="cicim"), (True, False))
        api = self.client.get("/api/entries/", {"tool": "kirkit"}).json()
        self.assertEqual([e["title"] for e in api["results"]], ["Nomad set"])
        self.assertEqual(api["results"][0]["parts"][0]["tools"], ["ground loom", "kirkit comb"])

    def test_compare_two_entries(self):
        first = self.add_kilim(title="Kilim one")
        second = self.add_kilim(title="Kilim two", **{self.field("Length"): "250"})
        page = self.client.get(first.get_absolute_url())
        self.assertContains(page, "Compare this entry with")
        response = self.client.get(reverse("compare"), {"a": first.id, "b": second.id})
        self.assertContains(response, "Kilim one")
        self.assertContains(response, "250 cm")
        rows = {row["name"]: row["same"] for row in response.context["rows"]}
        self.assertFalse(rows["Length"])
        self.assertTrue(rows["Width"])
        self.assertEqual(self.client.get(reverse("compare"), {"a": first.id, "b": "x"}).status_code, 404)

    def test_search_and_entry_forms_still_open(self):
        self.client.force_login(self.user)
        page = self.client.get(reverse("entry_list"), {"craft_type": self.kilim.id})
        self.assertContains(page, "Production period (years)")
        self.assertContains(page, "Material of a part")
        self.assertContains(self.client.get(reverse("add_entry", args=[self.kilim.id])), "A range of years")

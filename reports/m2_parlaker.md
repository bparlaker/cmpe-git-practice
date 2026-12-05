# Milestone 2 (MVP) report - Berker Parlaker

SWE573 Software Development Practice, Fall 2026. Project: **Local Art Archive**.

## Links

- **Repository:** https://github.com/bparlaker/cmpe-git-practice
- **Deployment:** https://local-art-archive.onrender.com
- **API documentation (Swagger UI):** https://local-art-archive.onrender.com/api/docs/
- **Pre-release:** https://github.com/bparlaker/cmpe-git-practice/releases/tag/milestone-2 (0.2.0-beta)
- **Demo video:** https://github.com/bparlaker/cmpe-git-practice/releases/download/milestone-2/mvp-demo.mp4 (attached to the pre-release; a silent screen recording with captions, made with Playwright from a local run with demo data)
- **Test credentials:** in the Moodle text box
- **Wiki:** https://github.com/bparlaker/cmpe-git-practice/wiki ([User Manual](https://github.com/bparlaker/cmpe-git-practice/wiki/User-Manual), [System Manual](https://github.com/bparlaker/cmpe-git-practice/wiki/System-Manual))

## 1. Overview

The Local Art Archive is a website where people record local and traditional crafts, for example a kilim from Kayseri, an ebru from Istanbul or a çini tile from Kütahya. The main idea from class: an entry is not free text. The **craft type** decides which fields a user fills in (sizes with units, techniques, materials, colors, patterns, a map pin). The only free text is the personal story. Because the data is structured, entries can be searched, filtered and compared, and exported as JSON or read through the API.

What works in this release, end to end and deployed:

1. Sign up, log in, log out, profile page.
2. Add an entry: choose a craft type from the category tree, fill in only its fields, units are converted to cm or g, many colors and patterns, tags with suggestions and "Did you mean ...?", a pin on the map, photos.
3. Define a new craft type with its own fields, with a warning for similar names.
4. Browse by category, keyword search, filters by the fields of a craft type (also measurement ranges across units), all entries on a map.
5. Edit and delete own entries. Comments under entries.
6. Report wrong data to the admin only. The admin hides, deletes or dismisses, and all reports on the same thing are closed together.
7. JSON export and a REST API with Swagger documentation.

## 2. Software Requirements Specification

### 2.1 Current SRS

The full SRS with all functional and non-functional requirements and their MoSCoW priority is on the wiki: [Requirements](https://github.com/bparlaker/cmpe-git-practice/wiki/Requirements). The status of each requirement is in section 4 of this report.

### 2.2 Changelog against Milestone 1

1. **FR-2.4 data types changed.** I removed "location" as an attribute data type, because the production place is already the map pin of every entry (FR-5.1). Two location fields would confuse users. I added "short text" (max 100 characters) for names like the maker or the artist.
2. **FR-3.6 has one exception now.** The "short text" type is a small free text field for names. It is limited to 100 characters and only used for names, so the entry stays structured. The personal story is still the only long free text.
3. **FR-3.7 images are optional.** Milestone 1 said "one or more images". Many people do not have a good photo of an old object, and a required photo stopped them from adding the entry. The page shows "no photo yet" instead.
4. **FR-8.1 comments are done.** It was a *Could* without a use case in Milestone 1. I added it for the final release because it was cheap and makes the archive more social. A comment is not entry data.
5. **New: REST API.** The MVP specification asks for API documentation, so I added a read API for entries, craft types, categories and tags, and a comments endpoint. It is not a new user-facing requirement, it is a second way to reach the same data (it supports NFR-8).
6. **Domain model simplified.** A pattern is not its own entity: the patterns of a craft type are the allowed values of its "Patterns" field. A craft type has no approval status: wrong or duplicate types are handled by the similar name warning and by reports. Area (m²) is not in the unit list, because no craft type uses it yet.
7. **Photos are saved in the database.** On the free Render plan the server's disk is reset when the service sleeps, so uploaded photos were lost. Now `archive/storage.py` saves them in PostgreSQL and the `/media/...` URLs stay the same. This is a design change only, the requirements are the same.
8. **Moodle dates.** The MVP is due on 30.11 with the demo on 01.12, not on 17.11 as in my first plan. My plan on the wiki is updated.

## 3. Design documents

- **As implemented now:** [docs/design.md](https://github.com/bparlaker/cmpe-git-practice/blob/main/docs/design.md): architecture, class diagram, a sequence diagram for units, state diagrams, and the design changes since Milestone 1.
- **From Milestone 1:** [Domain Model](https://github.com/bparlaker/cmpe-git-practice/wiki/Domain-Model), [Use Cases](https://github.com/bparlaker/cmpe-git-practice/wiki/Use-Cases), [Mockups](https://github.com/bparlaker/cmpe-git-practice/wiki/Mockups).

## 4. Requirement status

"Completed" means documented, tested and deployed. The test names are in [archive/tests.py](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py). Deployed links go to the live site.

| ID | Requirement | Status | Code | Test | Deployed |
| --- | --- | --- | --- | --- | --- |
| FR-1.1 | Register with username, e-mail, password | Completed | [views.signup](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/views.py#L50) | [test_sign_up_logs_the_user_in](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L45) | [/signup/](https://local-art-archive.onrender.com/signup/) |
| FR-1.2 | Log in and log out | Completed | Django auth, [base.html](https://github.com/bparlaker/cmpe-git-practice/blob/main/templates/base.html) | [test_log_in_with_the_form](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L526), [test_logout_only_works_with_post](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L455) | [/accounts/login/](https://local-art-archive.onrender.com/accounts/login/) |
| FR-1.3 | Profile page with entries and craft types | Completed | [views.profile](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/views.py#L370) | [test_hidden_entry_is_not_listed_anywhere](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L419) | [/users/admin/](https://local-art-archive.onrender.com/users/admin/) |
| FR-2.1 | Category tree with 3 levels | Completed | [models.Category](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/models.py#L18) | [test_browse_shows_entry_count](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L317) | [/browse/](https://local-art-archive.onrender.com/browse/) |
| FR-2.2 | Predefined craft types (Kilim, Ebru, Çini, Miniature) | Completed | [load_initial_data](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/management/commands/load_initial_data.py#L119) | [test_form_shows_only_kilim_fields](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L128) | [/entries/new/](https://local-art-archive.onrender.com/entries/new/) |
| FR-2.3 | Users define new craft types | Completed | [views.define_craft_type](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/views.py#L226) | [test_define_craft_type_suggests_similar_name](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L191) | [/craft-types/new/](https://local-art-archive.onrender.com/craft-types/new/) |
| FR-2.4 | Attribute definitions with data type, unit, values, required | Completed (changed, see 2.2) | [models.AttributeDefinition](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/models.py#L66) | [test_measurement_field_needs_a_unit](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L214) | [/craft-types/new/](https://local-art-archive.onrender.com/craft-types/new/) |
| FR-2.5 | Similar name suggestions (edit distance 2) | Partial: craft type names only, not attribute names | [similar.py](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/similar.py#L38) | [test_typo_is_found](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L178) | [/craft-types/new/](https://local-art-archive.onrender.com/craft-types/new/) |
| FR-3.1 | Add an entry through the craft type fields | Completed | [forms.EntryForm](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/forms.py#L71) | [test_add_kilim_entry](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L135) | [/entries/new/1/](https://local-art-archive.onrender.com/entries/new/1/) |
| FR-3.2 | No extra fields in an entry | Completed | [forms.EntryForm](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/forms.py#L71) | [test_form_shows_only_kilim_fields](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L128) | [/entries/new/1/](https://local-art-archive.onrender.com/entries/new/1/) |
| FR-3.3 | Measurements with units, base unit storage | Completed | [units.py](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/units.py#L40) | [test_length_is_saved_in_cm](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L32) | [/entries/new/1/](https://local-art-archive.onrender.com/entries/new/1/) |
| FR-3.4 | Many colors and patterns | Completed | [models.CraftEntry](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/models.py#L133) | [test_add_kilim_entry](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L135) | [/entries/new/1/](https://local-art-archive.onrender.com/entries/new/1/) |
| FR-3.5 | Structured background information | Completed | [load_initial_data](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/management/commands/load_initial_data.py#L119) | [test_add_kilim_entry](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L135) | [/entries/new/1/](https://local-art-archive.onrender.com/entries/new/1/) |
| FR-3.6 | Only free text: the personal story | Completed, with one exception (see 2.2) | [models.CraftEntry](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/models.py#L133) | [test_form_shows_only_kilim_fields](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L128) | [/entries/new/1/](https://local-art-archive.onrender.com/entries/new/1/) |
| FR-3.7 | Images with a caption | Partial: images are optional now (see 2.2) | [CraftEntry.caption](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/models.py#L191) | [test_detail_page_shows_caption](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L163) | [/entries/1/](https://local-art-archive.onrender.com/entries/1/) |
| FR-3.8 | Edit or delete only own entries | Completed | [views.edit_entry](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/views.py#L135) | [test_only_owner_can_edit_and_delete](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L265) | [/entries/1/edit/](https://local-art-archive.onrender.com/entries/1/edit/) |
| FR-3.9 | Everyone sees the detail page | Completed | [views.entry_detail](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/views.py#L168) | [test_detail_page_shows_caption](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L163) | [/entries/1/](https://local-art-archive.onrender.com/entries/1/) |
| FR-4.1 | Predefined tags | Completed | [load_initial_data](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/management/commands/load_initial_data.py#L119) | [test_tag_suggestions](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L239) | [/entries/new/1/](https://local-art-archive.onrender.com/entries/new/1/) |
| FR-4.2 | Add a new tag | Completed | [EntryForm.clean](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/forms.py#L200) | [test_tag_typo_asks_did_you_mean](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L230) | [/entries/new/1/](https://local-art-archive.onrender.com/entries/new/1/) |
| FR-4.3 | Tag suggestions and "Did you mean" | Completed | [tag_suggest.js](https://github.com/bparlaker/cmpe-git-practice/blob/main/static/js/tag_suggest.js#L1) | [test_tag_typo_asks_did_you_mean](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L230) | [/entries/new/1/](https://local-art-archive.onrender.com/entries/new/1/) |
| FR-5.1 | Map pin or place search | Partial: the map pin is tested, the place search only by hand | [map_picker.js](https://github.com/bparlaker/cmpe-git-practice/blob/main/static/js/map_picker.js#L1) | [test_missing_pin_is_not_saved](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L156) | [/entries/new/1/](https://local-art-archive.onrender.com/entries/new/1/) |
| FR-5.2 | All entries on a map | Completed | [views.map_view](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/views.py#L355) | [test_map_has_a_pin_for_each_entry](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L433) | [/map/](https://local-art-archive.onrender.com/map/) |
| FR-6.1 | Browse through the category tree | Completed | [views.browse](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/views.py#L279) | [test_browse_shows_entry_count](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L317) | [/browse/](https://local-art-archive.onrender.com/browse/) |
| FR-6.2 | Filter by attribute values | Completed | [forms.FilterForm](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/forms.py#L369) | [test_filter_by_length_works_across_units](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L244) | [/entries/?craft_type=1](https://local-art-archive.onrender.com/entries/?craft_type=1) |
| FR-6.3 | Keyword search | Completed | [views.entry_list](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/views.py#L296) | [test_keyword_search](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L412) | [/entries/?q=kilim](https://local-art-archive.onrender.com/entries/?q=kilim) |
| FR-7.1 | Report an entry, craft type or tag | Completed | [views.report_content](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/views.py#L408) | [test_same_user_cannot_report_twice](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L302) | [/report/entry/1/](https://local-art-archive.onrender.com/report/entry/1/) |
| FR-7.2 | Reports only to the admin, nothing changes | Completed | [views.report_queue](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/views.py#L444) | [test_report_goes_only_to_admin_and_changes_nothing](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L276) | [/reports/ (admin)](https://local-art-archive.onrender.com/reports/) |
| FR-7.3 | Admin edits, hides, deletes or dismisses | Completed | [views.resolve_report](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/views.py#L454) | [test_two_reports_on_the_same_entry_are_resolved_together](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L439) | [/reports/ (admin)](https://local-art-archive.onrender.com/reports/) |
| FR-8.1 | Comments on entries | Completed (was a Could) | [views.add_comment](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/views.py#L190) | [CommentTests](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L324) (5 tests) | [/entries/1/#comments](https://local-art-archive.onrender.com/entries/1/#comments) |
| NFR-1 | Deployed at a public URL | Completed | [render.yaml](https://github.com/bparlaker/cmpe-git-practice/blob/main/render.yaml), [storage.py](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/storage.py) | [test_photo_url_sends_the_photo](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L567) | https://local-art-archive.onrender.com |
| NFR-2 | Works on desktop and mobile | Partial: checked at phone size (375 px) in the walkthrough and fixed in #54; phone view in the user tests (tester 2) | [style.css](https://github.com/bparlaker/cmpe-git-practice/blob/main/static/css/style.css) | [PhoneLayoutTests](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L593) (4 tests), user tests | [/](https://local-art-archive.onrender.com/) |
| NFR-3 | Passwords hashed | Completed (Django's default PBKDF2 hasher) | Django auth | [test_password_is_stored_hashed](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L539) | [/signup/](https://local-art-archive.onrender.com/signup/) |
| NFR-4 | Images JPG or PNG, max 5 MB | Completed | [EntryForm.clean_images](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/forms.py#L190) | [test_wrong_image_type_is_refused](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L403), [test_too_big_image_is_refused](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L547) | [/entries/new/1/](https://local-art-archive.onrender.com/entries/new/1/) |
| NFR-5 | Runs with Docker by following the README | Partial: files are ready, not yet tried on a clean machine | [docker-compose.yml](https://github.com/bparlaker/cmpe-git-practice/blob/main/docker-compose.yml) | - | - |
| NFR-6 | 95% of page loads under 3 seconds | Completed for a warm server (see 6.2); the first page after the free server sleeps takes about a minute | - | measured in the browser, 29.11 | [/](https://local-art-archive.onrender.com/) |
| NFR-7 | Automated tests for core features | Completed (57 tests, GitHub Actions) | [tests.yml](https://github.com/bparlaker/cmpe-git-practice/blob/main/.github/workflows/tests.yml) | [tests.py](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py) | - |
| NFR-8 | Structured data, JSON export | Completed | [CraftEntry.to_dict](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/models.py#L164) | [test_json_export](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py#L311) | [/export.json](https://local-art-archive.onrender.com/export.json) |

## 5. API documentation

- **Swagger UI:** https://local-art-archive.onrender.com/api/docs/
- **OpenAPI schema:** https://local-art-archive.onrender.com/api/schema/
- The Swagger page also shows the three examples below (entries, craft type, comment).
- **Code:** [archive/api.py](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/api.py) and [archive/serializers.py](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/serializers.py)

The example responses below come from my local run with the demo data, shortened with `...`. Everyone can read. Writing (comments) needs a login: the session of the website, or basic authentication with cURL. Lists come in pages of 20.

Endpoints in this release:

- `GET /api/entries/` with the filters `q`, `craft_type`, `tag`, `color`, and `GET /api/entries/{id}/`
- `GET /api/craft-types/` and `GET /api/craft-types/{id}/`
- `GET /api/categories/` and `GET /api/categories/{id}/`
- `GET /api/tags/` and `GET /api/tags/{id}/`
- `GET` and `POST /api/entries/{id}/comments/`

### 5.1 Entries with a tag

```bash
curl "https://local-art-archive.onrender.com/api/entries/?tag=kayseri"
```

```json
{
    "count": 1,
    "next": null,
    "previous": null,
    "results": [
        {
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
                "Weight": {"value": 4500.0, "unit": "g"},
                "Weaving technique": ["slit tapestry"],
                "Patterns": ["elibelinde", "koçboynuzu (ram's horn)"],
                ...
            },
            "colors": ["cream", "indigo", "red"],
            "tags": ["dowry", "kayseri"],
            ...
        }
    ]
}
```

### 5.2 A craft type with its fields

```bash
curl "https://local-art-archive.onrender.com/api/craft-types/1/"
```

```json
{
    "id": 1,
    "name": "Kilim",
    "category": "Textile Arts > Flat-woven Rugs",
    "description": "A flat-woven rug without pile, woven on a loom by interlocking the weft threads.",
    "is_predefined": true,
    "entry_count": 3,
    "attributes": [
        {"id": 1, "name": "Width", "data_type": "measurement", "unit": "cm", "allowed_values": [], "required": true, "show_in_caption": true},
        {"id": 4, "name": "Weaving technique", "data_type": "multiple", "unit": "", "allowed_values": ["slit tapestry", "dovetailing", "double interlocking", "cicim", "zili", "sumak"], "required": true, "show_in_caption": false},
        ...
    ]
}
```

### 5.3 Write a comment

```bash
curl -X POST "https://local-art-archive.onrender.com/api/entries/1/comments/" \
  -u USERNAME:PASSWORD \
  -H "Content-Type: application/json" \
  -d '{"text": "The same pattern is on my grandmother'"'"'s kilim in Sivas."}'
```

```json
{
    "id": 3,
    "author": "demo",
    "text": "The same pattern is on my grandmother's kilim in Sivas.",
    "created_at": "2026-11-29T19:17:14.544149+03:00"
}
```

Without a login the answer is `403 Forbidden`. On a hidden entry it is `404 Not Found`.

## 6. Test plan and results

### 6.1 Unit tests

- **What:** every user story of the prototype and the MVP, the units, the similar name check, reports, comments, hidden entries, the API, the photo storage and the phone layout. 57 tests in [archive/tests.py](https://github.com/bparlaker/cmpe-git-practice/blob/main/archive/tests.py).
- **How to run:** `python manage.py test -v 2`
- **When:** GitHub Actions runs them on every push and pull request ([workflow](https://github.com/bparlaker/cmpe-git-practice/blob/main/.github/workflows/tests.yml), [runs](https://github.com/bparlaker/cmpe-git-practice/actions)).
- **Not covered by unit tests:** the JavaScript (map pin, place search, tag suggestions while typing), the look on real phones and page speed (NFR-6). These are checked by hand, by the measurement in 6.2 and in the user tests.

Verbose output (30.11.2026, `python manage.py test -v 2`):

```text
test_log_in_with_the_form (AccountAndUploadTests) ... ok
test_password_is_stored_hashed (AccountAndUploadTests) ... ok
test_too_big_image_is_refused (AccountAndUploadTests) ... ok
test_wrong_password_does_not_log_in (AccountAndUploadTests) ... ok
test_api_cannot_change_entries (ApiTests) ... ok
test_comment_needs_login (ApiTests) ... ok
test_craft_type_has_its_fields (ApiTests) ... ok
test_entry_list_and_detail (ApiTests) ... ok
test_filter_entries (ApiTests) ... ok
test_hidden_entry_is_not_in_the_api (ApiTests) ... ok
test_swagger_page_and_schema (ApiTests) ... ok
test_empty_comment_is_not_saved (CommentTests) ... ok
test_logged_in_user_can_comment (CommentTests) ... ok
test_no_comments_on_hidden_entry (CommentTests) ... ok
test_only_author_or_admin_can_delete (CommentTests) ... ok
test_visitor_cannot_comment (CommentTests) ... ok
test_hidden_entry_is_not_listed_anywhere (FinalReleaseTests) ... ok
test_keyword_search (FinalReleaseTests) ... ok
test_logout_only_works_with_post (FinalReleaseTests) ... ok
test_map_has_a_pin_for_each_entry (FinalReleaseTests) ... ok
test_owner_can_edit_the_title (FinalReleaseTests) ... ok
test_two_reports_on_the_same_entry_are_resolved_together (FinalReleaseTests) ... ok
test_wrong_image_type_is_refused (FinalReleaseTests) ... ok
test_add_entry_needs_login (KilimEntryTests) ... ok
test_add_kilim_entry (KilimEntryTests) ... ok
test_detail_page_shows_caption (KilimEntryTests) ... ok
test_form_shows_only_kilim_fields (KilimEntryTests) ... ok
test_missing_pin_is_not_saved (KilimEntryTests) ... ok
test_missing_required_field_is_not_saved (KilimEntryTests) ... ok
test_pages_send_the_site_as_referer (MapTests) ... ok
test_browse_shows_entry_count (MvpTests) ... ok
test_define_craft_type_suggests_similar_name (MvpTests) ... ok
test_filter_by_length_works_across_units (MvpTests) ... ok
test_filter_by_pattern (MvpTests) ... ok
test_json_export (MvpTests) ... ok
test_measurement_field_needs_a_unit (MvpTests) ... ok
test_only_owner_can_edit_and_delete (MvpTests) ... ok
test_report_goes_only_to_admin_and_changes_nothing (MvpTests) ... ok
test_same_user_cannot_report_twice (MvpTests) ... ok
test_tag_suggestions (MvpTests) ... ok
test_tag_typo_asks_did_you_mean (MvpTests) ... ok
test_families_without_craft_types_are_hidden (PhoneLayoutTests) ... ok
test_fields_come_before_comments (PhoneLayoutTests) ... ok
test_menu_button_has_a_label (PhoneLayoutTests) ... ok
test_search_opens_at_the_results (PhoneLayoutTests) ... ok
test_photo_is_saved_in_the_database (PhotoStorageTests) ... ok
test_photo_url_sends_the_photo (PhotoStorageTests) ... ok
test_two_photos_with_the_same_name_are_both_kept (PhotoStorageTests) ... ok
test_unknown_photo_gives_404 (PhotoStorageTests) ... ok
test_sign_up_logs_the_user_in (SignUpTests) ... ok
test_used_username_shows_an_error (SignUpTests) ... ok
test_exact_same_name_is_not_similar (SimilarNameTests) ... ok
test_turkish_letters_and_case_are_ignored (SimilarNameTests) ... ok
test_typo_is_found (SimilarNameTests) ... ok
test_back_from_base_unit (UnitTests) ... ok
test_length_is_saved_in_cm (UnitTests) ... ok
test_weight_is_saved_in_grams (UnitTests) ... ok
Ran 57 tests in 4.317s
OK
```

### 6.2 Page speed (NFR-6)

On 29.11 I loaded 8 pages of the deployed site 5 times each in the browser (home, browse, search, search with the Kilim filters, map, sign up, `/api/entries/`, `/api/docs/`) and measured the time until the page "load" event.

- 40 page loads, all 40 under 3 seconds
- median 0.30 s, 95th percentile 0.43 s, slowest 0.65 s
- Limit of this test: the archive had few entries, and the server was awake. When the free Render server sleeps, the first request takes about 50 seconds. This is a limit of the free plan, not of the app.

### 6.3 User tests

The protocol (tasks, what I note, success criteria) is in [docs/user-tests.md](https://github.com/bparlaker/cmpe-git-practice/blob/main/docs/user-tests.md).

- **Walkthrough (30.11, not a user test):** the six tasks were done on the live site with an AI assistant using the browser (see AI_USAGE.md), on a phone-sized screen and with a normal test account. All tasks could be finished, sign up was only checked because it needs a real password. It found 7 problems, mostly for phones (5 of them are fixed in #54, the other 2 are planned for the final release): the search results start below a long filter form, step 1 of "Add entry" shows many empty families, the required map pin is at the end of a long form, small checkboxes, comments before the fields on the entry page, a menu button without a label for screen readers, and no field in the report form to say which value is wrong. Details are in [docs/user-tests.md](https://github.com/bparlaker/cmpe-git-practice/blob/main/docs/user-tests.md).
- **Tests with real people (after #54):** two testers, one on a laptop and one in phone view, did the six tasks alone on the live site. Both finished all tasks, 6 of the 12 with some trouble. Both missed a text box in the report form. The real users also found problems that the walkthrough and the unit tests did not: "1,5" with a comma drops the filters, an English "403 CSRF verification failed" page on login, a tap on the map does not fill in the place name, and the length filter is hidden until a craft type is chosen. The fixes are planned for the final release, with the comma and the report text box first. Details are in [docs/user-tests.md](https://github.com/bparlaker/cmpe-git-practice/blob/main/docs/user-tests.md).

## 7. Installation

Full steps: [README](https://github.com/bparlaker/cmpe-git-practice#readme) and the [System Manual](https://github.com/bparlaker/cmpe-git-practice/wiki/System-Manual).

**System requirements:** Python 3.12 and Git, or Docker Desktop (Docker Engine with Compose v2).

**With Docker (app + PostgreSQL):**

```bash
git clone https://github.com/bparlaker/cmpe-git-practice.git
cd cmpe-git-practice
docker compose up --build
docker compose exec web python manage.py createsuperuser
```

Then open http://localhost:8000

**Without Docker (SQLite):**

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py load_initial_data
python manage.py createsuperuser
python manage.py runserver
```

**Environment variables:**

- `SECRET_KEY`: Django's secret key (generated on Render).
- `DEBUG`: `True` locally, `False` on Render.
- `DATABASE_URL`: PostgreSQL address. Without it, SQLite is used.
- `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_PASSWORD`: only on Render, the build creates the admin account from them.

**Deploy on Render:** New > Blueprint, choose this repository. `render.yaml` creates the web service and the PostgreSQL database, `build.sh` installs, migrates and loads the start data.

## 8. Milestone Review

Written after the demo on 01.12, with the feedback I got there. Submitted on its own Moodle assignment.

- **Project status:**
    - **Works:** the core workflow end to end on the deployed site: choose a craft type, fill in only its fields with units, colors, patterns, tags and a map pin, then browse, search and filter by these fields across units, comment, and report wrong data to the admin. JSON export and a REST API with Swagger. Dockerized, 57 unit tests on GitHub Actions.
    - **Does not work well yet:** the points from the user tests in 6.3 (a decimal comma in the number filters, no text box in the report form, an unclear CSRF error page, the place name after a map tap), and the points from the demo below (no parts for multipart crafts, a craft type must hang under a family, few dimension types).
    - **Changed since Milestone 1:** see 2.2.
- **Requirements addressed:** all *Must* and *Should* requirements, with links to the code, the test and the live page for each one in [section 4](#4-requirement-status). Partial: FR-2.5, FR-3.7, FR-5.1, NFR-2 and NFR-5, with the reason in the same table.
- **Deferred or dropped:**
    - FR-2.5 for attribute names: deferred to the final release. Craft type names came first, because duplicate craft types split the archive.
    - NFR-5 (Docker on a clean machine): the files are ready, the test on a clean machine is deferred to the final release.
- **Design changes:** see 2.2 and [docs/design.md](https://github.com/bparlaker/cmpe-git-practice/blob/main/docs/design.md) section 5.
- **Test coverage:** see 6.1. The server side is covered by 57 unit tests, one or more for every user story. Not covered: the JavaScript (map pin, place search, tag suggestions while typing), because it runs only in the browser and I have no browser tests yet. It was checked by hand and in the user tests.
- **Deployment:** https://local-art-archive.onrender.com, dockerized (Dockerfile and docker-compose.yml). Known issues: on the free Render plan the first page after a quiet time takes up to a minute. Photos were lost when the server slept, since #51 they are saved in the database. The OpenStreetMap tiles were blocked until #53, and the map showed a 403 error again in the demo, so I will find the cause and add a fallback before the final demo.
- **Feedback from the demo (01.12):**
    - **Data model:**
        - A craft can have **parts** (for example the parts of a costume or a tent). Each part needs its own dimensions, materials, technique, colors and patterns, not only a photo. Today an entry has one set of fields.
        - **Dimensions** need more types: depth, diameter and radius, not only width, length and weight.
        - A new craft type should **not have to hang under a family**. Almost anything can be a craft (also coins or weapons). A type without a category is allowed, it only does not get the help of a category (for example default fields).
        - What is on the object, how and by whom it was made, is important. The "short name" type and the free "Maker" field are questioned, because they bring free text back.
        - The object must be described in detail and in a structured way, and it must be possible to find it. It should also be clear what counts as a craft and what does not.
    - **Stories and community:**
        - The personal story must be a real, longer story, not one or two sentences. Other users should also be able to add their own story to a craft.
        - A user should not comment on their own entry. Demo comments must be realistic and related.
    - **Interface:**
        - The map showed a 403 error during the demo. Everything must work in the final demo.
        - The report form needs a text box to explain what is wrong.
        - Photos: more than one per entry in the page, zoom in and out, and an alt text when uploading.
        - The period field should use a placeholder instead of the "for example" help text, and offer a year, an exact date or "unknown".
        - Search should be more dynamic and also find related entries, and a search by location is missing.
    - **Demo:** tell the scenario like to a customer, not the pages. Finish each step before explaining it and do not break the flow. Prepare the inputs and paste them, but enter at least one entry live. Use crafts that I know well and that are fully defined.
- **Ideas from the other demos that I will use** (I took notes during all presentations, and some comments to others fit my project too):
    - **Data:** describe a craft as a whole or by parts, with a piece count; each part with its own name, description, materials, technique, tools, colors and patterns; suggestions for materials and tools with an "add new" option; separate fields for cultural information and distinguishing features; "is it still practiced?" (yes / no / unknown); a short description that really says what the object is, useful when the photo is not clear; the date the photo was taken; a link to a video (for example YouTube).
    - **Colors:** a color picker with the color code, and the color name next to each color.
    - **Location:** search by location, and a region instead of one exact pin when the place is not exact. Place names change over time, so the coordinates are kept, not only the name.
    - **Community:** user profiles with their entries, follow and unfollow, a timeline of the people you follow, a "your updates" notification area, a page with all stories, save as favourite and a "copy link" button.
    - **Admin:** a custom admin page for reports and content, instead of only the Django admin. No approval step for every entry, it would be a bottleneck.
    - **Compare:** compare two crafts side by side.
- **Reflection:** the build taught me things the plan did not show.
    - The plan was about pages and fields, but the demo showed that the real question is the **object**: parts, dimensions, who made it and how. My model has one flat set of fields per entry, so a multipart craft cannot be described. I would not have seen this from the requirements alone.
    - A category tree looked natural in the plan, but forcing every craft type under a family is a restriction, not a help.
    - All unit tests passed while the photos disappeared, the map was blocked and real users stumbled on a decimal comma. Passing tests is not the same as a working site. I need to try every change on the live site and on a phone, and test with people earlier.
    - Until 28.11 I committed directly to `main`, and most work came in the last days. Small daily pull requests are better, and the commit history shows it.
- **Plan to the final milestone** (code freeze 06.12, demo 08.12, report 11.12), most important first:
    1. The map works every time on the live site, and a cleaner, more customer-facing look for all pages.
    2. A text box in the report form, a comma in the number filters, a clear CSRF error page, no comments on your own entry.
    3. Craft types without a family (FR-2.1, FR-2.3), a short description for every entry, "is it still practiced?", cultural information and distinguishing features.
    4. Parts for multipart crafts, each part with its own dimensions, materials, technique, colors and patterns (new requirement, design change).
    5. More dimension types (depth, diameter, radius), a better period field (year, exact date or unknown), no free "short name" type for the maker.
    6. Several stories per craft and a stories page, longer and realistic stories and comments in the demo data.
    7. Several photos with zoom, alt text and the date taken, a video link.
    8. Location-based search, related entries, attribute name suggestions (FR-2.5).
    9. Profiles with follow, a timeline and favourites, a custom admin page, compare two crafts, if time allows after 1 to 8.
    10. User manual on the wiki, Docker on a clean machine, v0.9 pre-release on 06.12, final report on 11.12.
    - Small pull requests every day until the code freeze, each with tests.
- **AI usage summary for this period:** full details are in [AI_USAGE.md](https://github.com/bparlaker/cmpe-git-practice/blob/main/AI_USAGE.md).
    - **Tool:** Claude (Anthropic) in the Claude desktop app. It also made the commits, pull requests and wiki edits in the browser while I was logged in. It never saw my passwords or secrets.
    - **What it helped with and reliance:** major generation for the code, the tests, the docs, this report, the demo data and the demo video. Partial generation for the demo script and the preparation notes. The demo feedback above is from my own notes in class.
    - **How I validated it:** 57 unit tests in GitHub Actions, every requirement linked to its code, test and live page (section 4), the tests with real people, and the demo. The AI walkthrough of the user test tasks is labelled as not a user test.
    - **What I modified and why:** photos in the database instead of a paid storage service, real photos with a free license instead of drawn ones, the 5 easy phone fixes before the demo and the 2 bigger ones in the final release, a simpler writing style, and the final plan above from the demo feedback.

## 9. Individual contributions

- **Member:** Berker Parlaker
- **Responsibilities:** this is an individual project, so everything: requirements, design, implementation, tests, deployment, documentation and project management.
- **Main contributions:**
    - Requirements, use cases, domain model, mockups and plan on the wiki (Milestone 1).
    - The Django app: data model, dynamic entry form, units, similar names, tags, map, search and filters, reports and moderation, comments, JSON export and the REST API.
    - 57 unit tests and the GitHub Actions workflow.
    - Docker, Render blueprint and build script.
- **API contribution:** `GET /api/craft-types/{id}/` (section 5.2). It returns a craft type with all its field definitions, so another program can build the same dynamic form as the website. Example call: `curl https://local-art-archive.onrender.com/api/craft-types/1/`.
- **Code-related significant issues:**
    - Prototype: #13 (Docker), #22 to #25 (sign up, kilim entry, map pin, detail page).
    - MVP: #26 to #33 (craft types, tags, search, map, reports, edit and delete, profile, export).
    - After the MVP features: #34 comments (PR #38), #41 REST API (PR #42), #14 Render deploy (PR #40, #45), #35 phone layout (PR #43).
- **Non-code-related significant issues:** #2 to #6 (labels, issues, README and wiki notes), #8 to #12 (requirements, use cases, mockups, plan and domain model).
- **Pull requests:**
    - #38 Comments on entries
    - #39 More tests and CI with GitHub Actions
    - #40 Create the admin account in the Render build
    - #42 REST API with Swagger documentation
    - #43 Phone layout fixes
    - #44 MVP report, design and user test protocol
    - #45 No new Render deploy for documentation changes
    - #46 Page speed measurement in the MVP report
    - #47 Tests for login, password hashing and the photo size limit
    - #48 Example requests and answers on the Swagger page
    - #49 Report with links to the code and the tests, design changes 6 to 8
    - #50 Demo data notes and photo credits
    - #51 Save uploaded photos in the database
    - #52 Docs: photos in the database and a walkthrough of the user test tasks
    - #53 Fix the empty map: send the site address as Referer
    - #54 Phone fixes from the walkthrough of the user test tasks
    - I am the only developer, so I review my own pull requests: I read the diff and wait for the GitHub Actions check before I merge. There were no merge conflicts, because the branches changed different files.
- **Additional information:** until 28.11 I committed directly to `main`. From 29.11 every change goes through a feature branch and a pull request.

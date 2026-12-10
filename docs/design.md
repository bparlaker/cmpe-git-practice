# Design (as implemented)

This page shows the design as it is in the code now (final release, after the MVP demo feedback). The first design from Milestone 1 is on the wiki: [Domain Model](https://github.com/bparlaker/cmpe-git-practice/wiki/Domain-Model), [Use Cases](https://github.com/bparlaker/cmpe-git-practice/wiki/Use-Cases) and [Mockups](https://github.com/bparlaker/cmpe-git-practice/wiki/Mockups). The changes since then are listed at the end.

## 1. Architecture

```mermaid
flowchart LR
    B[Browser] -->|HTML pages| D
    C[Other programs, cURL] -->|JSON| D
    subgraph Render
        D[Django app<br/>gunicorn + WhiteNoise] --> P[(PostgreSQL<br/>data and photos)]
    end
    B -->|map tiles, place search| O[Esri / OpenStreetMap tiles<br/>and Nominatim]
```

- **Django (MTV):** `archive/models.py` (model), `templates/` (template), `archive/views.py` (view, the pages) and `archive/api.py` (the REST API).
- **One app:** everything about the archive is in the `archive` app. The project settings and the main URLs are in `localart/`.
- **Database:** SQLite on my computer, PostgreSQL in Docker and on Render. The `DATABASE_URL` variable decides which one.
- **Photos:** saved in the database too (`archive/storage.py`, table `StoredFile`), not on the disk. The free Render plan resets the disk when the server sleeps, the database is kept.
- **Static files:** WhiteNoise serves the CSS and JavaScript. Bootstrap, Leaflet and Swagger UI come from a CDN.
- **Map:** Leaflet with the Esri street map tiles, and a button on every map to switch to the OpenStreetMap tiles (`static/js/tiles.js`). The OpenStreetMap server blocked the site in the MVP demo (403), and CARTO now needs an API key, so I do not depend on only one tile server. The place search and the place name after a tap on the map use Nominatim.

## 2. Data model

```mermaid
classDiagram
    direction LR
    class Category {
        name
        parent
        level()
    }
    class CraftType {
        name
        description
        is_predefined
        still_practiced
        path()
    }
    class AttributeDefinition {
        name
        data_type
        unit
        allowed_values
        required
        show_in_caption
        order
        choices_list()
    }
    class CraftEntry {
        title
        latitude
        longitude
        place_name
        personal_story
        video_url
        has_parts
        is_hidden
        created_at
        caption()
        video_embed_url()
        to_dict()
    }
    class EntryPart {
        name
        piece_count
        width
        length
        depth
        diameter
        patterns
        size_text()
    }
    class Material {
        name
    }
    class Technique {
        name
    }
    class Story {
        text
        created_at
    }
    class AttributeValue {
        number
        text
        display()
        export_value()
    }
    class EntryImage {
        image
        alt_text
        taken_on
    }
    class Color {
        name
        hex_code
    }
    class Tag {
        name
        is_predefined
    }
    class Comment {
        text
        created_at
    }
    class Report {
        reason
        details
        status
        admin_action
    }
    class User

    Category "1" --> "0..*" Category : children
    Category "0..1" --> "0..*" CraftType
    CraftType "1" *-- "1..*" AttributeDefinition
    CraftType "1" --> "0..*" CraftEntry
    User "1" --> "0..*" CraftEntry : owner
    User "0..1" --> "0..*" CraftType : created_by
    CraftEntry "1" *-- "0..*" AttributeValue
    AttributeValue "0..*" --> "1" AttributeDefinition
    CraftEntry "1" *-- "0..*" EntryImage
    CraftEntry "0..*" --> "0..*" Color
    CraftEntry "0..*" --> "0..*" Tag
    CraftEntry "1" *-- "0..*" Comment
    CraftEntry "1" *-- "0..*" EntryPart
    EntryPart "0..*" --> "0..*" Material
    EntryPart "0..*" --> "0..*" Technique
    EntryPart "0..*" --> "0..*" Color
    CraftEntry "1" *-- "0..*" Story
    User "1" --> "0..*" Story : author
    User "1" --> "0..*" Comment : author
    User "1" --> "0..*" Report : reporter
    Report "0..*" --> "0..1" CraftEntry
    Report "0..*" --> "0..1" CraftType
    Report "0..*" --> "0..1" Tag
```

- The filled diamond is composition: when an entry is deleted, its values, photos, parts, stories and comments are deleted too (`on_delete=CASCADE`).
- A craft type without a family is shown under "Other crafts" (`category` can be empty).
- The dimensions of a part are saved in cm, like every measurement. Materials and techniques are short names that users can add (like tags), so the same "wool" is used by every part.
- A `CraftType` cannot be deleted while it still has entries (`on_delete=PROTECT`).
- A `Report` points to exactly one thing: an entry, a craft type or a tag.

## 3. How a measurement is saved

```mermaid
sequenceDiagram
    actor U as User
    participant F as EntryForm
    participant Un as units.py
    participant DB as Database
    U->>F: Width = 1.2, unit = m
    F->>Un: to_base(1.2, "m")
    Un-->>F: 120 (cm)
    F->>DB: AttributeValue(number=120)
    Note over DB: always cm or g
    U->>F: search "length from 1.5 m"
    F->>Un: to_base(1.5, "m")
    Un-->>F: 150
    F->>DB: number >= 150
```

## 4. States of an entry and a report

```mermaid
stateDiagram-v2
    [*] --> Visible: user saves the entry
    Visible --> Visible: report sent (nothing changes)
    Visible --> Hidden: admin hides it
    Visible --> [*]: owner or admin deletes it
    Hidden --> [*]: admin deletes it
```

```mermaid
stateDiagram-v2
    [*] --> Open: user reports
    Open --> Resolved: admin hides, deletes or dismisses
    Resolved --> [*]
```

## 5. Changes since Milestone 1

1. **Comment** is a new class (FR-8.1). In Milestone 1 it was a *Could* with no design.
2. **Report** and `CraftEntry.is_hidden` were added for the moderation flow (FR-7.1 to FR-7.3).
3. **Attribute data types:** I dropped "location" as a data type, because the production place is already the map pin of the entry. I added "short text" (max 100 characters) for names like the maker or the artist.
4. **Images are optional.** Milestone 1 said "one or more images". Many people do not have a good photo, so an entry can be saved without a photo and the page shows "no photo yet".
5. **REST API** (`archive/api.py`) is a new layer next to the HTML pages. It reuses the same models and the same `export_value()` as the JSON export.
6. **No Pattern class.** In Milestone 1 a pattern was its own entity. Now the patterns of a craft type are the allowed values of its "Patterns" field (multiple choice), like every other choice.
7. **No approval status for craft types.** A new craft type can be used right away. Duplicates are prevented by the similar name warning, wrong types are reported to the admin.
8. **No area unit.** m² is not in the unit list, because no craft type uses it yet.
9. **Photos in the database.** Uploaded photos were saved in a `media` folder on the disk and were lost when the free Render server slept. Now a small storage class saves them in the `StoredFile` table. The URLs (`/media/...`) did not change.

## 6. Changes after the MVP demo (final release)

10. **"Made by" instead of a free "Maker" text.** The demo asked why there is a free text field for the maker. The short text data type is gone: a migration turned the old Maker and Artist fields into a "Made by" choice (a family member, a village weaver or maker, a workshop or master, a known artist, unknown) and mapped the old values. Now the only free text is the story again.
11. **Craft type without a family.** Not every craft fits a family, so `CraftType.category` can be empty and the type is listed under "Other crafts".
12. **Parts (`EntryPart`).** An object can be described as a whole or by its parts (a set of cushions, a costume, a tent). Each part has its own piece count, dimensions, materials, techniques, colors and patterns.
13. **Stories of other people (`Story`).** Other users can add their own story under an entry, and `/stories/` shows all stories. The owner's story stays in `personal_story`.
14. **Photos:** each photo has an alt text and the date it was taken, the gallery has a zoom.
15. **Reports with a text** (`Report.details`) and **no comments on your own entry**.
16. **Location search:** a place name filter and a map area filter (`area=south,west,north,east`).
17. **Smaller additions from the other demos:** a video link, "still made today?" on the craft type, colors as swatches with their code, more dimensions for Çini (thickness, diameter).
18. **Numbers with a comma:** "1,5" is read as 1.5, and the number boxes are text boxes with a decimal keyboard on phones.

## 7. Changes at the code freeze (PR #63)

The idea of this part: any craft from any culture must fit, not only the four Turkish types I started with.

19. **New family and domain from the craft type page.** If no family fits, the user types a new family and, if needed, a new domain (`CraftTypeForm`). The similar name check also runs for the new family name.
20. **More units.** Inch and foot, ounce and pound, ml and litre, and a plain count (`archive/units.py`). Each group has its own base unit (cm, g, ml).
21. **Structured period** (`archive/periods.py`). A period is a year, a range of years, an exact date, a century or "unknown". The first year is read from the text, so the search can filter by years.
22. **Tools.** A part has tools next to its materials and techniques (`Tool`), from a list that grows when a user types a new name.
23. **Wider search** (`archive/search.py`). The keyword looks in every field value, the parts, tags, colors and stories, and every word must be found. There are filters for the material, technique and tool of a part. The search page and the API call the same function.
24. **Compare.** `/compare/?a=..&b=..` shows two entries of the same craft type side by side and marks the rows with a different value.

The class diagram in section 2 shows the model up to point 18. `Tool` (point 22) is not drawn in it. It is built like `Material` and `Technique`.


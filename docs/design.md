# Design (as implemented for the MVP)

This page shows the design as it is in the code now. The first design from Milestone 1 is on the wiki: [Domain Model](https://github.com/bparlaker/cmpe-git-practice/wiki/Domain-Model), [Use Cases](https://github.com/bparlaker/cmpe-git-practice/wiki/Use-Cases) and [Mockups](https://github.com/bparlaker/cmpe-git-practice/wiki/Mockups). The changes since then are listed at the end.

## 1. Architecture

```mermaid
flowchart LR
    B[Browser] -->|HTML pages| D
    C[Other programs, cURL] -->|JSON| D
    subgraph Render
        D[Django app<br/>gunicorn + WhiteNoise] --> P[(PostgreSQL<br/>data and photos)]
    end
    B -->|map tiles, place search| O[OpenStreetMap<br/>and Nominatim]
```

- **Django (MTV):** `archive/models.py` (model), `templates/` (template), `archive/views.py` (view, the pages) and `archive/api.py` (the REST API).
- **One app:** everything about the archive is in the `archive` app. The project settings and the main URLs are in `localart/`.
- **Database:** SQLite on my computer, PostgreSQL in Docker and on Render. The `DATABASE_URL` variable decides which one.
- **Photos:** saved in the database too (`archive/storage.py`, table `StoredFile`), not on the disk. The free Render plan resets the disk when the server sleeps, the database is kept.
- **Static files:** WhiteNoise serves the CSS and JavaScript. Bootstrap, Leaflet and Swagger UI come from a CDN.
- **Map:** Leaflet with OpenStreetMap tiles. The place search uses Nominatim.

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
        is_hidden
        created_at
        caption()
        to_dict()
    }
    class AttributeValue {
        number
        text
        display()
        export_value()
    }
    class EntryImage {
        image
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
        status
        admin_action
    }
    class User

    Category "1" --> "0..*" Category : children
    Category "1" --> "0..*" CraftType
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
    User "1" --> "0..*" Comment : author
    User "1" --> "0..*" Report : reporter
    Report "0..*" --> "0..1" CraftEntry
    Report "0..*" --> "0..1" CraftType
    Report "0..*" --> "0..1" Tag
```

- The filled diamond is composition: when an entry is deleted, its values, photos and comments are deleted too (`on_delete=CASCADE`).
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

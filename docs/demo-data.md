# Demo data on the live site

The live site (https://local-art-archive.onrender.com) has three sets of demo data: 9 first demo entries from Turkey (this part and the two parts below), 226 world demo entries that I added for the final demo (see "World demo data"), and more data that was entered on the live site after the code freeze and is not in this repository (see "Data entered on the live site" at the end). The first 9 are there so the archive is not empty in the demo. The entries, the users `ayse` and `mehmet`, the comments and the personal stories are made up for the demo. The two demo users have no password, nobody can log in with them.

## After the MVP demo

The demo feedback said the stories were too short and that other people should also be able to tell a story. `python manage.py update_demo_data` (in `archive/management/commands/`, run by `build.sh` on every deploy) makes the demo entries richer:

- longer personal stories for the demo entries of `admin`, `ayse` and `mehmet`, only if the story is still the old short one,
- three stories of other demo users under other entries (the "Other people's stories" part of the entry page),
- the Kayseri kilim with its two cushion covers as parts,
- a text for every demo photo that says what it shows (I wrote them by looking at the photos),
- old measurements like 110.00000000000001 rounded to 110.

These texts are made up for the demo too. The command never changes the entries of real users (the user testers) and can run many times.

## Photo credits

The photos are real photos from Wikimedia Commons. They only show what such an object looks like, they are not photos of the objects in the stories. I made them smaller (1200 px) and did not change them in any other way.

- **Grandmother's kilim from Kayseri:** [Vegetable-dyed Turkish Kilim early 20th century](https://commons.wikimedia.org/wiki/File:Vegetable-dyed_Turkish_Kilim_early_20th_century.JPG), photo by Chiswick Chap, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0)
- **Prayer kilim from Sivas:** [Eastern Anatolian kilim, 20th century, Yaşar Museum](https://commons.wikimedia.org/wiki/File:Eastern_Anatolian_kilim,_20th_century,_Ya%C5%9Far_Museum.jpg), photo by Koray, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0)
- **Small prayer rug from Konya:** [Kilim from Sivrihisar, Ankara Vakıf Eserleri Müzesi](https://commons.wikimedia.org/wiki/File:Ankara_Displays_in_Ankara_Vak%C4%B1f_Eserleri_M%C3%BCzesi_Kilim_from_Sivrihisar_in_2012_47.jpg), photo by Dosseman, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0)
- **Kilim from my aunt in Sivas:** [Balikesir Kilim](https://commons.wikimedia.org/wiki/File:Balikesir_Kilim.jpg), public domain
- **Battal ebru from an Istanbul workshop:** [Battal Ebru](https://commons.wikimedia.org/wiki/File:Battal_Ebru.jpg), photo by Akcire.14, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0)
- **Flower ebru from Üsküdar:** [Ebru Sanatı Resim Art](https://commons.wikimedia.org/wiki/File:Ebru_Sanat%C4%B1_Resim_Art.jpg), photo by Brcan, [CC0](http://creativecommons.org/publicdomain/zero/1.0/deed.en)
- **Kütahya tile with tulips:** [Kütahya Ceramics Museum tile 8979](https://commons.wikimedia.org/wiki/File:K%C3%BCtahya_Ceramics_Museum_tile_8979.jpg), photo by Dosseman, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0)
- **Saz leaf tile from Kütahya:** [Kütahya Ceramics Museum tile 8980](https://commons.wikimedia.org/wiki/File:K%C3%BCtahya_Ceramics_Museum_tile_8980.jpg), photo by Dosseman, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0)
- **Matrakçı Nasuh's view of Istanbul (print):** [Matrakçı Nasuh - İstanbul](https://commons.wikimedia.org/wiki/File:Matrak%C3%A7%C4%B1_Nasuh_-_%C4%B0stanbul.jpg), miniature by Matrakçı Nasuh (1537), public domain

## World demo data (for the final demo)

In the MVP demo the feedback was that the archive had only a few entries of two or three Turkish crafts, and that the stories did not read like real life stories. The site should be able to hold any craft from any culture, so for the final demo I prepared a much bigger set.

- **Where it is:** `demo/world.json`, loaded by `python manage.py load_world_demo_data demo/world.json` (`archive/management/commands/`). `build.sh` runs it on every deploy.
- **How much:** 226 entries, 46 new craft types next to the four predefined ones, 186 places in 36 countries, 61 demo users, 107 comments, 47 stories told by other users, 13 reports and 5 entries with separate parts.
- **Which crafts:** kilim, çini, ebru, miniature, Navajo rugs, Persian carpets, suzani, Palestinian embroidery, azulejo, zellige, Delft tiles, Talavera, Pueblo and Mata Ortiz pottery, Japanese tea bowls, onggi, Bolesławiec pottery, matryoshka, kokeshi, alebrijes, Dala horses, Khokhloma, dallah coffee pots, bidriware, samovars, filigree, cloisonné, kente, batik, Uzbek ikat, huipil, Kashmir shawls, bobbin lace, mola, tapa, Huichol bead and yarn art, Ndebele beadwork, Palekh lacquer boxes, Madhubani painting, thangka, Chinese paper cutting, wycinanki, Murano glass, Venetian masks, Imari and Kutani porcelain, Goryeo celadon, carved gourds, pysanky and hei-tiki pendants.
- **New families and domains:** the loader creates a family or a domain when it is not there yet (for example "Beadwork and Adornment", "Festival and Ritual Crafts", "Glass"). This is the same thing a user can do on the "Define a new craft type" page.

### What is made up

- **All of the text is made up.** The stories, the user names, the comments, the stories of other users and the reports are written for the demo with the help of an AI assistant (see `AI_USAGE.md`). They are not real people and not real family histories. I tried to keep the facts about each craft right (materials, techniques, places), but the persons do not exist.
- **The demo users cannot log in.** They are created with an unusable password.
- **Some reports are wrong on purpose**, so I can show in the demo how an admin dismisses a report.

### Photos

- **Source:** every photo comes from Wikimedia Commons. The loader asks the Commons API for the file, and takes it only if the licence starts with CC0, CC BY, CC BY-SA or public domain. Other files are skipped and the entry is not created.
- **Credit:** the author, the licence and a link to the Commons page are saved with the photo (`EntryImage.credit`, `EntryImage.source_url`) and shown under the photo on the entry page. So the credit list is on the site itself and not in this file.
- **Changes:** the loader makes the photo smaller (longest side 1000 px, JPEG) and changes nothing else.
- **Not the object of the story:** the photo shows an object of the same kind. Many are museum pieces. It is not the object that the made-up story is about.

### Why it came after the code freeze

The loader command and everything else in the code was finished before the freeze and is in the v0.9 tag. The data file itself was not finished at that time: the first 48 entries were merged with PR #64 right after the tag, and the other 178 with PR #65. Both pull requests change only `demo/world.json` (and this document), there is no code change in them. I say this openly here and in the final report, because the commits are on `main` after the tag.

### Running it again

The command skips an entry when the same owner already has an entry with the same title. It stops after 8 minutes (`--minutes`) so a deploy does not time out, and the next deploy goes on from there. It can run many times without making duplicates.

## Data entered on the live site (not in the repository)

After the code freeze I did not want to change anything on GitHub, but the archive still had only 50 craft types. So the rest of the demo data was entered through the site itself and the Django admin, with the help of an AI assistant (see `AI_USAGE.md`, part 14). I write it down here so nobody looks for it in `demo/world.json`.

- **07.12.2026, more crafts:** 350 new craft types with one entry each. Every entry has its own owner, a demo user without a password. About 25 of these entries are described by their parts. With them the site has 400 craft types in 12 domains.
- **07.12.2026, a quality pass:** a second paragraph for the personal stories of 111 entries, 259 new comments (every entry has at least one, never by its owner), 30 new stories of other members and 18 new reports with a text (on entries, craft types and tags).
- **08.12.2026, the final demo:** entry 591, "Dedemin aslan başlı lületaşı piposu", was added live in the demo with the `test` account. It was prepared before the demo. Its story is made up, and the photo is "Meerschaum pipe depicting a lion, Museu Frederic Marès" by Joe Mabel from Wikimedia Commons (public domain). On 10.12 its width was corrected from 160 cm to 16 cm (in the demo I typed 160 for millimetres and left the unit on cm).
- **Numbers on 08.12.2026:** 585 visible entries, 400 craft types, 506 places, 415 contributors, 683 comments, 82 stories of other members, 34 open reports.

The same rules as for the world demo data: all persons, stories, comments and reports are made up, and every photo is from Wikimedia Commons with its author and licence under it. The entries, comments and three reports of my real user testers (30.11) were not changed.

**What this means:** this data lives only in the database of the live site. If the database is reset, a new deploy brings back the first 9 entries and the 226 world entries, but not these.

## Known limit

Before PR #51 the photos were saved on the server's disk, and the free Render plan resets that disk when the server sleeps. Now they are saved in the database. If the database is ever reset, I upload the photos again from the links above.

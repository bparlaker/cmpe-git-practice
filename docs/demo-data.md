# Demo data on the live site

The live site (https://local-art-archive.onrender.com) has 9 demo entries, so the archive is not empty in the demo. The entries, the users `ayse` and `mehmet`, the comments and the personal stories are made up for the demo. The two demo users have no password, nobody can log in with them.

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

## Known limit

Before PR #51 the photos were saved on the server's disk, and the free Render plan resets that disk when the server sleeps. Now they are saved in the database. If the database is ever reset, I upload the photos again from the links above.

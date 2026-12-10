# AI usage

This file lists where I used AI in this project: what the AI helped with, how much I relied on it, how I checked the result, and what I changed and why. A short summary is in the MVP report (section 8 of `reports/m2_parlaker.md`) and in the final report (section 3 of `deliverables/final_report_parlaker.pdf`). Parts 1 to 11 are from the MVP, parts 12 to 18 are from the final milestone.

Using AI does not change who is responsible. Everything in this repository is my work to explain and defend, also the parts the AI wrote.

## Tools

- **Claude (Anthropic), in the Claude desktop app (Cowork mode).** I used it in chat, and it also worked in my GitHub repository, on the Render dashboard and on the live site through the browser inside the app, while I was logged in. I logged in myself every time. Claude never typed a password, a token or a secret.
- **Other AI tools:** none.

## Inline comments in the code

The code has no comments that mark single lines or functions as written by AI. Almost all of the code was generated, so such a mark would stand on every function and say nothing. I declare it for whole parts instead, in this file and in the final report, and many commits show Claude as co-author.

## Levels of reliance

- **Suggestion:** the AI gave an idea or pointed out a problem, I wrote or decided the thing myself.
- **Partial generation:** the AI wrote a part, and a real part is mine.
- **Major generation:** the AI wrote most of it from my request, and I directed, checked and asked for changes.

## Summary

I worked on every part of the project myself and in parallel, and I used Claude to generate a large part of the code, tests and text and to help me along the way. So my reliance on AI is high, but the direction, the requirements from class, the decisions and the checks are mine.

What I did not let the AI do:

- Enter my passwords or secrets (GitHub, Render, the admin and test accounts).
- Do the user tests for me. When I asked if Claude could write results for test users, it said no, because that would be fake data. The tests in `docs/user-tests.md` are done with real people, and the AI walkthrough is labelled "not a user test".
- Post on Moodle or submit anything there.
- Give the demos or answer the questions in them.

## Details

In "how I validated" I check two things: is it correct (verification), and is it the right thing for the project and its users (validation).

### 1. Repository setup and Git notes (Milestone 1)

- **What the AI helped with:** labels, issue templates, issues, milestones, the README and the Git notes on the wiki.
- **Reliance:** major generation.
- **How I validated it:** I presented the wiki pages in class, so I went through them and made sure I can explain the Git commands in them.
- **What I modified and why:** I asked for short hyphens instead of long dashes, lists instead of tables, and a less formal style, so it reads like a student's notes and not like a company document. I also asked for one feature branch and pull request per change, and for commits spread over time instead of one big commit.

### 2. Requirements, domain model, use cases, mockups and plan (Milestone 1)

- **What the AI helped with:** the wiki pages for the overview, requirements, domain model, use cases, mockups and plan.
- **Reliance:** major generation, based on the instructor's notes from class that I gave to Claude.
- **How I validated it:** every requirement goes back to a point in my class notes (craft types with their own attributes, units, colors and patterns from lists, tags with "did you mean", reports only to the admin, a pin on the map, free text only for the personal story).
- **What I modified and why:** I moved the dates in the plan when the MVP date changed on Moodle.

### 3. Code of the prototype and the MVP

- **What the AI helped with:** the Django models, forms, views, templates, CSS and JavaScript (map, place search, tag suggestions, similar names).
- **Reliance:** major generation. The code comments are in first person because I asked for that.
- **How I validated it:** a pull request is only merged when the tests pass in GitHub Actions. I used the deployed site myself as admin and with the test account, and every requirement in section 4 of the report links to its code, its test and its page on the live site.
- **What I modified and why:** I asked if the site should require a photo for every entry. I decided not to make it required for now, but every demo entry got a photo.

### 4. Comments, REST API and Swagger

- **What the AI helped with:** comments under entries, the REST API and the Swagger page.
- **Reliance:** major generation.
- **How I validated it:** API tests in `archive/tests.py`, and the Swagger page on the live site shows the endpoints with example requests and answers.
- **What I modified and why:** I added example requests and answers to the Swagger page (PR #48), so the API can be tried without reading the code.

### 5. Tests

- **What the AI helped with:** the unit tests (57 at the MVP, 112 at the code freeze) and the GitHub Actions workflow.
- **Reliance:** major generation.
- **How I validated it:** the tests run on every pull request. In the report each requirement is linked to its test, or it is marked as not tested, so I can see what is covered and what is not (the JavaScript is not).
- **What I modified and why:** I added tests for login, password hashing and the photo size limit (PR #47), because these are the security parts and they were missing.

### 6. User tests and the AI walkthrough

- **What the AI helped with:** the test protocol and the six tasks, and a walkthrough of the tasks in the browser before the real tests.
- **Reliance:** major generation for the protocol and the walkthrough. The tests with real people are mine.
- **How I validated it:** two real people did the tasks on their own. Both finished all tasks and found problems that the walkthrough did not find (a decimal comma, an English CSRF error page, the map tap). The walkthrough only finds problems early, it does not show how a real person thinks, so it is labelled as not a user test.
- **What I modified and why:** I asked to fix the 5 easy problems from the walkthrough now (PR #54), because the demo is also on a phone. The pin at the end of the long form and a text field in the report form are bigger changes, so I moved them to the final release.

### 7. Deployment and fixes on the live site

- **What the AI helped with:** the Docker and Render files, and two fixes: photos saved in the database (PR #51) and the map Referer setting (PR #53).
- **Reliance:** major generation. The Render account, the deploy and the secret values are mine, Claude did not see them.
- **How I validated it:** I found the map problem myself: on the live site the map showed "403 Access blocked". After the fix I checked the live site again and the map worked. After PR #51 the photos stayed after the next deploys and after the server slept.
- **What I modified and why:** for the photos I chose the database over a storage service like S3, because it is free and enough for a class project with a few photos. The limit is written in the code and in `docs/demo-data.md`.

### 8. Demo data on the live site

- **What the AI helped with:** 9 demo entries, two demo users, comments and photos.
- **Reliance:** major generation. The stories and users are made up for the demo, `docs/demo-data.md` says so.
- **How I validated it:** I watched the demo video and asked that everything in it is also on the live site, so the instructor sees the same data. I looked at the photos of the entries one by one.
- **What I modified and why:** the first photos were drawn with code and looked almost the same, so I asked for real photos with a free license instead. Every photo has its author and license in `docs/demo-data.md`.

### 9. Documentation and the milestone report

- **What the AI helped with:** README, the System Manual on the wiki, `docs/`, the milestone report and this file. The User Manual is planned for the final release.
- **Reliance:** major generation.
- **How I validated it:** I asked Claude to explain how it wrote the report, and I read it against the milestone instructions on Moodle before the submission. The links in the report point to real lines in the code and real tests.
- **What I modified and why:** the same style rules as in part 1. For this file I asked for a short, plain list of what the AI did and what I did.

### 10. Demo video

- **What the AI helped with:** a screen recording with captions, made with an automated browser (Playwright) on a local run of the site with the demo data.
- **Reliance:** major generation.
- **How I validated it:** I watched it before I added it to the GitHub release myself.

### 11. Presentations and exam preparation

- **What the AI helped with:** speaking notes for the class presentations, the MVP demo script and scenario, and study material for the midterm. The feedback from the demo comes from my own notes in class.
- **Reliance:** partial generation. I gave the presentations and answer the questions myself.

### 12. Code of the final release (PR #57 to #63)

- **What the AI helped with:** everything that came after the MVP demo: parts, stories of other people, "Made by" as a choice, craft types without a family or with a new family and domain, more units, structured periods, tools, photo texts and credits, location search, related search, compare, saved entries, the new look of the site, and the API for these features. Also 55 new tests.
- **Reliance:** major generation.
- **How I validated it:** 112 unit tests in GitHub Actions on every pull request, checks on the live site after each deploy, and the final demo. What to build came from my own notes of the MVP demo feedback (the milestone review in `reports/m2_parlaker.md`).
- **What I modified and why:** I asked for a second part at the code freeze (PR #63), because the first part still fitted mostly Turkish crafts. A craft from any culture should fit: new families and domains, inch and pound, a century or "unknown" as a period.

### 13. World demo data in the repository (`demo/world.json`)

- **What the AI helped with:** 226 entries from 36 countries with their craft types, demo users, comments, stories and reports, and the loader command that takes the photos from Wikimedia Commons.
- **Reliance:** major generation. All persons and stories are made up, `docs/demo-data.md` says so.
- **How I validated it:** the loader takes a photo only when the licence is CC0, CC BY, CC BY-SA or public domain, and saves the author and the licence with it. Three tests cover the loader.
- **What I modified and why:** I asked for it because the MVP demo feedback said the archive had only a few entries of two or three crafts.

### 14. Demo data entered on the live site after the code freeze (07.12)

- **What the AI helped with:** 350 more craft types with one entry each, every entry under its own demo user without a password. Then a quality pass: longer stories for 111 entries, 259 comments, 30 stories of other members and 18 reports with a text. Claude wrote them and entered them through the site and the Django admin in my logged-in browser.
- **Reliance:** major generation. All of it is made up. It is only in the live database, not in this repository (see `docs/demo-data.md`).
- **How I validated it:** checks on the live site: no entry without a photo and a photo text, no duplicate titles, no empty craft type. The data of my real user testers was not touched.
- **What I modified and why:** I asked for one entry per craft type under its own account, and for stories that read like family stories and not like two sentences. I did not want any change on GitHub after the freeze, so this went in through the site.

### 15. Final demo (08.12)

- **What the AI helped with:** the demo flow, a text file with the values to paste, a study page about meerschaum carving, and help with API questions during the demo session.
- **Reliance:** partial generation. I gave the demo and answered the questions myself.
- **How I validated it:** the flow was tried on the live site before the demo. This found problems that no test had shown (a slow export, an admin page that does not open, a place search that goes to Italy). They are listed in the final report.
- **What is made up:** the entry I added live (a meerschaum pipe, entry 591) was prepared before with Claude. Its story is not a real family story, and the photo is a museum piece from Wikimedia Commons (Joe Mabel, public domain).
- **One correction after the demo:** I had typed the width as 160 (millimetres) and left the unit on cm. On 10.12 Claude corrected it to 16 cm on my instruction. Nothing else in the entry was changed.

### 16. Final report

- **What the AI helped with:** the whole report: the text, the requirement table with links to the lines of the v0.9 tag, the three API scenarios (run for real, the answers are real), a new page speed measurement and the PDF.
- **Reliance:** major generation.
- **How I validated it:** the report follows the list of the Final Milestone Specification point by point. I asked for honest "not completed" marks (FR-2.5 for attribute names, Docker never run). I read it before I signed it.

### 17. Final demo video

- **What the AI helped with:** screenshots of the live site with a caption under each, put together into a video with ffmpeg.
- **Reliance:** major generation.
- **How I validated it:** it shows only real pages of the live site, and its last card says how it was made. Claude added it to the v0.9 release page through my logged-in browser, and the link in the report was checked after the upload.

### 18. Work on GitHub

- **What the AI helped with:** issues, labels, milestones, branches, commits and pull requests were made by Claude through my logged-in browser, on my instruction. That is why the committer of the commits is "GitHub" (the web editor) under my account.
- **Reliance:** major generation.
- **How I validated it:** I decided what goes in and when. A pull request is merged only with a green check of GitHub Actions.

## Where things come from

- **Python libraries** (`requirements.txt`): Django, Django REST framework, drf-spectacular, Pillow, WhiteNoise, gunicorn, dj-database-url, psycopg2. All open source (BSD, MIT or LGPL).
- **Front end from a CDN:** Bootstrap 5.3.3 and Bootstrap Icons (MIT), Leaflet 1.9.4 (BSD-2), Swagger UI (Apache 2.0), the fonts Fraunces and Inter (SIL Open Font License).
- **Map and place search:** Esri World Street Map tiles, OpenStreetMap tiles as a second layer, and Nominatim. The OpenStreetMap data is under the ODbL, so the map shows "© OpenStreetMap contributors".
- **Demo photos:** Wikimedia Commons. For the first 9 photos the author and licence are in `docs/demo-data.md`, for all others they are saved with the photo and shown under it on the site.
- **Django documentation:** `archive/storage.py` follows the "custom storage system" pattern from the Django docs.

## What I learned from using AI here

- AI is fast at writing code and text, but it does not see the running site. Two problems only showed up on the live site: the photos that disappeared after the free server slept, and the map that was blocked. All tests passed in both cases. So passing tests is not the same as a working site, and I have to try the deployed version myself.
- The first version is often "correct" but not good enough. The drawn photos were technically fine but looked the same, and the first report text was too formal. I got better results when I said exactly what was wrong.
- AI can not replace real users. The AI walkthrough found layout problems, but the two real testers found things it missed, for example that "1,5" with a comma breaks the filters. That is why I keep the walkthrough and the real user tests apart.
- I have to be able to explain everything that is in my repository. Because the AI wrote a lot of it, I need to read it and ask "why" until I understand it, especially for the parts I show in the demo.
- In the final milestone I wanted to do more of the checking myself earlier. It worked only in part: the checks before the final demo found real problems, but they came after the code freeze, too late to fix them.
- The most important input in the whole project was not from the AI. It was the feedback in the MVP demo. "What about an object with parts?" changed my data model more than anything else.

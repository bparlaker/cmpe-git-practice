# AI usage

This file lists where I used AI in this project: what the AI helped with, how much I relied on it, how I checked the result, and what I changed and why. A short summary is in the milestone report (section 8 of `reports/m2_parlaker.md`).

Using AI does not change who is responsible. Everything in this repository is my work to explain and defend, also the parts the AI wrote.

## Tools

- **Claude (Anthropic), in the Claude desktop app (Cowork mode).** I used it in chat, and it also worked in my GitHub repository, on the Render dashboard and on the live site through the browser inside the app, while I was logged in. I logged in myself every time. Claude never typed a password, a token or a secret.
- **Other AI tools:** none.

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

- **What the AI helped with:** the unit tests (57 now) and the GitHub Actions workflow.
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

## Where things come from

- **Python libraries** (`requirements.txt`): Django, Django REST framework, drf-spectacular, Pillow, WhiteNoise, gunicorn, dj-database-url, psycopg2. All open source (BSD, MIT or LGPL).
- **Front end from a CDN:** Bootstrap 5.3.3 (MIT) and Leaflet 1.9.4 (BSD-2).
- **Map and place search:** OpenStreetMap tiles and Nominatim. The map data is under the ODbL, so the map shows "© OpenStreetMap contributors".
- **Demo photos:** Wikimedia Commons, every author and license is in `docs/demo-data.md`.
- **Django documentation:** `archive/storage.py` follows the "custom storage system" pattern from the Django docs.

## What I learned from using AI here

- AI is fast at writing code and text, but it does not see the running site. Two problems only showed up on the live site: the photos that disappeared after the free server slept, and the map that was blocked. All tests passed in both cases. So passing tests is not the same as a working site, and I have to try the deployed version myself.
- The first version is often "correct" but not good enough. The drawn photos were technically fine but looked the same, and the first report text was too formal. I got better results when I said exactly what was wrong.
- AI can not replace real users. The AI walkthrough found layout problems, but the two real testers found things it missed, for example that "1,5" with a comma breaks the filters. That is why I keep the walkthrough and the real user tests apart.
- I have to be able to explain everything that is in my repository. Because the AI wrote a lot of it, I need to read it and ask "why" until I understand it, especially for the parts I show in the demo.
- In the final milestone I want to do more of the checking myself earlier: try every change on my phone before merging, and not only at the end.

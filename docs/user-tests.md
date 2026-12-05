# User tests

I ask a few people to use the deployed site without my help, and I write down what happens. This checks if the core workflow works for a real user (validation), not only in my unit tests (verification).

## How I run a test

- One person at a time, on their own phone or laptop, on the deployed site.
- I give them the tasks below one by one and do not help. If they ask, I only say "do what you think is right".
- I take notes: did they finish the task, how long did it take, where did they get stuck, what did they say.
- At the end I ask two questions:
    - What was the hardest part?
    - What would you change?

## Tasks

1. Open the site and find the kilim from Kayseri. What is its width?
2. Sign up with a new account.
3. Add a kilim (or another craft) with a size, at least two colors, one pattern, a tag and a pin on the map.
4. Find all kilims that are longer than 1.5 m.
5. Write a comment under someone else's entry.
6. You think a value of an entry is wrong. Tell the admin about it.

Success means the person finishes the task without my help.

## Walkthrough before the user tests (not a user test)

Before the tests with real people, the six tasks were done on the deployed site on 30.11: first on a phone-sized screen (375 x 812) without saving anything, then tasks 3, 5 and 6 again on a laptop screen with a normal test account (`test`), this time saved. This walkthrough was done with an AI assistant (Claude) that used the site in a browser. It is not a user test: it does not show how a real person thinks, it only finds problems early. See AI_USAGE.md.

- **Task 1 (find the kilim from Kayseri):** done. Menu > Search > keyword "Kayseri" > 1 entry, the card shows 120 x 180 cm and the entry page has a "Width" row. On the home page the kilim is the last of 9 cards, so search is faster than scrolling.
- **Task 2 (sign up):** the form was checked but not sent, because it needs a real password. The rules for the password are shown as a short list under the field. "Letters, digits and @/./+/-/_ only" under the user name is Django's default text and a bit technical.
- **Task 3 (add a kilim):** on the phone the form was sent with mistakes on purpose (no size, no pin, the tag "dowy"): nothing was saved, the title and the tags stayed, every missing field was marked, and the site asked "did you mean dowry?". With the test account the kilim "Small kilim from Bergama" was saved: 80 cm and 1.2 m, two colors, one pattern, the place found with the place search "Bergama". The tag typo "villag" gave "did you mean village?" and all other fields, also the pin, stayed. The page shows 80 x 120 cm.
- **Task 4 (kilims longer than 1.5 m):** done. Choosing "Kilim" loads its filters at once. Length from 1.5 m finds the kilims with 180 cm and 160 cm, not the one with 140 cm.
- **Task 5 (comment):** with the test account a comment was written under ayse's prayer rug. It shows the author and the time, and the author sees a "Delete" button.
- **Task 6 (tell the admin):** the "Report" button is at the top of the entry page. The form has 5 clear reasons and says that only the admin sees the report. With the test account a report "A value is wrong" was sent for mehmet's kilim, and the page said "Your report was sent to the admin". The report queue is not open for the test account (it goes to the admin login).

Problems found on the phone screen:

1. After a search, the results start below the long filter form: about one screen for a keyword, about two screens with the Kilim filters. The page opens at the top, so a user may think nothing happened.
2. Step 1 of "Add entry" lists 7 families with "No craft types yet". Kilim is about 1.5 screens down.
3. The entry form is about 4 screens long and the required map pin is at the very end. After a failed save the message is at the top and the pin error is 4 screens lower. A chosen photo has to be chosen again after a failed save (the browser does not keep it).
4. The checkboxes are small (13 px, rows of 24 px) for fingers.
5. On the entry page the comments come before the table with the fields.
6. The menu button for phones has no text for screen readers.
7. The report form has no field to say which value is wrong, so the admin has to guess.

What I changed after the walkthrough (PR #54): problems 1, 2, 4, 5 and 6 are fixed. The search opens at the results, step 1 of "Add entry" only shows families with craft types, the checkboxes are bigger on phones, the comments come after the fields, and the menu button has a label. Problems 3 (the pin at the end of the form) and 7 (a text field in the report form) need bigger changes and are planned for the final release.

## Results

Two people did the tests on the deployed site on their own, after the fixes in PR #54. I use "Tester 1" and "Tester 2" instead of their names. Both finished all six tasks. "With trouble" means they finished it, but got stuck on the way.

### Tester 1

- Device: laptop
- Task 1: done. Found the kilim from Kayseri with the search box, width 120 cm.
- Task 2: done.
- Task 3: done. Added a kilim from Malatya: 100 x 170 cm, 3 colors, the tree of life pattern. The place search on the map worked.
- Task 4: done with trouble. Found 2 kilims (Sivas 160 cm, Kayseri 180 cm). The length filter only shows up after choosing "Kilim".
- Task 5: done. Wrote a comment under mehmet's kilim from Sivas.
- Task 6: done with trouble. The "Report" button is not shown before login, and the form has no box to explain what is wrong. Reported the Kütahya tile.
- Hardest part: task 4, finding the length filter.
- What they would change: show the length filter from the start, write "width x length" on the cards, add a field choice and a text box to the report form, hide empty categories, put labels on the number boxes of the filters.

### Tester 2

- Device: phone view
- Task 1: done. Found the kilim on the map, width 120 cm. The "JSON" button is at the top of the entry page and the width and length are about two screens lower.
- Task 2: done with trouble. The login page showed the English error "403 CSRF verification failed".
- Task 3: done with trouble. Added an ebru from Tokat: 30 x 45 cm, 3 colors. The ebru form has no pattern field. The error message was about three screens away from the field. A tap on the map put the pin in the wrong place and the place name stayed empty, the place search fixed it.
- Task 4: done with trouble. Found 3 results. The keyword search "kilim 150" found nothing. On the phone the results start on the second screen. Writing "1,5" with a comma drops all the filters.
- Task 5: done. Wrote a comment under the flower ebru from Üsküdar, Turkish letters work. The comment box is at the very end of the page.
- Task 6: done with trouble. Reported that the "Maker" field does not match the story, but could not write this in the form.
- Hardest part: task 3, putting the pin on the map, and the error message that was not on the screen.
- What they would change: a Turkish interface, jump to the wrong field after an error, fill in the place name after a tap on the map, fold the filters on the phone and accept a comma, show width and length at the top of the page, a clear message for the session error.

## What I learned from the tests

- All 12 tasks (6 per tester) were finished, so the core workflow works for real users. 6 of 12 were done with some trouble (2 for Tester 1, 4 for Tester 2).
- The same problems came up as in the walkthrough: the report form needs a text box (both testers), the error message and the map pin on the long form (tester 2), and long filters on the phone.
- The real users also found problems that the walkthrough and the unit tests did not find:
    - "1,5" with a comma drops all filters. In Turkey people write decimals with a comma.
    - An English "403 CSRF verification failed" page on login. I could not repeat it, Django shows it for example when the login form was open for a long time. The page does not say what to do.
    - A tap on the map does not fill in the place name.
    - The length filter is hidden until "Kilim" is chosen, and the keyword search does not understand sizes.
- The entry page shows the JSON button first and the measurements low on the phone.

## What I change after the tests

The demo is on 01.12, so I do not change the code in a hurry before it. These go into the final release, the most important first:

1. Accept a comma in the number filters ("1,5").
2. A text box in the report form, and a choice of the field that is wrong.
3. A clear page for the session (CSRF) error, with a link back to the login.
4. After a failed save, jump to the first field with an error. Fill in the place name after a tap on the map.
5. Show width and length near the top of the entry page and "width x length" on the cards. Move the JSON button down.
6. Show the size filter earlier, or explain that it comes after choosing a craft type.
7. A Turkish interface is a bigger change, I note it for after the course.

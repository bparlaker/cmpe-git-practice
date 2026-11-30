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

Before the tests with real people, the six tasks were done once on the deployed site on 30.11, on a phone-sized screen (375 x 812). This walkthrough was done with an AI assistant (Claude) that used the site in a browser. It is not a user test: it does not show how a real person thinks, it only finds problems early. See AI_USAGE.md.

- **Task 1 (find the kilim from Kayseri):** done. Menu > Search > keyword "Kayseri" > 1 entry, the card shows 120 x 180 cm and the entry page has a "Width" row. On the home page the kilim is the last of 9 cards, so search is faster than scrolling.
- **Task 2 (sign up):** the form was checked but not sent, because it needs a real password. The rules for the password are shown as a short list under the field. "Letters, digits and @/./+/-/_ only" under the user name is Django's default text and a bit technical.
- **Task 3 (add a kilim):** the form was filled and sent with mistakes on purpose (no size, no pin, the tag "dowy"). Nothing was saved, the title and the tags stayed, every missing field was marked, and the site asked "did you mean dowry?". The correct save is covered by the unit test `test_add_kilim_entry` and is left for the real testers.
- **Task 4 (kilims longer than 1.5 m):** done. Choosing "Kilim" loads its filters at once. Length from 1.5 m finds the kilims with 180 cm and 160 cm, not the one with 140 cm.
- **Task 5 (comment):** the comment box and the "Add comment" button are on the entry page. Not sent, so no test comment is left on the live site.
- **Task 6 (tell the admin):** the "Report" button is at the top of the entry page. The form has 5 clear reasons and says that only the admin sees the report. Not sent.

Problems found on the phone screen:

1. After a search, the results start below the long filter form: about one screen for a keyword, about two screens with the Kilim filters. The page opens at the top, so a user may think nothing happened.
2. Step 1 of "Add entry" lists 7 families with "No craft types yet". Kilim is about 1.5 screens down.
3. The entry form is about 4 screens long and the required map pin is at the very end. After a failed save the message is at the top and the pin error is 4 screens lower. A chosen photo has to be chosen again after a failed save (the browser does not keep it).
4. The checkboxes are small (13 px, rows of 24 px) for fingers.
5. On the entry page the comments come before the table with the fields.
6. The menu button for phones has no text for screen readers.

## Results

Each tester gets one block. I fill it in right after the test.

### Tester 1

- Who: (for example "a classmate, uses the web every day, not a developer")
- Device:
- Date:
- Task 1:
- Task 2:
- Task 3:
- Task 4:
- Task 5:
- Task 6:
- Hardest part:
- What they would change:

### Tester 2

- Who:
- Device:
- Date:
- Task 1:
- Task 2:
- Task 3:
- Task 4:
- Task 5:
- Task 6:
- Hardest part:
- What they would change:

### Tester 3

- Who:
- Device:
- Date:
- Task 1:
- Task 2:
- Task 3:
- Task 4:
- Task 5:
- Task 6:
- Hardest part:
- What they would change:

## What I changed after the tests

- (fill in after the tests)

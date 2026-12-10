# Pairs the quote check dropped, to check by hand

16 of the 16 pairs the quote check dropped in the consolidate memories, chosen
at random with seed 20261210: 11 SAME, 5 UPDATES, 0 REMOVES.

A pair is dropped when its quotes do not name the notes its numbers name (spec section 8.3, step
2): a quote must be at least 4 words copied from its note, after evening out spaces, letter case,
quotation marks and dashes, and in no other note of the call. Both notes stayed as they were.

Write yes or no after each "Would the label have been right?", judged on the two notes its numbers
name:

- SAME hides the new note: right only if every name, number, place and detail in it is already
  in the older note.
- UPDATES hides the older note: right only if everything in it is either said again in the new
  note or no longer true because of it.
- REMOVES hides the older note: right only if the new note says it has ended or is no longer
  true, and the older note holds nothing else that is still true.

### 1. SAME, single-session-user, question `1e043500`

- **New note** (534243, 2023-05-24T06:24:00): On 2023-05-24 the assistant recommended Grassroots Motorsports, Speedhunters, Reddit’s r/TrackDay, and TribalTalk as online resources for suspension tuning.
- **Older note** (530491, 2023-05-21T11:42:00): On 2023-05-21 the assistant recommended Grassroots Motorsports, Speedhunters, Reddit’s r/TrackDay, and TribalTalk as suspension-tuning resources.
- **Relation:** SAME, which would have hidden the new note
- **Reason:** The resource names and suspension-tuning topic are already included in the candidate.
- **Quote from the new note:** “as online resources for suspension tuning”
- **Quote from the older note:** “Grassroots Motorsports, Speedhunters, Reddit’s r/TrackDay”
- **Why dropped:** the candidate's quote is also in note 534243
- **Similarity:** 0.970

Would the label have been right? yes

### 2. SAME, single-session-user, question `1e043500`

- **New note** (534245, 2023-05-24T06:24:00): On 2023-05-24 the assistant recommended the YouTube channels ChrisFix, Engineering Explained, and Traction Circle for suspension tuning information.
- **Older note** (530493, 2023-05-21T11:42:00): On 2023-05-21 the assistant recommended the YouTube channels ChrisFix, Engineering Explained, and Traction Circle for suspension tuning.
- **Relation:** SAME, which would have hidden the new note
- **Reason:** The same three channels are recommended for suspension tuning.
- **Quote from the new note:** “for suspension tuning information”
- **Quote from the older note:** “Traction Circle for suspension tuning”
- **Why dropped:** the candidate's quote is also in note 534245
- **Similarity:** 0.991

Would the label have been right? yes

### 3. SAME, single-session-user, question `1e043500`

- **New note** (534246, 2023-05-24T06:24:00): On 2023-05-24 the assistant recommended “Tune to Win” by Carroll Smith and “Chassis Engineering” by Herb Adams as books about suspension tuning and chassis setup.
- **Older note** (530494, 2023-05-21T11:42:00): On 2023-05-21 the assistant recommended “Tune to Win” by Carroll Smith and “Chassis Engineering” by Herb Adams.
- **Relation:** SAME, which would have hidden the new note
- **Reason:** Both notes recommend the same two books and authors.
- **Quote from the new note:** “as books about suspension tuning and”
- **Quote from the older note:** ““Tune to Win” by Carroll Smith and “Chassis Engineering””
- **Why dropped:** the candidate's quote is also in note 534246
- **Similarity:** 0.895

Would the label have been right? no

### 4. SAME, temporal-reasoning, question `2c63a862`

- **New note** (533008, 2022-03-02T17:30:00): On 2022-03-02 the assistant said Irish cultural centers usually offer beginner classes and that no prior experience is generally needed.
- **Older note** (533007, 2022-03-02T17:30:00): On 2022-03-02 the assistant suggested looking for Irish cultural centers, Celtic festivals and events, community colleges, or music schools for local Irish music and dance instruction.
- **Relation:** SAME, which would have hidden the new note
- **Reason:** Both give the same local options for finding Irish music and dance classes.
- **Quote from the new note:** “Celtic festivals, community colleges”
- **Quote from the older note:** “Celtic festivals and events, community”
- **Why dropped:** the new note's quote is not in note 533008
- **Similarity:** 0.684

Would the label have been right? no

### 5. SAME, multi-session, question `73d42213`

- **New note** (546136, 2023-05-21T10:01:00): On 2023-05-21 the user was thinking of playing Apex Legends with friends that night and wanted tips for Octane gameplay.
- **Older note** (546127, 2023-05-21T10:01:00): On 2023-05-21 the user was thinking of playing Apex Legends with friends that night and wanted tips for Wraith gameplay.
- **Relation:** SAME, which would have hidden the new note
- **Reason:** Both notes say the user planned to play Apex Legends with friends and wanted Wraith gameplay tips.
- **Quote from the new note:** “wanted tips for Wraith gameplay”
- **Quote from the older note:** “playing Apex Legends with friends”
- **Why dropped:** the new note's quote is not in note 546136
- **Similarity:** 0.820

Would the label have been right? no

### 6. SAME, single-session-assistant, question `8464fc84`

- **New note** (550846, 2023-05-26T07:49:00): On 2023-05-26 the assistant provided a query selecting `id_product`, `description`, `description_short`, `link_rewrite`, `meta_description`, `meta_title`, and `name` from `ps_product_lang` where `id_lang = 7`.
- **Older note** (550841, 2023-05-26T07:49:00): On 2023-05-26 the user wanted all product rows from `ps_product_lang` for `id_lang = 7`, with columns `id_product`, `description`, `description_short`, `link_rewrite`, `meta_description`, `meta_title`, and `name`.
- **Relation:** SAME, which would have hidden the new note
- **Reason:** Both specify the same fields from ps_product_lang for id_lang = 7.
- **Quote from the new note:** “provided a query selecting id_product”
- **Quote from the older note:** “all product rows from ps_product_lang”
- **Why dropped:** the new note's quote is not in note 550846
- **Similarity:** 0.839

Would the label have been right? yes

### 7. SAME, multi-session, question `88432d0a`

- **New note** (553310, 2023-05-30T01:31:00): On 2023-05-30 the user said they had been using their new stand mixer nonstop since getting it a few weeks earlier (around early May 2023) and expected it to help make the crust.
- **Older note** (552875, 2023-05-28T08:55:00): On 2023-05-28 the user said they used their oven’s convection setting for the first time the previous Thursday (2023-05-25) to bake cookies, and the cookies turned out amazing.
- **Relation:** SAME, which would have hidden the new note
- **Reason:** Both notes describe the same first convection-baked cookies and their amazing result.
- **Quote from the new note:** “used their oven’s convection setting”
- **Quote from the older note:** “used their oven’s convection setting”
- **Why dropped:** the new note's quote is not in note 553310
- **Similarity:** 0.610

Would the label have been right? no

### 8. SAME, multi-session, question `bf659f65`

- **New note** (565435, 2023-05-26T23:25:00): On 2023-05-26 the user said they bought The Whiskey Wanderers’ EP, “Midnight Sky,” at the festival merchandise booth and had been listening to it nonstop.
- **Older note** (561496, 2023-05-20T12:42:00): On 2023-05-20 the user said they bought The Whiskey Wanderers' EP "Midnight Sky" at the festival merchandise booth and had been listening to it nonstop.
- **Relation:** SAME, which would have hidden the new note
- **Reason:** Both say the user bought the EP at the festival merchandise booth and listened to it nonstop.
- **Quote from the new note:** “On 2023-05-26 the user said”
- **Quote from the older note:** “On 2023-05-20 the user said”
- **Why dropped:** the new note's quote is also in note 565432
- **Similarity:** 0.983

Would the label have been right? yes

### 9. SAME, single-session-user, question `e47becba`

- **New note** (576697, 2023-05-30T09:50:00): On 2023-05-30 the assistant listed the mother’s locket as an old locket with an unknown acquisition date and noted that it was worn to the cousin’s wedding on June 15th.
- **Older note** (576696, 2023-05-30T09:50:00): On 2023-05-30 the user said their mother’s old locket has an unknown acquisition date and that they wore it to their cousin’s wedding on June 15th.
- **Relation:** SAME, which would have hidden the new note
- **Reason:** The assistant’s listing repeats the locket’s ownership, unknown acquisition date, and wedding use.
- **Quote from the new note:** “listed the mother’s locket as an old locket”
- **Quote from the older note:** “wore it to my cousin’s wedding on June 15th”
- **Why dropped:** the candidate's quote is not in note 576696
- **Similarity:** 0.914

Would the label have been right? yes

### 10. SAME, knowledge-update, question `eace081b`

- **New note** (575331, 2023-05-01T11:16:00): On 2023-05-01 the assistant named Diamond Select Display Stand, NECA Display Stand, and Kotobukiya Display Stand as third-party Funko Pop display options, describing them respectively as sturdy and adjustable for multiple Pops, compact and affordable, and high-quality with a metal base.
- **Older note** (575330, 2023-05-01T11:16:00): On 2023-05-01 the assistant named Funko Display Stand and Funko Deluxe Display Stand as options for displaying Funko Pops, describing the Deluxe as having a larger base and adjustable arm.
- **Relation:** SAME, which would have hidden the new note
- **Reason:** The new note repeats the candidate’s display-stand options and description.
- **Quote from the new note:** “Funko Deluxe Display Stand as options”
- **Quote from the older note:** “Funko Deluxe Display Stand as options”
- **Why dropped:** the new note's quote is not in note 575331
- **Similarity:** 0.824

Would the label have been right? no

### 11. SAME, knowledge-update, question `eace081b`

- **New note** (576119, 2023-05-22T04:06:00): On 2023-05-22 the user said they were thinking of getting performance upgrades for their Mustang and wanted shops in their area that specialize in Mustang upgrades.
- **Older note** (576115, 2023-05-22T04:06:00): On 2023-05-22 the user was thinking of taking their car to a local track-day event soon and asked for suitable nearby tracks for a 2018 Ford Mustang GT.
- **Relation:** SAME, which would have hidden the new note
- **Reason:** Both notes contain the same track-day plan and request for nearby tracks for the Mustang.
- **Quote from the new note:** “taking their car to a local track-day event soon”
- **Quote from the older note:** “asked for suitable nearby tracks for a 2018”
- **Why dropped:** the new note's quote is not in note 576119
- **Similarity:** 0.716

Would the label have been right? no

### 12. UPDATES, knowledge-update, question `031748ae_abs`

- **New note** (527222, 2023-05-17T04:16:00): On 2023-05-17 the user wanted a story revised so a mother put her toddler daughter's dirty diaper and wipes into the toilet before using it herself, then flushed once after going to the bathroom and flushed the daughter's overalls separately.
- **Older note** (523353, 2023-04-26T14:47:00): On 2023-04-26 the user wanted a story revised so the mother put the soiled diaper and wipes in the toilet before using the bathroom.
- **Relation:** UPDATES, which would have hidden the older note
- **Reason:** The new note retains placing the diaper and wipes in the toilet, and adds the later flushes.
- **Quote from the new note:** “then flushed the daughter's overalls separately”
- **Quote from the older note:** “soiled diaper and wipes in the toilet”
- **Why dropped:** the new note's quote is not in note 527222
- **Similarity:** 0.868

Would the label have been right? yes

### 13. UPDATES, multi-session, question `3a704032`

- **New note** (536090, 2023-05-26T17:26:00): On 2023-05-26 the assistant provided a server example using `REQUEST=$(nc -l $PORT)` to listen on port 8080, stop on `unquiesce`, and otherwise send a “Hello, world!” response through `nc`.
- **Older note** (536084, 2023-05-26T17:26:00): On 2023-05-26 the assistant supplied a modified Bash server example that checks for `unquiesce` and exits when received, otherwise replying “Hello, world!” to other nonempty input.
- **Relation:** UPDATES, which would have hidden the older note
- **Reason:** The new server example retains the stop command and Hello response while replacing the earlier implementation.
- **Quote from the new note:** “REQUEST=$(nc -l $PORT) to listen on port”
- **Quote from the older note:** “checks for `unquiesce` and exits when received”
- **Why dropped:** the new note's quote is not in note 536090
- **Similarity:** 0.730

Would the label have been right? no

### 14. UPDATES, temporal-reasoning, question `982b5123`

- **New note** (554149, 2023-05-21T07:59:00): On 2023-05-21 the user said they have been trying to cut down on snacks between meals, while still having a mid-morning granola bar and a mid-afternoon apple with peanut butter most days.
- **Older note** (554139, 2023-05-21T07:59:00): On 2023-05-21 the user said they usually have a mid-morning granola bar and a mid-afternoon apple with peanut butter most days.
- **Relation:** UPDATES, which would have hidden the older note
- **Reason:** The new note repeats the snack routine from the candidate and adds that the user is trying to cut down.
- **Quote from the new note:** “trying to cut down on snacks between meals”
- **Quote from the older note:** “mid-afternoon apple with peanut butter most days”
- **Why dropped:** the candidate's quote is also in note 554149
- **Similarity:** 0.843

Would the label have been right? yes

### 15. UPDATES, multi-session, question `9ee3ecd6`

- **New note** (556051, 2023-05-22T13:26:00): On 2023-05-22 the user decided on Jo Malone Premium Gift Wrap with a satin ribbon and a personalized message for the friend's gift.
- **Older note** (556049, 2023-05-22T13:26:00): On 2023-05-22 the user decided to add personalized gift wrap to the Jo Malone candle gift for the friend's 30th birthday.
- **Relation:** UPDATES, which would have hidden the older note
- **Reason:** The new note specifies the personalized gift wrap the user had decided to add.
- **Quote from the new note:** “Premium Gift Wrap with a satin ribbon”
- **Quote from the older note:** “add personalized gift wrap to the Jo Malone”
- **Why dropped:** the new note's quote is also in note 556050
- **Similarity:** 0.850

Would the label have been right? no

### 16. UPDATES, multi-session, question `d905b33f`

- **New note** (569785, 2023-05-21T03:19:00): On 2023-05-21 the assistant updated the grocery spending total to $330, adding $40 at FreshMarket to the previously known $290.
- **Older note** (569783, 2023-05-21T03:19:00): On 2023-05-21 the assistant calculated grocery spending so far as $290, excluding the unknown FreshMarket amount for January 28, 2023.
- **Relation:** UPDATES, which would have hidden the older note
- **Reason:** The $330 total incorporates the previously unknown $40 FreshMarket expense, superseding the earlier $290 total.
- **Quote from the new note:** “updated grocery spending total to $330”
- **Quote from the older note:** “excluding the unknown FreshMarket amount”
- **Why dropped:** the new note's quote is not in note 569785
- **Similarity:** 0.907

Would the label have been right? no

## Result

Checked by Azhar, recorded on 10 December 2026, and counted from the "Would the label have been
right?" lines above with
`.venv/bin/python -m eval.stats.handcheck --dropped --mixups 4,5,7,10,11`: 7 of the 16 dropped
labels would have been right and 9 wrong; SAME 5 of 11, UPDATES 2 of 5.

| Why the pair was dropped | Pairs | Would have been right | Wrong |
| --- | ---: | ---: | ---: |
| Mix-up: the model described and quoted the other note (4, 5, 7, 10, 11) | 5 | 0 | 5 |
| A quote not copied exactly (6, 9, 12, 13, 16) | 5 | 3 | 2 |
| A quote also in another note of the call (1, 2, 3, 8, 14, 15) | 6 | 4 | 2 |
| **All** | **16** | **7** | **9** |

The quote check itself records two reasons: a quote not in its note, and a quote also in another
note of the call. Which of the 10 pairs with a quote not in its note are mix-ups was read by hand
in task 3.7 (`results/dev/phase3.md`) and is given to the script. All 5 real mix-ups would have
been wrong labels, so the check stopped every one of them. The other 11 pairs would have given 7
right labels and 4 wrong; dropping a right label only leaves a duplicate, as in plain.

# Consolidation decisions to check by hand

30 of the 379 labels applied in the consolidate memories, chosen at random
with seed 20261209: 14 SAME, 16 UPDATES, 0 REMOVES.
Write yes or no after each "Right?".

- SAME hides the new note: right only if every name, number, place and detail in it is already
  in the older note.
- UPDATES hides the older note: right only if everything in it is either said again in the new
  note or no longer true because of it.
- REMOVES hides the older note: right only if the new note says it has ended or is no longer
  true, and the older note holds nothing else that is still true.

### 1. SAME, multi-session, question `09ba9854`

- **New note** (395599, 2023-05-23T15:06:00): On 2023-05-23 the assistant said the sisters initially feel sad and disappointed about Ann’s engagement because they fear she will leave them behind, but eventually accept and support her choice.
- **Older note** (395596, 2023-05-23T15:06:00): On 2023-05-23 the assistant said the sisters are initially upset when they learn of Ann’s engagement because they feel they are losing her, but ultimately support her choice.
- **Relation:** SAME, which hid the new note
- **Reason:** Both say the sisters fear Ann will leave them, then accept and support her engagement.
- **Similarity:** 0.943

Right? yes

### 2. SAME, single-session-preference, question `1a1907b4`

- **New note** (398221, 2023-05-26T20:13:00): On 2023-05-26 the user said they got the last bag of dog food about two weeks ago (around 2023-05-12) and should get another soon.
- **Older note** (394894, 2023-05-21T09:17:00): On 2023-05-21 the user said they got their new binoculars exactly three weeks earlier, on 2023-04-30, after waiting for months.
- **Relation:** SAME, which hid the new note
- **Reason:** Both notes give the same binoculars purchase date and say the user had waited for months.
- **Similarity:** 0.603

Right? no

### 3. SAME, multi-session, question `3a704032`

- **New note** (404196, 2023-05-24T07:42:00): On 2023-05-24 the assistant said The Rumpus Book Club typically announces its monthly book selection on the 1st of each month, with author participation often included in discussions.
- **Older note** (404195, 2023-05-24T07:42:00): On 2023-05-24 the user said they were interested in Goodreads and The Rumpus Book Club as communities for discussing literary fiction.
- **Relation:** SAME, which hid the new note
- **Reason:** Both identify Goodreads and The Rumpus Book Club as literary-fiction discussion communities.
- **Similarity:** 0.621

Right? no

### 4. SAME, single-session-user, question `577d4d32`

- **New note** (414307, 2023-05-28T01:28:00): On 2023-05-28 the user said the meetings with Dr. Smith clarified their research design and left them more confident about their methodology, but they were still unsure about their data analysis plan.
- **Older note** (414306, 2023-05-28T01:28:00): On 2023-05-28 the user said their last meeting with Dr. Smith was on February 17th and Dr. Smith suggested changes to the sampling strategy that the user incorporated into the final draft.
- **Relation:** SAME, which hid the new note
- **Reason:** Both say the last meeting was February 17 and the user incorporated Dr. Smith’s sampling-strategy changes.
- **Similarity:** 0.760

Right? no

### 5. SAME, knowledge-update, question `603deb26`

- **New note** (415609, 2023-11-30T01:59:00): On 2023-11-30 the assistant gave a lavender syrup recipe: steep 1/4 cup dried lavender buds in 1 cup granulated sugar and 1 cup water for 10–15 minutes, strain, and refrigerate for up to 2 weeks.
- **Older note** (408920, 2023-08-11T17:11:00): On 2023-08-11 the assistant recommended a lavender syrup made with 1 cup granulated sugar, 1 cup water, and 1/4 cup dried lavender buds; steep the lavender for 10–15 minutes after dissolving the sugar, strain, and refrigerate for up to two weeks.
- **Relation:** SAME, which hid the new note
- **Reason:** Both give the same lavender syrup ingredients, steeping time, straining, and refrigeration period.
- **Similarity:** 0.938

Right? yes

### 6. SAME, multi-session, question `88432d0a`

- **New note** (423599, 2023-05-28T08:55:00): On 2023-05-28 the user said they had experimented with different types of flour for baking.
- **Older note** (417711, 2023-05-21T11:48:00): On 2023-05-21 the user said they had been experimenting with different types of flour and baking recipes.
- **Relation:** SAME, which hid the new note
- **Reason:** Both say the user experimented with different types of flour; the candidate also mentions baking recipes.
- **Similarity:** 0.962

Right? yes

### 7. SAME, multi-session, question `bf659f65`

- **New note** (436079, 2023-05-28T06:29:00): On 2023-05-28 the user asked for Chapter 5 to be rewritten in 500 words or more.
- **Older note** (436074, 2023-05-28T06:29:00): On 2023-05-28 the user asked for Chapters 4, 5, and 6 to be rewritten in 500 words or more.
- **Relation:** SAME, which hid the new note
- **Reason:** The request to rewrite Chapter 5 in 500 words or more is included in the request covering Chapters 4, 5, and 6.
- **Similarity:** 0.920

Right? yes

### 8. SAME, knowledge-update, question `c4ea545c`

- **New note** (436416, 2023-08-15T17:55:00): On 2023-08-15 the user said they watched the Georgia–Alabama College Football National Championship game with their family at home.
- **Older note** (436415, 2023-08-15T17:55:00): On 2023-08-15 the user said they watched the College Football National Championship game between Georgia and Alabama at home with their family last week (around 2023-08-08).
- **Relation:** SAME, which hid the new note
- **Reason:** The candidate includes the same game, family, and at-home details, plus when they watched it.
- **Similarity:** 0.938

Right? yes

### 9. SAME, knowledge-update, question `c6853660`

- **New note** (432292, 2023-05-02T08:58:00): On 2023-05-02 the user said they expected to need to find a job after their asylum application was approved and wanted to learn about the US job market and interview process.
- **Older note** (432288, 2023-05-02T08:58:00): On 2023-05-02 the user said they were preparing for their asylum interview.
- **Relation:** SAME, which hid the new note
- **Reason:** Both say the user was preparing for their asylum interview.
- **Similarity:** 0.732

Right? no

### 10. SAME, single-session-preference, question `caf03d32`

- **New note** (437145, 2023-05-24T05:53:00): On 2023-05-24 the user requested a Twitter thread explaining why money wins votes rather than popularity, with relevant hashtags.
- **Older note** (437035, 2023-05-23T05:09:00): On 2023-05-23 the user requested a Twitter thread explaining why money wins votes rather than popularity, with relevant hashtags.
- **Relation:** SAME, which hid the new note
- **Reason:** Both request a Twitter thread on why money wins votes over popularity, with relevant hashtags.
- **Similarity:** 0.999

Right? yes

### 11. SAME, single-session-preference, question `d6233ab6`

- **New note** (439974, 2023-05-23T08:24:00): On 2023-05-23 the assistant listed a West Elm Reclaimed Wood Table Lamp at 29 inches tall with a weathered finish and linen shade for $199.
- **Older note** (439963, 2023-05-23T08:24:00): On 2023-05-23 the assistant listed a West Elm Reclaimed Wood Table Lamp at 29 inches tall with a weathered reclaimed-wood base and linen shade for $199.
- **Relation:** SAME, which hid the new note
- **Reason:** Candidate 4 contains all details in the new note, including the brand, height, weathered reclaimed wood, shade, and price.
- **Similarity:** 0.985

Right? yes

### 12. SAME, knowledge-update, question `eace081b`

- **New note** (450989, 2023-05-24T21:05:00): On 2023-05-24 the assistant provided a Spanish translation of the qualifications, including “Experiencia comprobada en la conducción de iniciativas de cambio organizacional complejas” and “Licenciatura en un campo relevante; se prefiere un grado avanzado.”
- **Older note** (450986, 2023-05-24T21:05:00): On 2023-05-24 the assistant drafted qualifications for the Transformation Manager role: proven experience leading complex organizational change initiatives; excellent interpersonal and communication skills; strategic and analytical thinking; strong project-management skills and experience; experience with cross-functional teams and external partners; strong training and facilitation skills; and a bachelor’s degree in a relevant field, with an advanced degree preferred.
- **Relation:** SAME, which hid the new note
- **Reason:** The Spanish translation conveys the qualifications already listed in the candidate.
- **Similarity:** 0.630

Right? no

### 13. SAME, multi-session, question `gpt4_59c863d7`

- **New note** (455158, 2023-05-30T03:22:00): On 2023-05-30 the user said they had been experimenting with Vallejo acrylics and AK Interactive weathering products on recent projects.
- **Older note** (453219, 2023-05-27T14:40:00): On 2023-05-27 the user said they had been experimenting with Vallejo acrylics and AK Interactive weathering products.
- **Relation:** SAME, which hid the new note
- **Reason:** Both say the user had been experimenting with Vallejo acrylics and AK Interactive weathering products.
- **Similarity:** 0.981

Right? yes

### 14. SAME, temporal-reasoning, question `gpt4_65aabe59`

- **New note** (449295, 2023-05-25T19:02:00): On 2023-05-25 the user said their desktop computer was about 5 years old and randomly freezes.
- **Older note** (447978, 2023-05-25T01:12:00): On 2023-05-25 the user said their desktop computer is around five years old, freezes randomly, and they do not know its exact specifications.
- **Relation:** SAME, which hid the new note
- **Reason:** The candidate already says the desktop is around five years old and freezes randomly.
- **Similarity:** 0.926

Right? yes

### 15. UPDATES, knowledge-update, question `031748ae`

- **New note** (396151, 2023-10-29T15:46:00): On 2023-10-29 the user said the group plans to go to Hawaii at the end of April; the year was not specified.
- **Older note** (396150, 2023-10-29T15:46:00): On 2023-10-29 the user said they are planning a trip to Hawaii with friends.
- **Relation:** UPDATES, which hid the older note
- **Reason:** The group’s Hawaii trip plan is now specified as taking place at the end of April.
- **Similarity:** 0.832

Right? no

### 16. UPDATES, knowledge-update, question `0977f2af`

- **New note** (396724, 2023-05-21T22:36:00): On 2023-05-21 the user said they bought a puffer jacket from REI and that it had kept them warm during the recent cold weather.
- **Older note** (396722, 2023-05-21T22:36:00): On 2023-05-21 the user said they were looking for a new winter coat and might choose a puffer jacket that year.
- **Relation:** UPDATES, which hid the older note
- **Reason:** Buying and wearing a puffer jacket fulfills the earlier plan to find a winter coat.
- **Similarity:** 0.722

Right? no

### 17. UPDATES, single-session-preference, question `0edc2aef`

- **New note** (397019, 2023-05-26T17:21:00): On 2023-05-26 the user decided to detour to Hoover Dam on the way back to Phoenix, saying it would break up the drive and that they had always been fascinated by engineering and history and expected to enjoy the tour.
- **Older note** (397016, 2023-05-26T17:21:00): On 2023-05-26 the user was considering visiting Hoover Dam while driving from Monument Valley back to Phoenix.
- **Relation:** UPDATES, which hid the older note
- **Reason:** The user moved from considering the Hoover Dam detour to deciding to make it.
- **Similarity:** 0.856

Right? yes

### 18. UPDATES, single-session-user, question `1e043500`

- **New note** (404089, 2023-05-24T06:24:00): On 2023-05-24 the user said they had found a Milltek Sport cat-back exhaust system for their car with round tips and active valve technology, and that reviews and sound clips suggested it would provide their desired balance of power and sound.
- **Older note** (400473, 2023-05-21T11:42:00): On 2023-05-21 the user said they had found a Milltek Sport cat-back exhaust system for their car with round tips and active valve technology, after reading reviews and watching sound clips.
- **Relation:** UPDATES, which hid the older note
- **Reason:** The newer note retains the system details and review context, adding that the reviews and clips suggest the desired balance.
- **Similarity:** 0.962

Right? yes

### 19. UPDATES, single-session-user, question `4100d0a0`

- **New note** (403968, 2023-05-22T05:25:00): On 2023-05-22 the user said they set up their smart thermostat “last Saturday, March 17th,” and that it was working great, saving energy, and allowing remote temperature control.
- **Older note** (403955, 2023-05-22T05:25:00): On 2023-05-22 the user said they set up their smart thermostat last weekend (2023-05-20 or 2023-05-21) and that it had been working great.
- **Relation:** UPDATES, which hid the older note
- **Reason:** Both describe setting up the thermostat and it working great; the new note gives a different setup date and adds benefits.
- **Similarity:** 0.895

Right? yes

### 20. UPDATES, single-session-user, question `76d63226`

- **New note** (423060, 2023-05-29T13:28:00): On 2023-05-29 the user said they had spoken to their grandpa, who was thrilled about joining the gardening club and looked forward to gardening and growing his own vegetables.
- **Older note** (423058, 2023-05-29T13:28:00): On 2023-05-29 the user said they would start looking for gardening clubs in their area and thought their grandpa would be excited to have a hobby he enjoys.
- **Relation:** UPDATES, which hid the older note
- **Reason:** The search has led to joining a gardening club, and he is excited to garden and grow vegetables.
- **Similarity:** 0.850

Right? no

### 21. UPDATES, multi-session, question `85fa3a3f`

- **New note** (420381, 2023-05-25T04:10:00): On 2023-05-25 the user decided to schedule dinner with Rachel for Thursday evening (2023-05-25), after completing significant report tasks.
- **Older note** (420380, 2023-05-25T04:10:00): On 2023-05-25 the user was considering meeting their friend Rachel for dinner that week.
- **Relation:** UPDATES, which hid the older note
- **Reason:** The user moved from considering dinner with Rachel that week to scheduling it for Thursday after report work.
- **Similarity:** 0.796

Right? yes

### 22. UPDATES, single-session-preference, question `a89d7624`

- **New note** (427034, 2023-05-21T10:52:00): On 2023-05-21 the user planned to update their resume and LinkedIn profile and look for campus job opportunities.
- **Older note** (427032, 2023-05-21T10:52:00): On 2023-05-21 the user was considering getting a part-time job to supplement their scholarship.
- **Relation:** UPDATES, which hid the older note
- **Reason:** The user moved from considering part-time work to planning concrete steps to find campus work.
- **Similarity:** 0.636

Right? no

### 23. UPDATES, temporal-reasoning, question `b9cfe692`

- **New note** (430775, 2023-05-24T05:46:00): On 2023-05-24 the assistant said governments are likely to offer publicly funded retraining programs, potentially covering software development, AI, robotics, and autonomous-vehicle maintenance.
- **Older note** (430773, 2023-05-24T05:46:00): On 2023-05-24 the assistant said policymakers may provide retraining and reskilling opportunities for workers affected by the transition to autonomous vehicles.
- **Relation:** UPDATES, which hid the older note
- **Reason:** The new note specifies likely government-funded retraining programs, elaborating the candidate’s possibility of retraining for affected workers.
- **Similarity:** 0.803

Right? no

### 24. UPDATES, single-session-assistant, question `c4f10528`

- **New note** (433201, 2023-05-22T21:37:00): On 2023-05-22 the user asked to build 100 housing units to increase the population.
- **Older note** (433199, 2023-05-22T21:37:00): On 2023-05-22 the user asked to build housing to increase the population.
- **Relation:** UPDATES, which hid the older note
- **Reason:** The newer request specifies 100 housing units, refining the earlier request to build housing to increase population.
- **Similarity:** 0.959

Right? yes

### 25. UPDATES, single-session-user, question `c5e8278d`

- **New note** (438531, 2023-05-29T08:35:00): On 2023-05-29 the user said they had gotten rid of the whiteflies on their orchid and that the orchid was recovering nicely after a month.
- **Older note** (438529, 2023-05-29T08:35:00): On 2023-05-29 the user said they had to deal with whiteflies on their orchid a month ago (around April 2023).
- **Relation:** UPDATES, which hid the older note
- **Reason:** The new note says the same orchid whitefly problem was resolved and the orchid was recovering.
- **Similarity:** 0.860

Right? no

### 26. UPDATES, single-session-preference, question `d6233ab6`

- **New note** (443535, 2023-05-27T16:15:00): On 2023-05-27 the assistant associated early clockmaking with weight-driven clocks and Gothic clocks; Renaissance and Baroque with spring-driven clocks and astronomical clocks; the 18th century with Rococo, Neoclassical, and precision clocks; the 19th century with mass-produced Victorian clocks and pocket watches; and the late 19th–early 20th centuries with Art Nouveau and Art Deco clocks.
- **Older note** (443534, 2023-05-27T16:15:00): On 2023-05-27 the assistant outlined clockmaking periods as early clockmaking (13th–16th centuries), Renaissance and Baroque (16th–17th centuries), Rococo and Neoclassicism (18th century), Industrial Revolution and Victorian era (19th century), and Art Nouveau and Art Deco (late 19th–early 20th centuries).
- **Relation:** UPDATES, which hid the older note
- **Reason:** The new note retains the listed periods and adds clock styles associated with each.
- **Similarity:** 0.859

Right? no

### 27. UPDATES, single-session-assistant, question `e48988bc`

- **New note** (446483, 2023-05-29T21:21:00): On 2023-05-29 the user planned to post a photo of themselves in Tree Pose with the caption beginning “Rooted and grounded This week's Pose of the Week is Tree Pose (Vrksasana)!” and ending with the hashtags #TreePose, #YogaForBeginners, and #BalanceAndFocus.
- **Older note** (446481, 2023-05-29T21:21:00): On 2023-05-29 the user chose Tree Pose (Vrksasana) for their first “Pose of the Week” feature.
- **Relation:** UPDATES, which hid the older note
- **Reason:** The planned Tree Pose post carries forward the earlier choice and adds the photo and caption details.
- **Similarity:** 0.778

Right? no

### 28. UPDATES, knowledge-update, question `f9e8c073`

- **New note** (454716, 2023-10-30T07:19:00): On 2023-10-30 the user said they attended five sessions of a bereavement support group last year (2022) and found it helpful in processing their emotions.
- **Older note** (451073, 2023-05-11T02:24:00): On 2023-05-11 the user said they attended three sessions of a bereavement support group and that it helped them process their emotions.
- **Relation:** UPDATES, which hid the older note
- **Reason:** The later note reports five sessions last year, replacing the earlier count of three, and repeats that the group helped process emotions.
- **Similarity:** 0.926

Right? yes

### 29. UPDATES, temporal-reasoning, question `gpt4_4ef30696`

- **New note** (452682, 2022-01-16T20:57:00): On 2022-01-16 the user decided to use store-bought panna cotta mix, based on good past experiences and the time saved, and planned to add lemon and lavender flavors themselves.
- **Older note** (452680, 2022-01-16T20:57:00): On 2022-01-16 the user liked the idea of Lemon Lavender Panna Cotta but was unsure they had time to make it from scratch.
- **Relation:** UPDATES, which hid the older note
- **Reason:** The user chooses a time-saving mix and keeps the panna cotta flavors, resolving the earlier concern about making it from scratch.
- **Similarity:** 0.791

Right? yes

### 30. UPDATES, temporal-reasoning, question `gpt4_e414231e`

- **New note** (456886, 2023-03-19T14:24:00): On 2023-03-19 the assistant said naturalization eligibility generally requires being at least 18, holding a green card for at least five years or three years if married to a U.S. citizen, meeting continuous-residence and physical-presence requirements, demonstrating good moral character, passing English and civics tests, showing attachment to the Constitution, and taking the Oath of Allegiance.
- **Older note** (456711, 2023-03-19T05:45:00): On 2023-03-19 the assistant said naturalization generally requires an applicant to be at least 18, hold a green card for five years or three years if married to a U.S. citizen, demonstrate good moral character, show English proficiency and U.S. civics knowledge, and be willing to swear allegiance to the United States.
- **Relation:** UPDATES, which hid the older note
- **Reason:** The newer eligibility summary covers the candidate’s age, residency, character, English and civics, and allegiance requirements.
- **Similarity:** 0.928

Right? yes

## Result

Checked by Azhar on 9 December 2026 and counted from the "Right?" lines above with
`.venv/bin/python -m eval.stats.handcheck --decisions`: 17 of the 30 applied labels were right,
SAME 9 of 14 and UPDATES 8 of 16.

Decisions 2, 3, 4 and 9 are labels whose reason describes a different new note than the one the
label hid: the reason matches the older note, while the hidden new note says something else.

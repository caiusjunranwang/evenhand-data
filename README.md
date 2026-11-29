# Evenhand data pack: competitor bench test and slot-draw simulation

This folder holds the evidence behind two statements in the Evenhand proposal:

- Part A: a bench test of one budget two-pile automatic card shuffler (ZONJIE), with the raw records.
- Part B: a simulation of the dealing rule Evenhand is designed around (the slot-draw rule), checked against an exact calculation and an independent second implementation.

No Evenhand prototype exists. Part B is a simulation of the rule, not a measurement of a machine.

Part A is the test record of a single unit bought at retail. It describes what that one unit did in our test. It is not a statement about the product line, other units, or the maker.

Corrections are welcome. If you think anything in this record is inaccurate or unfair, please open an issue on this repository, and we will check it against the raw sheets and correct it.

Licence: to be confirmed by the authors.

## Files

| File | What it is |
|---|---|
| `evenhand_slot_draw_sim.py` | Main script. Exact uniform baseline, all simulations, the 4-card check, and the recomputation of the bench data. Writes `results.json` and `RESULTS.md`. |
| `verify_independent.py` | Independent re-check with different code paths (see "Verification"). Writes `verification.json`. |
| `results.json` | Every number produced by the main script, including seeds, parameters and the quotable sentences below. |
| `RESULTS.md` | One table and short notes, generated from `results.json`. |
| `verification.json` | Output of the re-check. `all_agree` is the overall verdict. |
| `zonjie_bench_test/待洗数据_原件副本_1102_2356.xlsx` | Raw record, batch 1 (24 rows), as typed by the tester. Author names and the saved-file path removed from the file metadata; cell content unchanged. |
| `zonjie_bench_test/待洗数据2_原件副本_1102_2356.xlsx` | Raw record, batch 2 (12 rows: 11 attempts and a final note). Same treatment. |
| `zonjie_bench_test/zonjie_raw_batch1.csv`, `zonjie_raw_batch2.csv` | Cell-for-cell CSV export of the two sheets (UTF-8). Columns `c01`–`c54` = output order, `c55` = note. |
| `zonjie_bench_test/zonjie_notes_en.csv` | English translation of every note in the raw sheets. |
| `zonjie_bench_test/export_raw_to_csv.py` | Re-creates the three CSVs from the xlsx files (needs openpyxl). |
| `zonjie_bench_test/exclusion_rules.md` | The exclusion rules in the original Chinese, an English translation, and when each rule was written. |
| `zonjie_bench_test/merge_zonjie.py` | The project's original analysis script (unchanged copy). Produces `ZONJIE_合并清洗.xlsx` and `results_all.json`. Comments are in Chinese. |
| `zonjie_bench_test/ZONJIE_合并清洗.xlsx`, `results_all.json` | Outputs of `merge_zonjie.py` as produced in November 2026. |

## How to reproduce

Requirements: Python 3.8 or later and numpy. scipy is optional (used for p-values; without it they are reported as null). openpyxl is needed only for `export_raw_to_csv.py`, `merge_zonjie.py` and one check in `verify_independent.py`.

```
python evenhand_slot_draw_sim.py      # about 10 s; writes results.json and RESULTS.md
python verify_independent.py          # about 15 s; writes verification.json
```

All random numbers come from fixed seeds (listed in `results.json` under `parameters.seeds`), so a rerun gives identical output. The run that produced the files here used Python 3.14, numpy 2.4.6 and scipy 1.18.0.

## The metric

A 54-card deck starts as two piles of 27. After one pass through a machine we read the output from top to bottom and count the adjacent pairs whose cards came from different starting piles. We call this the number of switches. A machine that merges the two piles by strict alternation gives 53; one that drops one whole pile and then the other gives 1. A uniformly random order gives 27 on average.

The bench test and the simulation count the same thing, but mark the piles differently:

- On the bench, the tester put the left pile face up and the right pile face down and recorded each output card as 1 (face up, so from the left pile) or 2 (face down, from the right pile). The machine does not turn cards over, so orientation identifies the source pile.
- In the simulation the first 27 cards loaded are red and the last 27 are black, so colour identifies the starting half. A colour change in the output is a switch.

Under a uniformly random order the switch count has the same distribution whatever the two groups of 27 are, so the simulated colour count and the bench pile count are directly comparable.

Uniform baseline and 99% range. The exact distribution of the switch count for a uniformly random order of 27 + 27 cards follows from counting runs (dynamic programming in the main script, closed-form run-count formula in the re-check; both give identical integer counts over all C(54,27) orderings). The 99% range is the central one: from the 0.5th to the 99.5th percentile of that exact distribution. It is 18 to 36 switches, and the probability of falling outside it is 0.848% (0.424% below 18 and 0.424% above 36; the distribution is symmetric about 27).

## Part A: competitor bench test

- Machine: ZONJIE two-pile automatic card shuffler (sold on Amazon UK, ASIN B08FR39RKM). One unit. Two motor-driven rollers feed cards alternately from a left and a right tray into a central stack.
- Procedure: the tester loaded 27 cards face up on the left and 27 face down on the right, ran one shuffle, and wrote the output order as 54 codes in one spreadsheet row, with a free-text note. A row with no codes is a run that failed completely.
- Size: two batches, 35 logged attempts in total (24 + 11). Batch 2 row 10 is a single entry for more than 10 consecutive feed failures, so the true number of attempts is higher and unknown. Batch 2 row 12 is the tester's final note that one side no longer worked and could not be repaired; it is not an attempt.
- Exclusion rules (full text in `zonjie_bench_test/exclusion_rules.md`): a run is left out of the switch statistic if (a) the two sides do not show 27 and 27 cards, (b) the note says cards flew out or the order was lost, (c) part of the record was filled in from memory, or (d) the output was produced with human help. Rules (a)–(c) were written after batch 1 was recorded and before batch 2 was run; rule (d) was added after batch 2. Excluded runs still count as attempts.
- Result: 9 complete failures; 6 complete outputs excluded (batch 1 rows 1, 11, 21, 23 by rule a; batch 1 row 19 by rule b; batch 2 row 11 by rule d); 20 outputs analysed. Their switch counts average 37.55 (SD 9.56, range 13 to 50). 14 of the 20 lie outside 18 to 36: 13 above, 1 below. If the machine produced uniformly random orders, the chance of 14 or more of 20 outside the range would be about 4 × 10⁻²⁵.
- Limits: one unit, 20 analysable decks, one tester, codes written by hand. The machine's condition changed during the test (cards became bent, the tester reported a smell and noise, then a repair, then failure).

## Part B: simulation of the slot-draw rule

The drum has 54 slots, one card per slot. Slot i holds card i in loading order (cards 0–26 red, 27–53 black). Before each card is dealt, the controller picks one of the slots that still hold a card, each with equal probability, and that card is dealt.

Rules simulated (100,000 decks each):

1. Slot draw, ideal: as above, no jams.
2. Uniform baseline: Python's `random.shuffle` applied to the 54 cards.
3. Jam control. Each slot has a fixed jam probability per attempt: 30% for jam-prone slots, 0% for the rest. Two layouts: "grouped" (slots 27–53, which hold the black half, are jam-prone) and "alternating" (odd-numbered slots are jam-prone, so both colours are affected). Two jam policies:
   - switch: after a jam the controller draws again, uniformly among the other full slots (if only one slot is left it retries that slot). This breaks the Evenhand rule.
   - retry: the jammed slot is retried until it releases. This is the Evenhand rule.

Random numbers: Python `random.Random` (Mersenne Twister), master seed 20261124, one derived seed per run.

Statistics: mean, SD, and the share of decks outside 18 to 36 for every run; a chi-square goodness-of-fit test of each run against the exact uniform distribution (switch values merged into 29 bins so every bin expects at least 5 decks); a chi-square test of homogeneity and a two-sample Kolmogorov-Smirnov test between rules 1 and 2 (the KS p-value is conservative for discrete data).

4-card check: a 4-card deck has 24 possible orders. We deal 240,000 decks (10,000 expected per order) and test the 24 counts against equal probability with a chi-square test on 23 degrees of freedom. This tests the whole order directly, not just one summary of it. The same test is run for the jam policies (jam-prone slots 2–3, or 1 and 3).

Results (from `results.json`):

| Source | Decks | Mean switches | SD | Outside 18–36 |
|---|---|---|---|---|
| Exact uniform distribution | – | 27.000 | 3.639 | 0.848% |
| Rule 1: slot draw | 100,000 | 26.989 | 3.623 | 0.84% |
| Rule 2: `random.shuffle` | 100,000 | 26.995 | 3.651 | 0.89% |
| Rule 3, grouped, jam then switch slot | 100,000 | 26.229 | 3.727 | 1.26% |
| Rule 3, grouped, jam then retry same slot | 100,000 | 27.002 | 3.643 | 0.85% |
| Rule 3, alternating, jam then switch slot | 100,000 | 27.020 | 3.652 | 0.85% |
| Rule 3, alternating, jam then retry same slot | 100,000 | 26.990 | 3.630 | 0.85% |
| ZONJIE bench test (Part A) | 20 | 37.55 | 9.56 | 14 of 20 |

Two things the simulation shows beyond the headline numbers:

- The share outside 18 to 36 is a weak detector. The jam-then-switch policy in the grouped layout changes it only from 0.85% to 1.26%, although the goodness-of-fit test rejects uniformity decisively.
- In the alternating layout the switch count cannot see the bias at all, because both colours jam equally. The 4-card test catches it (some orders appear 5,372 times, others 16,865 times, against 10,000 expected). The switch count is fit for showing that the ZONJIE output is too regular; it cannot by itself prove a rule is fair. The 4-card test is the more direct check.

## Verification

`verify_independent.py` recomputes the key numbers by different routes and compares them with `results.json` (agreement means |z| < 3 for simulated quantities and exact equality for exact ones):

1. Exact distribution by the closed-form run-count formula instead of dynamic programming.
2. Rule 1 by giving each card a random key and sorting (numpy), instead of drawing slots one at a time. With the first seed tried, the 100,000-deck mean came out at 27.034 against 26.989 in the main run (z = +2.76, inside the threshold but close to it). We kept that seed and added a 1,000,000-deck run of the same method compared with the exact distribution: mean 26.995 (z = −1.25 against 27), goodness of fit p = 0.61.
3. Rule 3 by choosing, at each deal, whether the dealt slot is jam-prone using its exact probability, instead of simulating each jam.
4. The 4-card simulated counts against exact order probabilities, obtained by solving the jam process as a Markov chain.
5. The bench switch counts re-read from the xlsx files with openpyxl instead of the CSV export.
6. Every quotable sentence below appears word for word in this README.

## Quotable sentences

Each sentence below is generated by `evenhand_slot_draw_sim.py` and stored in `results.json` under `quotable_sentences`; the numbers are identical.

1. In our bench test of one ZONJIE two-pile automatic shuffler, 20 of 35 logged attempts (one log entry stands for more than 10 consecutive feed failures) produced a complete 54-card output that passed the exclusion rules; these decks averaged 37.55 switches between the two input piles, against 27 expected for a uniform shuffle, and 14 of the 20 fell outside the 18 to 36 range that a uniform shuffle stays within 99.15% of the time.

2. For a 54-card deck that starts as two piles of 27, the exact number of switches between piles in a uniformly random order has mean 27.00 and standard deviation 3.64, and its central 99% range is 18 to 36 switches; the probability of falling outside that range is 0.85%.

3. In 100,000 simulated 54-card decks loaded as 27 red cards followed by 27 black cards and dealt by the slot-draw rule, in which each card comes from a full slot chosen with equal probability, the number of colour switches averaged 26.99 (standard deviation 3.62), and 0.84% of decks fell outside the 18 to 36 range, compared with 0.85% expected for a perfectly uniform shuffle.

4. The slot-draw results showed no detectable difference from 100,000 decks shuffled with Python's standard random.shuffle (chi-square test of homogeneity, chi-square = 29.7 on 28 degrees of freedom, p = 0.377; two-sample Kolmogorov-Smirnov p = 0.51).

5. With a 4-card deck, 240,000 simulated deals by the slot-draw rule produced each of the 24 possible orders between 9,799 and 10,195 times against 10,000 expected, consistent with every order being equally likely (chi-square = 17.3 on 23 degrees of freedom, p = 0.796).

6. When a jam was instead handled by drawing a different slot, with half of the slots jamming on 30% of attempts, 1.26% of 100,000 simulated decks fell outside the 18 to 36 range against 0.85% for a uniform shuffle, and the mean fell to 26.23 switches (goodness of fit to the uniform distribution p < 0.0001); with same-slot retry under the same jam rates the figures were 0.85% and 27.00 (p = 0.172), in line with a uniform shuffle.

7. When the jam-prone slots were spread evenly through the drum instead of grouped together, the colour-switch count showed no clear bias (0.85% outside the range, mean 27.02, goodness of fit p = 0.253), but the 4-card permutation test still caught the switching rule (chi-square = 39765 on 23 degrees of freedom, p < 0.0001), so the colour count alone cannot certify a dealing rule.

## What this does not show

- The simulation assumes a perfect random number source and a mechanism that deals exactly the slot it is told to. It says nothing about whether a real drum jams, misfeeds or double-feeds.
- The bench test covers one unit of one model.


## Addendum (24 November 2026): cost estimate and proof

This section was appended after the files above were generated. Nothing above it was changed. The two sentences below are written by hand; they are not produced by `evenhand_slot_draw_sim.py` and are not in `results.json`.

New file: `cost_estimate.md`, an English summary of the parts costing done so far for one machine: every priced line, its basis, the unpriced parts, and the arithmetic.

### Cost estimate

8. The cost estimate is not closed: for one machine bought as a single unit, the 30 parts lines priced so far total £14.24 to £15.10 before delivery and £24.45 to £32.83 delivered to the UK, which is 35% to 48% of the £69 target price; 11 of those lines rest on our own estimates, nine further parts have no quote, and no labour, packaging or compliance cost is included.

These figures are neither a production cost nor a proven lower bound. See `cost_estimate.md` for the lines and the limits.

### Proof that the slot-draw rule is uniform

9. Proof that the slot-draw rule is uniform: with n full slots, the card dealt first is any given card with probability 1/n, the next is any given remaining card with probability 1/(n − 1), and so on, so each of the n! possible orders has probability 1/n!, whatever order the cards were loaded in.

The proof assumes a perfect random number source, one card in each slot, and a jammed slot retried until it releases (never skipped). Part B above tests the same rule by simulation, including what happens when a jam is skipped.


## Addendum 2 (24 November 2026, later): two plain restatements

This section was appended after the first addendum. Nothing above it was changed. The two sentences below restate records that are already in this pack. They add no new data and are not in `results.json`.

10. In order, the bench-test log for batch 2 records more than 10 consecutive outright feed failures (row 10), then one output produced after a major repair and with help by hand (row 11), then the tester's final note that one side no longer worked and could not be repaired (row 12).

Source: `zonjie_bench_test/zonjie_notes_en.csv`, rows 2,10 to 2,12, and the raw sheet for batch 2.

11. The parts list behind the cost estimate has 39 lines so far: 30 have a price (19 read from supplier listings and 11 estimated by us) and 9 have no quote.

Source: `cost_estimate.md`, sections A, B and C (26 + 4 priced lines, 9 unquoted lines). Fasteners, connectors and printed structure that the current design adds to the baseline are not yet on the list.

Note on the heading: the heading and opening lines of this README describe the pack as first assembled (bench test and simulation). The pack now also holds the cost estimate and the proof described in the first addendum.


## Addendum 3 (26 November 2026): sales rank when the unit was bought

This section was appended after publication. Nothing above it was changed.

12. When we bought the test unit on 1 November 2026, its Amazon UK listing carried the "#1 Best Seller" badge for Card Shufflers; we noted this that day but did not keep a screenshot of the badge. By 24 November 2026 the same listing ranked 2 in Card Shufflers (archived copy: https://web.archive.org/web/20261124121956/https://www.amazon.co.uk/dp/B08FR39RKM).

13. On 24 November 2026 the same listing showed "RRP: £14.99" with a sale price of £12.09, "4.1 out of 5 stars", "2,301 global ratings" and star shares of 56%, 21%, 11%, 3% and 9% (5 to 1 stars). The archived copy above keeps the rank and ratings but not the price block.

## Addendum 4 (27 November 2026): notes on the bench-test record, and licence

This section was appended after publication. Nothing above it was changed, and no number above changes. `zonjie_bench_test/ZONJIE_合并清洗.xlsx` was regenerated with `merge_zonjie.py` on this date because the earlier copy would not open; `results_all.json` from the same run is byte-identical to the published one.

14. In batch 1, rows 5, 8 and 15, the notes record a tail or partial failure. Either one tray emptied early, or the last cards stuck in a tray and were taken out by hand; the tester did not record which. In both cases the remaining cards (the last 7, 9 and 12 of the row) all came from one side, so they add no switches and the row's count is the same either way. These rows are analysed. Without them, 17 decks average 38.53 switches and 13 fall outside 18 to 36.

15. Two of the nine rows counted above as complete failures (batch 2, rows 5 and 6) have notes that describe the same poor-shuffle fault as row 4 and say the output was not written down. They are unrecorded outputs, not necessarily feed failures, and their switch counts are unknown. Rows 4 and 8, which the notes describe as the same fault, gave 21 and 13.

16. Sensitivity. Putting back the five machine outputs excluded by rules (a) and (b) gives 25 decks, mean 38.36 switches, 18 outside 18 to 36. Dropping all seven analysed rows whose notes mention any problem (batch 1 rows 5, 8 and 15; batch 2 rows 1, 2, 4 and 8) gives 13 decks, mean 42.69, 12 outside.

17. Four of the 26 recorded outputs do not show 27 and 27 cards (rule a), so about 15% of recorded rows contain a hand-transcription error. One miscoded card changes a row's switch count by at most 2.

Sources: `zonjie_bench_test/zonjie_notes_en.csv` and the two raw CSV files; the figures can be recomputed from them with the switch definition in Part A.

Licence, replacing the note near the top of this file: data, notes and text are released under CC BY 4.0; the Python scripts are released under the MIT License. See `LICENSE`.

## Addendum 5 (28 November 2026): two clarifications

This section was appended after publication. Nothing above it was changed.

18. The two feed wheels that Part A calls "rollers" are the parts the product listing calls "gears" ("innovative gears on each side to smoothly and accurately feed the playing cards into the tray") and the bench-test notes call "feed gears".

19. On 28 November 2026 the live Amazon UK listing (https://www.amazon.co.uk/dp/B08FR39RKM) still showed "RRP: £14.99", with a Black Friday deal price of £12.09 and 2,304 ratings, and recorded our purchase of the unit on 1 November 2026.

## Addendum 6 (29 November 2026): the printed scale model

This section was appended after publication. Nothing above it was changed.

20. We have 3D-printed a scale model of the Evenhand machine at 0.57 of full size, in two halves; one shows the hopper, the 54-slot drum and the parts in the base. It is a display piece with no moving parts. Photograph: `scale_model/mini_model.jpg`.

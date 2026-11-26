# -*- coding: utf-8 -*-
"""Export the two raw ZONJIE bench-test sheets to CSV, cell for cell (needs openpyxl).

Output:
  zonjie_raw_batch1.csv, zonjie_raw_batch2.csv  -- every cell of Sheet1 as written by the tester
      columns: batch, row, c01..c55  (c01..c54 = output order top to bottom, 1 = left pile, 2 = right pile;
      c55 = tester's note; empty cells are empty strings). Batch 2 row 11 is the one exception: the
      tester put a note in c01 and the 54 values in c02..c55. Batch 2 row 12 is a note, not an attempt.
  zonjie_notes_en.csv  -- English translation of every note (translation by the authors), keyed by batch,row.
Run: python export_raw_to_csv.py   (overwrites the three CSVs in this folder)
"""
import csv
from pathlib import Path
import openpyxl

HERE = Path(__file__).resolve().parent
FILES = {1: "待洗数据_原件副本_1102_2356.xlsx", 2: "待洗数据2_原件副本_1102_2356.xlsx"}
NCOL = 55

NOTES_EN = {
    (1, 1): "Partial failure (roughly the last five cards)",
    (1, 2): "Success", (1, 3): "Success", (1, 4): "Success",
    (1, 5): "Partial failure (roughly the last 7 cards)",
    (1, 6): "Success",
    (1, 7): "Error: the two piles both fed into the middle, pressed against each other and jammed; failure",
    (1, 8): "Tail failure",
    (1, 9): "Success", (1, 10): "Success", (1, 11): "Success", (1, 12): "Success",
    (1, 13): "Failure",
    (1, 14): "Success",
    (1, 15): "Failure in the last part",
    (1, 16): "(no note; the tester later confirmed this run as a success)",
    (1, 17): "(no note; the tester later confirmed this run as a success)",
    (1, 18): "Failure: left side jammed, right side all came out",
    (1, 19): "Minor failure: a few cards flew out near the end, so the order was lost",
    (1, 20): "Failure: one side jammed and did not move at all",
    (1, 21): "(no note; the tester later confirmed this run as a success)",
    (1, 22): "(no note; the tester later confirmed this run as a success)",
    (1, 23): "(no note; the tester later confirmed this run as a success)",
    (1, 24): "(no note; the tester later confirmed this run as a success)",
    (2, 1): "Success, but a problem at the end: only face-up cards were left",
    (2, 2): "Success with a flaw: a run of 2s seems to have come out first, then roughly equal numbers in the middle, so only 1s from one side were left at the end",
    (2, 3): "Both sides fed at once, jammed and would not go down; complete failure",
    (2, 4): "Clear error at the start that carried through to an error at the end",
    (2, 5): "Same problem again (severe excess at the start and at the end); the tester abandoned recording this run",
    (2, 6): "Same problem again; a machine fault is suspected but not proven, it may only work if set up very carefully. Also: it cannot shuffle cards that are simply dropped in; they must be stacked very neatly or the curtain at the feed slot blocks them",
    (2, 7): "Odd: both sides fed at once and jammed; failed again",
    (2, 8): "Again a result so poor it barely counts as shuffling; recorded this time as evidence",
    (2, 9): "Success",
    (2, 10): "In this test the cards had become slightly bent with use and the feed gears could not push them through; more than 10 consecutive outright failures; the machine also began to show occasional small faults, with a smell and abnormal noise from inside",
    (2, 11): "Note: this output was produced after a major repair, with help by hand",
    (2, 12): "One side no longer works; no possibility of repair",
}


def cell_text(v):
    """Turn one spreadsheet cell into the exact text written to CSV."""
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def main():
    for batch, name in FILES.items():
        ws = openpyxl.load_workbook(HERE / name, data_only=True).active
        with open(HERE / f"zonjie_raw_batch{batch}.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["batch", "row"] + [f"c{j:02d}" for j in range(1, NCOL + 1)])
            for i, r in enumerate(ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=NCOL, values_only=True), 1):
                cells = [cell_text(v) for v in r] + [""] * (NCOL - len(r))
                w.writerow([batch, i] + cells)
        print("wrote", f"zonjie_raw_batch{batch}.csv")
    with open(HERE / "zonjie_notes_en.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["batch", "row", "note_en"])
        for (b, r), t in sorted(NOTES_EN.items()):
            w.writerow([b, r, t])
    print("wrote zonjie_notes_en.csv")


if __name__ == "__main__":
    main()

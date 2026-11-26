# Exclusion rules for the ZONJIE bench test

These are the rules that decide which recorded outputs enter the pile-switch statistic. Excluded runs still count towards the failure tally.

## Original text (Chinese, verbatim)

Rules (a)–(c), from the project log of 2 Nov 2026, written after the first batch of 24 attempts had been recorded and before the second batch was run:

> **排除规则（11/2 定，在补测 10 轮之前写下，对所有轮一视同仁）**：满足任一条就不进换边统计——(a) 两边张数不是 27/27；(b) 备注写了牌飞出、乱序等记录无法还原的情况；(c) 记录人承认有部分是凭印象补的。整次失败、尾部失败照样计入失败率。最终报告写"共测 N 次，按规则排除 M 次，分析 N−M 次"，不凑整数。

Rule (d), added on 3 Nov 2026 after the second batch, from the header of `merge_zonjie.py`:

> (d) 人工辅助的产出（不是机器自己洗的）            —— 11/3 新增：第 2 批出现了"大修后用手帮忙"的记录，这类数据本来就不是机器输出，与结果好坏无关

## English translation

Rules (a)–(c) (set 2 Nov, written before the 10 extra rounds, applied equally to every round): a run is left out of the switch statistic if any of these holds:
- (a) the two sides do not show 27 and 27 cards;
- (b) the note says cards flew out, the order got mixed up, or anything else that means the record cannot be reconstructed;
- (c) the recorder admits part of the record was filled in from memory.

Complete failures and tail failures still count towards the failure rate. The final report states "N attempts, M excluded by the rules, N−M analysed" and does not round to a convenient number.

Rule (d) (added 3 Nov): (d) output produced with human help (not shuffled by the machine itself). Added because the second batch contained a record made "with help by hand after a major repair"; such data are not machine output whatever they look like.

## Timing, stated plainly

- Rules (a)–(c) were fixed after batch 1 (24 attempts) had been recorded, so for batch 1 they are not strictly pre-registered. For batch 2 they were written in advance.
- Rule (d) was added after batch 2 was recorded. It removes exactly one row (batch 2, row 11).
- Applied to the raw records, the rules remove batch 1 rows 1, 11, 21, 23 (rule a) and 19 (rule b), and batch 2 row 11 (rule d). 20 complete outputs remain.

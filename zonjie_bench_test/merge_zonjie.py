# -*- coding: utf-8 -*-
"""
ZONJIE 两批实测合并清洗（11/3）。

读两份原件副本（只读）：第 1 批 待洗数据_原件副本_*.xlsx（24 次），第 2 批 待洗数据2_原件副本_*.xlsx（11 行记录 + 1 行机器报废说明）。
编码：1 = 左叠（正面朝上），2 = 右叠（背面朝上）；前 54 列为洗完从上到下的顺序；第 55 列备注；空行 = 整次失败。

排除规则（不进换边统计，但照样计入失败率）：
  (a) 两边张数不是 27/27（含不满 54 张）            —— 11/2 测前写定
  (b) 备注写了牌飞出、乱序等无法还原的情况          —— 11/2 测前写定
  (c) 记录人承认部分凭印象补                         —— 11/2 测前写定（本批没有命中）
  (d) 人工辅助的产出（不是机器自己洗的）            —— 11/3 新增：第 2 批出现了"大修后用手帮忙"的记录，
                                                        这类数据本来就不是机器输出，与结果好坏无关
输出：ZONJIE_合并清洗.xlsx、results_all.json（同目录）。
"""
import glob, json, os, re
import numpy as np
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
N = 54; HALF = 27; TAIL_MIN = 4; NSIM = 100_000; SEED = 20261103
KW_B = ["飞出", "乱序", "乱了", "打乱", "无法还原", "掉出", "散了"]
KW_C = ["凭印象", "补的", "补记", "回忆", "记不清"]
KW_D = ["用手帮忙", "手帮", "人工", "手动"]

def latest(pat):
    fs = sorted(glob.glob(os.path.join(HERE, pat)))
    return fs[-1]

def read_batch(path, batch):
    ws = openpyxl.load_workbook(path, data_only=True).active
    out = []
    for i, r in enumerate(ws.iter_rows(values_only=True), 1):
        cells = list(r)
        # 第 2 批第 11 行：A 列是纯文字说明，B–BC 才是 54 个数字（astra ⑤ 发现），整体右移一格读
        if cells and isinstance(cells[0], str) and not re.fullmatch(r"[12]", cells[0].strip()) and sum(1 for v in cells[1:55] if str(v) in ("1", "2")) == 54:
            lead = cells[0]; cells = cells[1:]
        else:
            lead = None
        note = " ".join(str(v) for v in cells[54:] if v is not None).strip()
        if lead: note = (lead + ("；" + note if note else "")).strip("；")
        raw = [v for v in cells[:54] if v is not None]
        seq, lead_text = [], []
        for v in raw:
            s = str(v)
            if s in ("1", "2"):
                seq.append(int(s))
            else:  # 文字和数字混在一个格里（第 2 批第 11 行）
                digits = re.sub(r"[^12]", "", re.sub(r"^[^0-9]*", "", s)) if re.search(r"[12]{10,}", s) else ""
                txt = re.sub(r"[12]{10,}.*$", "", s).strip()
                if txt: lead_text.append(txt)
                seq += [int(c) for c in digits]
        if lead_text: note = ("；".join(lead_text) + ("；" + note if note else "")).strip("；")
        out.append(dict(batch=batch, row=i, seq=seq, note=note))
    return out

def runs(seq):
    out = []
    for v in seq:
        if out and out[-1][0] == v: out[-1][1] += 1
        else: out.append([v, 1])
    return out

def switches(seq): return sum(a != b for a, b in zip(seq, seq[1:]))

def classify(rec):
    s, note = rec["seq"], rec["note"]
    flags = []
    if any(k in note for k in KW_D): flags.append("d")
    if not s:
        if "绝无修复" in note or "无法正常" in note:
            return "机器报废说明", flags
        return "整次失败", flags
    if len(s) != N or s.count(1) != HALF: flags.append("a")
    if any(k in note for k in KW_B): flags.append("b")
    if any(k in note for k in KW_C): flags.append("c")
    tail = runs(s)[-1][1] if s else 0
    if "d" in flags: cat = "人工辅助"
    elif tail >= TAIL_MIN: cat = "成功但尾部同侧≥4"
    else: cat = "成功"
    return cat, flags

recs = read_batch(latest("待洗数据_原件副本_*.xlsx"), 1) + read_batch(latest("待洗数据2_原件副本_*.xlsx"), 2)
# 第 2 批第 12 行是机器报废说明，不是一次尝试；第 2 批第 10 行代表"连续 10 次以上直接失败"
seqno = 0
for r in recs:
    r["cat"], r["flags"] = classify(r)
    r["attempt"] = None if r["cat"] == "机器报废说明" else (seqno := seqno + 1)
    s = r["seq"]
    r["n1"], r["n2"] = s.count(1), s.count(2)
    r["switch"] = switches(s) if s else None
    rr = runs(s) if s else []
    r["maxrun"] = max((l for _, l in rr), default=None)
    r["maxrun_mid"] = max((l for _, l in rr[:-1]), default=None) if s else None
    r["tail"] = rr[-1][1] if rr else None
    r["tail_side"] = ("左" if rr[-1][0] == 1 else "右") if rr else None
    r["valid"] = bool(s) and r["cat"] not in ("机器报废说明",) and not r["flags"]

# 随机对照：27 左 + 27 右 均匀随机排列
rng = np.random.default_rng(SEED)
base = np.array([1] * HALF + [2] * HALF)
sims = np.array([rng.permutation(base) for _ in range(NSIM)])
sim_sw = (sims[:, 1:] != sims[:, :-1]).sum(1)
def tail_len(a):
    last = a[-1]; k = 0
    for v in a[::-1]:
        if v == last: k += 1
        else: break
    return k
sim_tail = np.array([tail_len(a) for a in sims[:20000]])

valid = [r for r in recs if r["valid"]]
v_sw = np.array([r["switch"] for r in valid])
boot = rng.choice(v_sw, size=(20000, len(v_sw)), replace=True).mean(1)
attempts = [r for r in recs if r["attempt"] is not None]
res = {
    "files": {"batch1": os.path.basename(latest("待洗数据_原件副本_*.xlsx")), "batch2": os.path.basename(latest("待洗数据2_原件副本_*.xlsx"))},
    "recorded_attempts": len(attempts),
    "note_batch2_row10": "备注写'超过 10 次连续直接失败'：记为 1 行；真实尝试次数 ≥ 10，未逐次记录",
    "by_category": {c: sum(1 for r in attempts if r["cat"] == c) for c in ["成功", "成功但尾部同侧≥4", "整次失败", "人工辅助"]},
    "full_failures_batch1": sum(1 for r in attempts if r["batch"] == 1 and r["cat"] == "整次失败"),
    "full_failures_batch2": sum(1 for r in attempts if r["batch"] == 2 and r["cat"] == "整次失败"),
    "excluded": {f"{r['batch']}-{r['row']}": r["flags"] for r in attempts if r["seq"] and r["flags"]},
    "valid_n": len(valid),
    "switch_mean": round(float(v_sw.mean()), 2), "switch_sd": round(float(v_sw.std(ddof=1)), 2),
    "switch_min": int(v_sw.min()), "switch_max": int(v_sw.max()),
    "switch_mean_boot95": [round(float(np.percentile(boot, 2.5)), 2), round(float(np.percentile(boot, 97.5)), 2)],
    "random_mean": round(float(sim_sw.mean()), 2), "random_sd": round(float(sim_sw.std()), 2), "random_max": int(sim_sw.max()),
    "valid_over_random_max": int((v_sw > sim_sw.max()).sum()),
    "random_P_tail_ge4": round(float((sim_tail >= TAIL_MIN).mean()), 3),
    "random_99_range": [int(np.percentile(sim_sw, 0.5)), int(np.percentile(sim_sw, 99.5))],
    "valid_outside_random_99": int(((v_sw < np.percentile(sim_sw, 0.5)) | (v_sw > np.percentile(sim_sw, 99.5))).sum()),
    "valid_above_random_99": int((v_sw > np.percentile(sim_sw, 99.5)).sum()),
    "valid_below_random_99": int((v_sw < np.percentile(sim_sw, 0.5)).sum()),
    "machine_end_state": "第 2 批末行：'一侧无法正常，绝无修复可能'；第 10 行：牌轻微弯曲后连续 ≥ 10 次失败，有异味和异响；第 11 行为大修后人工辅助",
}
json.dump(res, open(os.path.join(HERE, "results_all.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# ---------------- Excel
wb = openpyxl.Workbook()
hdr = Font(bold=True, color="FFFFFF"); fill = PatternFill("solid", fgColor="1A2063")
def head(ws, cols):
    ws.append(cols)
    for c in ws[1]: c.font = hdr; c.fill = fill; c.alignment = Alignment(wrap_text=True, vertical="top")

ws = wb.active; ws.title = "说明"
for line in [
    "ZONJIE 2-deck 自动洗牌机实测 · 两批合并清洗版（2026-11-03）",
    "编码：1 = 左叠（正面朝上），2 = 右叠（背面朝上）；序列 = 洗完从上到下读出的顺序。",
    f"来源（只读副本）：第 1 批 {res['files']['batch1']}；第 2 批 {res['files']['batch2']}。桌面原件未改。",
    "一行 = 一次记录的尝试。第 2 批第 10 行备注为'超过 10 次连续直接失败'，只记 1 行，真实次数 ≥ 10。第 2 批第 12 行是机器报废说明，不算尝试。",
    "排除规则（不进换边统计，照样计入失败率）：(a) 张数不是 27/27；(b) 牌飞出或乱序无法还原；(c) 凭印象补记；(d) 人工辅助产出（11/3 新增，因为出现了大修后用手帮忙的记录）。",
    "随机对照：27 张左 + 27 张右的均匀随机排列，模拟 100,000 次（种子 20261103）。",
    "分析脚本：merge_zonjie.py（同目录），结果：results_all.json。",
]: ws.append([line])
ws.column_dimensions["A"].width = 140

ws = wb.create_sheet("全部记录")
cols = ["序号", "批次", "原行号", "分类", "排除标记", "进换边统计", "张数 左", "张数 右", "换边次数", "最长同侧连段", "中段最长连段", "末段同侧长度", "末段在哪侧", "备注原文"] + [f"P{i}" for i in range(1, N + 1)]
head(ws, cols)
for r in recs:
    ws.append([r["attempt"], r["batch"], r["row"], r["cat"], ",".join(r["flags"]), "是" if r["valid"] else "否", r["n1"] or None, r["n2"] or None, r["switch"], r["maxrun"], r["maxrun_mid"], r["tail"], r["tail_side"], r["note"]] + (r["seq"] + [None] * (N - len(r["seq"]))))
for i, w in enumerate([6, 6, 7, 16, 9, 9, 7, 7, 8, 9, 9, 9, 8, 60], 1): ws.column_dimensions[get_column_letter(i)].width = w
for j in range(15, 15 + N): ws.column_dimensions[get_column_letter(j)].width = 3
blue = PatternFill("solid", fgColor="D7DCF5"); red = PatternFill("solid", fgColor="F6D5D2")
for row in ws.iter_rows(min_row=2, min_col=15, max_col=14 + N):
    for c in row:
        if c.value == 1: c.fill = blue
        elif c.value == 2: c.fill = red
ws.freeze_panes = "O2"

ws = wb.create_sheet("统计")
head(ws, ["指标", "数值", "说明"])
rows = [
    ("记录的尝试行数", res["recorded_attempts"], "第 2 批第 10 行代表 ≥ 10 次连续失败，真实尝试更多"),
    ("其中 成功", res["by_category"]["成功"], ""),
    ("其中 成功但末段同侧 ≥ 4 张", res["by_category"]["成功但尾部同侧≥4"], f"随机洗牌出现这种情况的概率约 {res['random_P_tail_ge4']}"),
    ("其中 整次失败（行）", res["by_category"]["整次失败"], f"第 1 批 {res['full_failures_batch1']}，第 2 批 {res['full_failures_batch2']}（第 2 批含 1 行 ≥ 10 次）"),
    ("其中 人工辅助", res["by_category"]["人工辅助"], "大修后用手帮忙，不算机器输出"),
    ("进换边统计的有效行", res["valid_n"], "按规则 a–d 排除后"),
    ("ZONJIE 换边次数 均值", res["switch_mean"], f"标准差 {res['switch_sd']}，范围 {res['switch_min']}–{res['switch_max']}"),
    ("均值的 95% 区间（自助法）", f"{res['switch_mean_boot95'][0]}–{res['switch_mean_boot95'][1]}", "20,000 次重抽样"),
    ("真随机 换边次数 均值", res["random_mean"], f"标准差 {res['random_sd']}，10 万次里最多 {res['random_max']}"),
    ("有效行里超过随机最大值的", res["valid_over_random_max"], ""),
    ("有效行落在随机 99% 范围之外的", res["valid_outside_random_99"], f"随机 99% 范围 {res['random_99_range'][0]}–{res['random_99_range'][1]} 次换边；偏多 {res['valid_above_random_99']}、偏少 {res['valid_below_random_99']}；真随机只有约 1% 会落在外面"),
    ("机器最终状态", "报废", res["machine_end_state"]),
]
for t in rows: ws.append(list(t))
ws.column_dimensions["A"].width = 30; ws.column_dimensions["B"].width = 14; ws.column_dimensions["C"].width = 90

ws = wb.create_sheet("排除明细")
head(ws, ["批次-行", "规则", "备注原文"])
for r in recs:
    if r["seq"] and r["flags"]: ws.append([f"{r['batch']}-{r['row']}", ",".join(r["flags"]), r["note"]])
ws.column_dimensions["C"].width = 100

ws = wb.create_sheet("随机对照分布")
head(ws, ["换边次数", "随机模拟次数（共 100,000）", "ZONJIE 有效行数"])
for k in range(int(min(sim_sw.min(), v_sw.min())), int(max(sim_sw.max(), v_sw.max())) + 1):
    ws.append([k, int((sim_sw == k).sum()), int((v_sw == k).sum())])

out = os.path.join(HERE, "ZONJIE_合并清洗.xlsx"); wb.save(out)
print(json.dumps(res, ensure_ascii=False, indent=1)); print("saved", out)

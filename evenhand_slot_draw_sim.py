# -*- coding: utf-8 -*-
"""Evenhand slot-draw rule: Monte Carlo simulation, exact uniform baseline, and the ZONJIE bench data.

Run:  python evenhand_slot_draw_sim.py
Writes results.json and RESULTS.md next to this file. Needs Python 3.8+ and numpy; scipy is used
for p-values if installed (it is optional; without it p-values are reported as null).

Metric (same as the ZONJIE bench test): the deck starts as two piles of 27, pile A then pile B
(in the simulation: 27 red cards loaded first, then 27 black cards). After one pass we count how
many adjacent pairs in the output come from different piles. In the simulation pile = colour, so
this is the number of colour changes. On the bench, pile was marked by card orientation
(pile A face up, pile B face down), so the same count was read off as 1/2 codes.
"""
import csv
import json
import math
import random
import time
from pathlib import Path

import numpy as np

try:
    from scipy import stats
    HAVE_SCIPY = True
except ImportError:  # p-values become None
    stats = None
    HAVE_SCIPY = False

HERE = Path(__file__).resolve().parent
BENCH = HERE / "zonjie_bench_test"

# ---------------------------------------------------------------- parameters
N_CARDS = 54            # deck size used on the bench (27 + 27)
HALF = 27               # cards 0..26 = pile A (red), 27..53 = pile B (black)
N_DECKS = 100_000       # decks per rule
SMALL_N = 4             # small-deck permutation check
SMALL_DECKS = 240_000   # 24 orders x 10,000 expected each
JAM_P = 0.30            # jam probability per attempt on a jam-prone slot
MASTER_SEED = 20261124
SEEDS = {               # one independent stream per run, all derived from MASTER_SEED
    "rule1_slot_draw": MASTER_SEED + 1,
    "rule2_uniform_shuffle": MASTER_SEED + 2,
    "rule3_jam_switch_block": MASTER_SEED + 3,
    "rule3_jam_retry_block": MASTER_SEED + 4,
    "rule3_jam_switch_alternate": MASTER_SEED + 5,
    "rule3_jam_retry_alternate": MASTER_SEED + 6,
    "small_slot_draw": MASTER_SEED + 11,
    "small_jam_switch_block": MASTER_SEED + 12,
    "small_jam_retry_block": MASTER_SEED + 13,
    "small_jam_switch_alternate": MASTER_SEED + 14,
    "small_jam_retry_alternate": MASTER_SEED + 15,
}


def jam_block(n):
    """Jam probabilities where the second half of the slots (holding pile B) is jam-prone."""
    return [0.0 if i < n // 2 else JAM_P for i in range(n)]


def jam_alternate(n):
    """Jam probabilities where every odd-numbered slot is jam-prone (mixed colours)."""
    return [JAM_P if i % 2 else 0.0 for i in range(n)]


# ---------------------------------------------------------------- dealing rules
# Slot i is loaded with card i (the deck is fed in its starting order). Each function returns the
# list of card numbers in the order they leave the drum.

def deal_slot_draw(rng, n):
    """Rule 1 (ideal Evenhand): before each card, pick one full slot with equal probability and deal it."""
    full = list(range(n))
    out = []
    while full:
        k = rng.randrange(len(full))
        out.append(full[k])
        full[k] = full[-1]
        full.pop()
    return out


def deal_uniform_shuffle(rng, n):
    """Rule 2 (baseline): a uniform random permutation from the standard library (random.shuffle)."""
    cards = list(range(n))
    rng.shuffle(cards)
    return cards


def deal_jam_retry(rng, n, jam):
    """Rule 3, compliant version: a jammed slot is retried until it releases; the draw is not repeated."""
    full = list(range(n))
    out = []
    while full:
        k = rng.randrange(len(full))
        while rng.random() < jam[full[k]]:
            pass                                   # jam: retry the same slot
        out.append(full[k])
        full[k] = full[-1]
        full.pop()
    return out


def deal_jam_switch(rng, n, jam):
    """Rule 3, broken version: after a jam the controller draws again among the other full slots."""
    full = list(range(n))
    out = []
    while full:
        m = len(full)
        k = rng.randrange(m)
        while rng.random() < jam[full[k]]:
            if m == 1:
                continue                           # only one slot left: nothing to switch to
            j = rng.randrange(m - 1)               # uniform over the other m-1 full slots
            k = j + 1 if j >= k else j
        out.append(full[k])
        full[k] = full[-1]
        full.pop()
    return out


def simulate(deal, seed, n_decks, n, *args):
    """Deal n_decks decks with one rule and return them as an (n_decks, n) int8 array."""
    rng = random.Random(seed)
    arr = np.empty((n_decks, n), dtype=np.int8)
    for d in range(n_decks):
        arr[d] = deal(rng, n, *args)
    return arr


def colour_switches(decks):
    """Number of adjacent pairs from different piles (colour changes) in each dealt deck."""
    colour = decks >= HALF
    return (colour[:, 1:] != colour[:, :-1]).sum(axis=1)


# ---------------------------------------------------------------- exact uniform baseline

def exact_switch_counts(a=HALF, b=HALF):
    """Exact number of orderings of a A-cards and b B-cards with each switch count (dynamic programming)."""
    # state: (A left, B left, last pile) -> {switches: count}
    from functools import lru_cache

    @lru_cache(maxsize=None)
    def ways(ra, rb, last):
        if ra == 0 and rb == 0:
            return {0: 1}
        res = {}
        for pile, ra2, rb2 in ((0, ra - 1, rb), (1, ra, rb - 1)):
            if ra2 < 0 or rb2 < 0:
                continue
            add = 0 if (last is None or last == pile) else 1
            for s, c in ways(ra2, rb2, pile).items():
                res[s + add] = res.get(s + add, 0) + c
        return res

    d = ways(a, b, None)
    counts = [d.get(s, 0) for s in range(a + b)]
    assert sum(counts) == math.comb(a + b, a)
    return counts


def central_range(pmf, tail=0.005):
    """Central 99% range: 0.5th and 99.5th percentiles of the exact distribution."""
    cdf = np.cumsum(pmf)
    lo = int(np.searchsorted(cdf, tail - 1e-15))            # smallest k with CDF(k) >= 0.005
    hi = int(np.searchsorted(cdf, 1 - tail - 1e-15))        # smallest k with CDF(k) >= 0.995
    return lo, hi


# ---------------------------------------------------------------- statistics

def summarise(sw, lo, hi):
    """Mean, SD, and share of decks outside [lo, hi] for one run of switch counts."""
    n = len(sw)
    out = ((sw < lo) | (sw > hi))
    p = float(out.mean())
    return {
        "n_decks": n,
        "mean": float(sw.mean()),
        "sd": float(sw.std(ddof=1)),
        "se_mean": float(sw.std(ddof=1) / math.sqrt(n)),
        "outside_range_count": int(out.sum()),
        "outside_range_fraction": p,
        "outside_range_se": math.sqrt(p * (1 - p) / n),
        "below_range_count": int((sw < lo).sum()),
        "above_range_count": int((sw > hi).sum()),
        "min": int(sw.min()), "max": int(sw.max()),
    }


def make_bins(pmf, n_total, min_expected=5.0):
    """Merge switch-count values into bins so every bin has expected count >= min_expected (data-independent)."""
    bins, cur, acc = [], [], 0.0
    for k, p in enumerate(pmf):
        cur.append(k)
        acc += p * n_total
        if acc >= min_expected:
            bins.append(cur)
            cur, acc = [], 0.0
    if cur:
        bins[-1].extend(cur)
    return bins


def binned(sw, bins, n):
    """Counts of switch values per merged bin."""
    h = np.bincount(sw, minlength=n)
    return np.array([h[b].sum() for b in bins])


def gof_exact(sw, pmf, bins):
    """Chi-square goodness of fit of simulated switch counts against the exact uniform distribution."""
    obs = binned(sw, bins, len(pmf))
    exp = np.array([sum(pmf[k] for k in b) for b in bins]) * len(sw)
    chi2 = float(((obs - exp) ** 2 / exp).sum())
    dof = len(bins) - 1
    return {"chi2": chi2, "dof": dof, "p": float(stats.chi2.sf(chi2, dof)) if HAVE_SCIPY else None}


def two_sample(sw1, sw2, bins, n):
    """Chi-square test of homogeneity and two-sample KS test between two runs."""
    table = np.vstack([binned(sw1, bins, n), binned(sw2, bins, n)])
    tot = table.sum()
    exp = table.sum(1, keepdims=True) * table.sum(0, keepdims=True) / tot
    chi2 = float(((table - exp) ** 2 / exp).sum())
    dof = table.shape[1] - 1
    res = {"chi2_homogeneity": chi2, "dof": dof,
           "p_chi2": float(stats.chi2.sf(chi2, dof)) if HAVE_SCIPY else None,
           "mean_difference": float(sw1.mean() - sw2.mean()),
           "mean_difference_z": float((sw1.mean() - sw2.mean()) /
                                      math.sqrt(sw1.var(ddof=1) / len(sw1) + sw2.var(ddof=1) / len(sw2)))}
    if HAVE_SCIPY:
        ks = stats.ks_2samp(sw1, sw2)
        res["ks_statistic"] = float(ks.statistic)
        res["p_ks"] = float(ks.pvalue)
        res["ks_note"] = "KS p-value is conservative for discrete data with ties"
    return res


def small_deck_check(decks):
    """Count how often each of the n! orders appears and test against equal probability (chi-square)."""
    n = decks.shape[1]
    import itertools
    perms = list(itertools.permutations(range(n)))
    index = {p: i for i, p in enumerate(perms)}
    codes = np.zeros(len(decks), dtype=np.int64)
    for j in range(n):
        codes = codes * n + decks[:, j]
    base = {sum(c * n ** (n - 1 - j) for j, c in enumerate(p)): i for p, i in index.items()}
    counts = np.zeros(len(perms), dtype=np.int64)
    u, c = np.unique(codes, return_counts=True)
    for code, cnt in zip(u, c):
        counts[base[int(code)]] = cnt
    exp = len(decks) / len(perms)
    chi2 = float(((counts - exp) ** 2 / exp).sum())
    dof = len(perms) - 1
    return {"n_cards": n, "n_decks": int(len(decks)), "expected_per_order": exp,
            "counts": {"".join(map(str, p)): int(counts[i]) for p, i in index.items()},
            "min_count": int(counts.min()), "max_count": int(counts.max()),
            "chi2": chi2, "dof": dof,
            "p": float(stats.chi2.sf(chi2, dof)) if HAVE_SCIPY else None}


# ---------------------------------------------------------------- ZONJIE bench data

KW_B = ["飞出", "乱序", "乱了", "打乱", "无法还原", "掉出", "散了"]   # rule (b): cards flew out / order lost
KW_C = ["凭印象", "补的", "补记", "回忆", "记不清"]                    # rule (c): filled in from memory
KW_D = ["用手帮忙", "手帮", "人工", "手动"]                            # rule (d): human help


def read_bench():
    """Read the raw bench CSVs and return one record per spreadsheet row (sequence of 1/2 codes + note)."""
    recs = []
    for batch in (1, 2):
        with open(BENCH / f"zonjie_raw_batch{batch}.csv", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                cells = [row[f"c{j:02d}"] for j in range(1, 56)]
                seq = [int(c) for c in cells if c in ("1", "2")]
                note = "；".join(c for c in cells if c and c not in ("1", "2"))
                assert len(seq) <= N_CARDS
                recs.append({"batch": batch, "row": int(row["row"]), "seq": seq, "note": note})
    return recs


def classify_bench(rec):
    """Apply the exclusion rules (a)-(d); return (category, list of rules hit)."""
    s, note = rec["seq"], rec["note"]
    if not s:
        return ("end_of_life_note" if "绝无修复" in note else "complete_failure"), []
    flags = []
    if len(s) != N_CARDS or s.count(1) != HALF:
        flags.append("a")
    if any(k in note for k in KW_B):
        flags.append("b")
    if any(k in note for k in KW_C):
        flags.append("c")
    if any(k in note for k in KW_D):
        flags.append("d")
    return ("excluded" if flags else "analysed"), flags


def bench_summary(lo, hi, pmf):
    """Recompute the ZONJIE pile-switch results from the raw records."""
    recs = read_bench()
    rows = []
    for r in recs:
        cat, flags = classify_bench(r)
        sw = sum(a != b for a, b in zip(r["seq"], r["seq"][1:])) if r["seq"] else None
        rows.append({"id": f"{r['batch']}-{r['row']}", "category": cat, "rules_hit": flags,
                     "n_cards": len(r["seq"]), "n_pile1": r["seq"].count(1), "switches": sw})
    attempts = [x for x in rows if x["category"] != "end_of_life_note"]
    valid = [x for x in rows if x["category"] == "analysed"]
    sw = np.array([x["switches"] for x in valid])
    p_out = float(sum(pmf[:lo]) + sum(pmf[hi + 1:]))
    k_out = int(((sw < lo) | (sw > hi)).sum())
    binom_tail = sum(math.comb(len(sw), k) * p_out ** k * (1 - p_out) ** (len(sw) - k)
                     for k in range(k_out, len(sw) + 1))
    res = {
        "machine": "ZONJIE two-pile automatic card shuffler (Amazon UK ASIN B08FR39RKM), one unit",
        "recorded_attempt_rows": len(attempts),
        "complete_failure_rows": sum(x["category"] == "complete_failure" for x in attempts),
        "excluded": {x["id"]: x["rules_hit"] for x in rows if x["category"] == "excluded"},
        "analysed_n": len(valid),
        "analysed_ids": [x["id"] for x in valid],
        "switches": sw.tolist(),
        "mean": float(sw.mean()), "sd": float(sw.std(ddof=1)),
        "min": int(sw.min()), "max": int(sw.max()),
        "outside_range_count": k_out,
        "above_range_count": int((sw > hi).sum()),
        "below_range_count": int((sw < lo).sum()),
        "p_at_least_this_many_outside_if_uniform": binom_tail,
        "rows": rows,
    }
    res["matches_reported_37_55"] = round(res["mean"], 2) == 37.55
    res["matches_reported_14_of_20"] = (k_out, len(sw)) == (14, 20)
    return res


# ---------------------------------------------------------------- output

def pct(x, d=2):
    """Format a fraction as a percentage string."""
    return f"{100 * x:.{d}f}%"


def fmt_p(p):
    """Format a p-value for prose."""
    if p is None:
        return "n/a (scipy not installed)"
    return f"{p:.3g}" if p >= 1e-4 else "< 0.0001"


def fmt_peq(p):
    """Format a p-value with its relation sign, e.g. 'p = 0.38' or 'p < 0.0001'."""
    s = fmt_p(p)
    return "p " + s if s.startswith("<") else "p = " + s


def main():
    t0 = time.time()
    counts = exact_switch_counts()
    total = math.comb(N_CARDS, HALF)
    pmf = np.array([c / total for c in counts])
    ks = np.arange(N_CARDS)
    ex_mean = float((ks * pmf).sum())
    ex_sd = float(math.sqrt(((ks - ex_mean) ** 2 * pmf).sum()))
    lo, hi = central_range(pmf)
    p_out = float(pmf[:lo].sum() + pmf[hi + 1:].sum())
    exact = {"mean": ex_mean, "sd": ex_sd, "range99": [lo, hi],
             "p_below": float(pmf[:lo].sum()), "p_above": float(pmf[hi + 1:].sum()),
             "p_outside": p_out, "p_inside": 1 - p_out,
             "range_matches_18_36": [lo, hi] == [18, 36],
             "counts": [str(c) for c in counts], "total_orderings": str(total),
             "definition": "lo = smallest k with P(X<=k) >= 0.005, hi = smallest k with P(X<=k) >= 0.995"}
    print(f"exact uniform: mean {ex_mean:.4f} sd {ex_sd:.4f} range {lo}-{hi} P(outside) {p_out:.5f}")

    bins = make_bins(pmf, N_DECKS)
    runs = {
        "rule1_slot_draw": (deal_slot_draw, ()),
        "rule2_uniform_shuffle": (deal_uniform_shuffle, ()),
        "rule3_jam_switch_block": (deal_jam_switch, (jam_block(N_CARDS),)),
        "rule3_jam_retry_block": (deal_jam_retry, (jam_block(N_CARDS),)),
        "rule3_jam_switch_alternate": (deal_jam_switch, (jam_alternate(N_CARDS),)),
        "rule3_jam_retry_alternate": (deal_jam_retry, (jam_alternate(N_CARDS),)),
    }
    sims, sw_all = {}, {}
    for name, (fn, args) in runs.items():
        t = time.time()
        decks = simulate(fn, SEEDS[name], N_DECKS, N_CARDS, *args)
        sw = colour_switches(decks)
        sw_all[name] = sw
        s = summarise(sw, lo, hi)
        s["seed"] = SEEDS[name]
        s["gof_vs_exact_uniform"] = gof_exact(sw, pmf, bins)
        s["first_card_from_pile_B_fraction"] = float((decks[:, 0] >= HALF).mean())
        s["mean_position_of_pile_B_cards"] = float(np.mean(np.nonzero(decks >= HALF)[1]))
        sims[name] = s
        print(f"{name}: mean {s['mean']:.3f} sd {s['sd']:.3f} outside {pct(s['outside_range_fraction'])} "
              f"GOF p {s['gof_vs_exact_uniform']['p']} ({time.time() - t:.1f}s)")

    consistency = two_sample(sw_all["rule1_slot_draw"], sw_all["rule2_uniform_shuffle"], bins, N_CARDS)
    print("rule1 vs rule2:", {k: v for k, v in consistency.items() if k != "ks_note"})

    small_runs = {
        "small_slot_draw": (deal_slot_draw, ()),
        "small_jam_switch_block": (deal_jam_switch, (jam_block(SMALL_N),)),
        "small_jam_retry_block": (deal_jam_retry, (jam_block(SMALL_N),)),
        "small_jam_switch_alternate": (deal_jam_switch, (jam_alternate(SMALL_N),)),
        "small_jam_retry_alternate": (deal_jam_retry, (jam_alternate(SMALL_N),)),
    }
    small = {}
    for name, (fn, args) in small_runs.items():
        decks = simulate(fn, SEEDS[name], SMALL_DECKS, SMALL_N, *args)
        r = small_deck_check(decks)
        r["seed"] = SEEDS[name]
        small[name] = r
        print(f"{name}: chi2 {r['chi2']:.2f} dof {r['dof']} p {r['p']} counts {r['min_count']}-{r['max_count']}")

    bench = bench_summary(lo, hi, pmf)
    print(f"ZONJIE: n={bench['analysed_n']} mean {bench['mean']:.4f} sd {bench['sd']:.4f} "
          f"outside {bench['outside_range_count']}/{bench['analysed_n']} excluded {bench['excluded']}")

    # ------------------------------------------------ quotable sentences (numbers taken from this run)
    r1, r2 = sims["rule1_slot_draw"], sims["rule2_uniform_shuffle"]
    sb, rb = sims["rule3_jam_switch_block"], sims["rule3_jam_retry_block"]
    sa, ra = sims["rule3_jam_switch_alternate"], sims["rule3_jam_retry_alternate"]
    sm = small["small_slot_draw"]
    sm_sw, sm_sa = small["small_jam_switch_block"], small["small_jam_switch_alternate"]
    same = consistency["p_chi2"] is not None and consistency["p_chi2"] > 0.05
    sentences = {
        "bench": (
            f"In our bench test of one ZONJIE two-pile automatic shuffler, {bench['analysed_n']} of "
            f"{bench['recorded_attempt_rows']} logged attempts (one log entry stands for more than 10 consecutive "
            f"feed failures) produced a complete 54-card output that passed "
            f"the exclusion rules; these decks averaged {bench['mean']:.2f} switches between the two input piles, "
            f"against {ex_mean:.0f} expected for a uniform shuffle, and {bench['outside_range_count']} of the "
            f"{bench['analysed_n']} fell outside the {lo} to {hi} range that a uniform shuffle stays within "
            f"{pct(1 - p_out)} of the time."),
        "baseline": (
            f"For a 54-card deck that starts as two piles of 27, the exact number of switches between piles in a "
            f"uniformly random order has mean {ex_mean:.2f} and standard deviation {ex_sd:.2f}, and its central "
            f"99% range is {lo} to {hi} switches; the probability of falling outside that range is {pct(p_out)}."),
        "rule1": (
            f"In 100,000 simulated 54-card decks loaded as 27 red cards followed by 27 black cards and dealt by "
            f"the slot-draw rule, in which each card comes from a full slot chosen with equal probability, the "
            f"number of colour switches averaged {r1['mean']:.2f} "
            f"(standard deviation {r1['sd']:.2f}), and {pct(r1['outside_range_fraction'])} of decks fell outside "
            f"the {lo} to {hi} range, compared with {pct(p_out)} expected for a perfectly uniform shuffle."),
        "consistency": (
            f"The slot-draw results {'showed no detectable difference from' if same else 'differed from'} "
            f"100,000 decks shuffled with Python's standard random.shuffle (chi-square test of homogeneity, "
            f"chi-square = {consistency['chi2_homogeneity']:.1f} on {consistency['dof']} degrees of freedom, "
            f"{fmt_peq(consistency['p_chi2'])}; two-sample Kolmogorov-Smirnov {fmt_peq(consistency.get('p_ks'))})."),
        "small_deck": (
            f"With a 4-card deck, 240,000 simulated deals by the slot-draw rule produced each of the 24 possible "
            f"orders between {sm['min_count']:,} and {sm['max_count']:,} times against 10,000 expected, "
            f"{'consistent' if (sm['p'] or 0) > 0.05 else 'not consistent'} with every order being equally likely "
            f"(chi-square = {sm['chi2']:.1f} on 23 degrees of freedom, {fmt_peq(sm['p'])})."),
        "broken_rule": (
            f"When a jam was instead handled by drawing a different slot, with half of the slots jamming on 30% "
            f"of attempts, {pct(sb['outside_range_fraction'])} of 100,000 simulated decks fell outside the {lo} to "
            f"{hi} range against {pct(p_out)} for a uniform shuffle, and the mean fell to {sb['mean']:.2f} switches "
            f"(goodness of fit to the uniform distribution {fmt_peq(sb['gof_vs_exact_uniform']['p'])}); with "
            f"same-slot retry under the same jam rates the figures were {pct(rb['outside_range_fraction'])} and "
            f"{rb['mean']:.2f} ({fmt_peq(rb['gof_vs_exact_uniform']['p'])}), "
            f"{'in line with' if (rb['gof_vs_exact_uniform']['p'] or 0) > 0.05 else 'not in line with'} a uniform shuffle."),
        "broken_rule_hidden": (
            f"When the jam-prone slots were spread evenly through the drum instead of grouped together, the "
            f"colour-switch count showed no clear bias ({pct(sa['outside_range_fraction'])} outside the range, mean "
            f"{sa['mean']:.2f}, goodness of fit {fmt_peq(sa['gof_vs_exact_uniform']['p'])}), but the 4-card "
            f"permutation test still caught the switching rule "
            f"(chi-square = {sm_sa['chi2']:.0f} on 23 degrees of freedom, {fmt_peq(sm_sa['p'])}), so the "
            f"colour count alone cannot certify a dealing rule."),
    }

    results = {
        "description": "Evenhand slot-draw rule simulation and ZONJIE bench-test recomputation",
        "metric": ("number of adjacent pairs in the output that come from different starting piles "
                   "(27 + 27); in the simulation pile = colour, on the bench pile = card orientation"),
        "parameters": {"n_cards": N_CARDS, "pile_size": HALF, "n_decks": N_DECKS,
                       "small_deck_cards": SMALL_N, "small_deck_deals": SMALL_DECKS,
                       "jam_probability_on_jam_prone_slot": JAM_P,
                       "jam_layout_block": "slots 27-53 (the slots holding the second pile) jam-prone, slots 0-26 never jam",
                       "jam_layout_alternate": "odd-numbered slots jam-prone, even-numbered slots never jam",
                       "small_deck_jam_layout_block": "slots 2-3 jam-prone", "small_deck_jam_layout_alternate": "slots 1 and 3 jam-prone",
                       "loading": "slot i holds card i; cards 0-26 are pile A (red), 27-53 pile B (black)",
                       "jam_switch_rule": "after a jam, draw uniformly among the other full slots; retry same slot only if it is the last one",
                       "jam_retry_rule": "after a jam, retry the same slot until it releases",
                       "rng": "Python random.Random (Mersenne Twister), one seed per run",
                       "master_seed": MASTER_SEED, "seeds": SEEDS,
                       "scipy_available": HAVE_SCIPY,
                       "chi2_bins": [[b[0], b[-1]] for b in bins]},
        "exact_uniform": exact,
        "simulations": sims,
        "rule1_vs_rule2": consistency,
        "small_deck": small,
        "zonjie_bench": bench,
        "quotable_sentences": sentences,
        "runtime_seconds": None,
    }
    results["runtime_seconds"] = round(time.time() - t0, 1)
    (HERE / "results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    write_results_md(results)
    print(f"done in {results['runtime_seconds']} s; wrote results.json and RESULTS.md")


def write_results_md(R):
    """Write the human-readable RESULTS.md from the results dictionary."""
    ex, S, B = R["exact_uniform"], R["simulations"], R["zonjie_bench"]
    lo, hi = ex["range99"]
    excl = ", ".join("{} ({})".format(k, ",".join(v)) for k, v in B["excluded"].items())
    lines = [
        "# Results",
        "",
        "Generated by `evenhand_slot_draw_sim.py`. Every number below is read from `results.json`.",
        "",
        f"Metric: number of adjacent pairs from different starting piles (27 + 27) in a 54-card output. "
        f"Uniform 99% range = {lo} to {hi} (exact; P(outside) = {pct(ex['p_outside'], 3)}).",
        "",
        "| Source | Decks | Mean | SD | Outside 18-36 | GOF vs exact uniform, p |",
        "|---|---|---|---|---|---|",
        f"| Exact uniform distribution | - | {ex['mean']:.3f} | {ex['sd']:.3f} | {pct(ex['p_outside'], 3)} | - |",
    ]
    labels = {
        "rule1_slot_draw": "Rule 1: slot draw (ideal Evenhand)",
        "rule2_uniform_shuffle": "Rule 2: random.shuffle baseline",
        "rule3_jam_switch_block": "Rule 3: jam -> switch slot (jam-prone half grouped)",
        "rule3_jam_retry_block": "Rule 3: jam -> retry same slot (grouped)",
        "rule3_jam_switch_alternate": "Rule 3: jam -> switch slot (jam-prone slots alternate)",
        "rule3_jam_retry_alternate": "Rule 3: jam -> retry same slot (alternate)",
    }
    for k, lab in labels.items():
        s = S[k]
        lines.append(f"| {lab} | {s['n_decks']:,} | {s['mean']:.3f} | {s['sd']:.3f} | "
                     f"{pct(s['outside_range_fraction'])} ({s['outside_range_count']:,}) | "
                     f"{fmt_p(s['gof_vs_exact_uniform']['p'])} |")
    lines.append(f"| ZONJIE bench test (one unit) | {B['analysed_n']} | {B['mean']:.2f} | {B['sd']:.2f} | "
                 f"{B['outside_range_count']}/{B['analysed_n']} ({B['above_range_count']} above, "
                 f"{B['below_range_count']} below) | - |")
    c = R["rule1_vs_rule2"]
    lines += [
        "",
        f"Rule 1 vs rule 2: chi-square homogeneity {c['chi2_homogeneity']:.2f} on {c['dof']} df, {fmt_peq(c['p_chi2'])}; "
        f"KS D = {c.get('ks_statistic', float('nan')):.4f}, {fmt_peq(c.get('p_ks'))}; "
        f"mean difference {c['mean_difference']:+.4f} (z = {c['mean_difference_z']:+.2f}).",
        "",
        "4-card permutation check (240,000 deals, 24 orders, 10,000 expected each):",
        "",
        "| Rule | Min count | Max count | Chi-square (23 df) | p |",
        "|---|---|---|---|---|",
    ]
    for k, lab in [("small_slot_draw", "Slot draw"),
                   ("small_jam_switch_block", "Jam -> switch slot (slots 2-3 jam-prone)"),
                   ("small_jam_retry_block", "Jam -> retry same slot (slots 2-3 jam-prone)"),
                   ("small_jam_switch_alternate", "Jam -> switch slot (slots 1, 3 jam-prone)"),
                   ("small_jam_retry_alternate", "Jam -> retry same slot (slots 1, 3 jam-prone)")]:
        s = R["small_deck"][k]
        lines.append(f"| {lab} | {s['min_count']:,} | {s['max_count']:,} | {s['chi2']:.1f} | {fmt_p(s['p'])} |")
    lines += [
        "",
        "Notes",
        "",
        "- Rule 1 and rule 2 should match the exact distribution; they do if their p-values are not small.",
        f"- Rule 3 uses a jam probability of {int(JAM_P * 100)}% per attempt on half of the slots and 0% on the rest. "
        "Switching slot after a jam favours the slots that never jam; retrying the same slot does not.",
        "- With alternating jam-prone slots both colours are hit equally, so the colour count hides most of the bias; "
        "the 4-card permutation test does not.",
        f"- ZONJIE: {B['recorded_attempt_rows']} recorded attempt rows, {B['complete_failure_rows']} complete failures, "
        f"excluded by rule: {excl}. "
        f"If the machine were a uniform shuffler, the chance of {B['outside_range_count']} or more of "
        f"{B['analysed_n']} decks outside the range would be {B['p_at_least_this_many_outside_if_uniform']:.2e}.",
        "",
    ]
    (HERE / "RESULTS.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()

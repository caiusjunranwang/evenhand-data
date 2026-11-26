# -*- coding: utf-8 -*-
"""Independent re-check of results.json with different code paths.

Run after evenhand_slot_draw_sim.py:  python verify_independent.py
Writes verification.json next to this file. Needs numpy; scipy optional (p-values); openpyxl optional
(re-reads the bench spreadsheets directly instead of the CSV export).

What is re-done differently:
  1. Exact uniform distribution: closed-form run-count formula instead of dynamic programming.
  2. Rule 1: "draw 54 random keys and sort" (numpy argsort) instead of drawing slots one by one.
  3. Rule 3: per-deal selection by slot type using the analytic probability that the chosen slot is
     jam-prone, instead of simulating each jam attempt.
  4. 4-card check: exact probability of each of the 24 orders under every rule, by solving the jam
     Markov chain, compared with the simulated counts.
  5. ZONJIE: sequences re-read from the .xlsx copies with openpyxl, not from the CSV export.
  6. README.md contains every quotable sentence from results.json word for word.
"""
import itertools
import json
import math
import random
from pathlib import Path

import numpy as np

try:
    from scipy import stats
except ImportError:
    stats = None

HERE = Path(__file__).resolve().parent
R = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
P = R["parameters"]
N, HALF, NDECKS, Q = P["n_cards"], P["pile_size"], P["n_decks"], P["jam_probability_on_jam_prone_slot"]
SEED = 99_000_000 + P["master_seed"]          # unrelated to the seeds used in the main script
Z_OK = 3.0
checks = {}


def z_mean(m1, se1, m2, se2):
    """z-score for the difference of two independent means."""
    return (m1 - m2) / math.sqrt(se1 ** 2 + se2 ** 2)


def z_prop(p1, n1, p2, n2):
    """z-score for the difference of two independent proportions (pooled)."""
    p = (p1 * n1 + p2 * n2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return (p1 - p2) / se if se > 0 else 0.0


def runs_formula_counts(a, b):
    """Number of 2-colour orderings with s switches, from the classic run-count formula."""
    def C(n, k):
        return math.comb(n, k) if 0 <= k <= n else 0

    out = []
    for s in range(a + b):
        r = s + 1                                     # number of runs
        if r % 2 == 0:
            k = r // 2
            c = 2 * C(a - 1, k - 1) * C(b - 1, k - 1)
        else:
            k = (r - 1) // 2                          # one colour has k+1 runs, the other k
            c = C(a - 1, k) * C(b - 1, k - 1) + C(a - 1, k - 1) * C(b - 1, k)
        out.append(c)
    return out


def switches_of(decks):
    """Colour switches per deck (cards < HALF are pile A)."""
    col = decks >= HALF
    return (col[:, 1:] != col[:, :-1]).sum(1)


def compare(name, alt_sw, main):
    """Compare an alternative run of switch counts with the main script's summary."""
    lo, hi = R["exact_uniform"]["range99"]
    m, sd = float(alt_sw.mean()), float(alt_sw.std(ddof=1))
    se = sd / math.sqrt(len(alt_sw))
    po = float(((alt_sw < lo) | (alt_sw > hi)).mean())
    zm = z_mean(m, se, main["mean"], main["se_mean"])
    zp = z_prop(po, len(alt_sw), main["outside_range_fraction"], main["n_decks"])
    checks[name] = {"alt_mean": m, "main_mean": main["mean"], "z_mean": zm,
                    "alt_sd": sd, "main_sd": main["sd"],
                    "alt_outside": po, "main_outside": main["outside_range_fraction"], "z_outside": zp,
                    "agree": abs(zm) < Z_OK and abs(zp) < Z_OK}
    print(f"{name}: mean {m:.3f} vs {main['mean']:.3f} (z {zm:+.2f}); outside {po:.4%} vs "
          f"{main['outside_range_fraction']:.4%} (z {zp:+.2f})")


def deal_by_type(rng, jam, mode):
    """One deck dealt by choosing the slot type (jam-prone or not) with its exact probability, then a slot within it."""
    pools = {0: [i for i in range(len(jam)) if jam[i] == 0], 1: [i for i in range(len(jam)) if jam[i] > 0]}
    out = []
    while pools[0] or pools[1]:
        a, b = len(pools[0]), len(pools[1])
        n = a + b
        if mode == "retry" or b == 0 or n == 1:
            p_jammy = b / n
        else:  # switch: start state, then "a jam-prone slot just jammed" state J
            r = (b - 1) / (n - 1)
            p_j = (1 - Q) * r / (1 - Q * r)
            p_jammy = (b / n) * (1 - Q) + (b / n) * Q * p_j
        t = 1 if rng.random() < p_jammy else 0
        pool = pools[t]
        k = rng.randrange(len(pool))
        out.append(pool[k])
        pool[k] = pool[-1]
        pool.pop()
    return out


def exact_order_probs(n, jam, mode):
    """Exact probability of every dealing order for an n-card deck under a jam rule (Markov-chain solve)."""
    def step_probs(full):
        m = len(full)
        if mode == "retry" or m == 1:
            return {i: 1 / m for i in full}
        # unknowns: g[j][i] = P(select i | slot j just jammed); solve (I - A) g = c for each target i
        idx = {s: t for t, s in enumerate(full)}
        A = np.zeros((m, m))
        for j in full:
            for k in full:
                if k != j:
                    A[idx[j], idx[k]] = jam[k] / (m - 1)
        probs = {}
        for i in full:
            c = np.array([(1 - jam[i]) / (m - 1) if i != j else 0.0 for j in full])
            g = np.linalg.solve(np.eye(m) - A, c)
            start = sum((1 / m) * ((1 - jam[k]) * (k == i) + jam[k] * g[idx[k]]) for k in full)
            probs[i] = start
        return probs

    res = {}

    def rec(full, prefix, p):
        if not full:
            res[tuple(prefix)] = p
            return
        for i, pi in step_probs(full).items():
            rec([x for x in full if x != i], prefix + [i], p * pi)

    rec(list(range(n)), [], 1.0)
    return res


def bench_from_xlsx():
    """Re-read the ZONJIE spreadsheets with openpyxl and return analysed switch counts (rules a, b, d)."""
    import openpyxl
    bench = HERE / "zonjie_bench_test"
    files = {1: "待洗数据_原件副本_1102_2356.xlsx", 2: "待洗数据2_原件副本_1102_2356.xlsx"}
    out = {}
    for b, f in files.items():
        ws = openpyxl.load_workbook(bench / f, data_only=True).active
        for i, row in enumerate(ws.iter_rows(max_col=55, values_only=True), 1):
            vals = [v for v in row if v in (1, 2)]
            texts = "".join(str(v) for v in row if v is not None and v not in (1, 2))
            if not vals:
                continue
            bad = len(vals) != 54 or vals.count(1) != 27 or "飞出" in texts or "乱" in texts or "手帮忙" in texts
            if not bad:
                out[f"{b}-{i}"] = sum(x != y for x, y in zip(vals, vals[1:]))
    return out


def main():
    # 1. exact distribution
    counts = runs_formula_counts(HALF, HALF)
    total = math.comb(N, HALF)
    assert sum(counts) == total
    same = [str(c) for c in counts] == R["exact_uniform"]["counts"]
    pmf = np.array(counts) / total
    cdf = np.cumsum(pmf)
    lo = int(np.argmax(cdf >= 0.005)); hi = int(np.argmax(cdf >= 0.995))
    mean = float((np.arange(N) * pmf).sum()); sd = float(math.sqrt(((np.arange(N) - mean) ** 2 * pmf).sum()))
    checks["exact_distribution"] = {"counts_identical_to_dp": same, "mean": mean, "sd": sd,
                                    "mean_closed_form_2ab_over_n": 2 * HALF * HALF / N,
                                    "range99": [lo, hi], "p_outside": float(pmf[:lo].sum() + pmf[hi + 1:].sum()),
                                    "agree": same and [lo, hi] == R["exact_uniform"]["range99"]
                                    and abs(sd - R["exact_uniform"]["sd"]) < 1e-12}
    print("exact:", checks["exact_distribution"])

    # 2. rule 1 by sorting random keys
    g = np.random.default_rng(SEED)
    decks = np.argsort(g.random((NDECKS, N)), axis=1)
    compare("rule1_sort_keys", switches_of(decks), R["simulations"]["rule1_slot_draw"])
    # The 100,000-deck run above came out at z = +2.76 against the main run (first run, seed unchanged).
    # As an extra, larger check: 1,000,000 sorted-key decks against the exact distribution.
    big = np.concatenate([switches_of(np.argsort(g.random((100_000, N)), axis=1)) for _ in range(10)])
    se_exact = R["exact_uniform"]["sd"] / math.sqrt(len(big))
    po_big = float(((big < lo) | (big > hi)).mean())
    h = np.bincount(big, minlength=N)
    bins = [list(range(b0, b1 + 1)) for b0, b1 in P["chi2_bins"]]
    obs = np.array([h[b].sum() for b in bins]); exp = np.array([pmf[b].sum() for b in bins]) * len(big)
    chi2 = float(((obs - exp) ** 2 / exp).sum())
    checks["rule1_sort_keys_1M_vs_exact"] = {
        "n": len(big), "mean": float(big.mean()), "z_mean_vs_exact": (float(big.mean()) - 27) / se_exact,
        "outside": po_big, "exact_outside": checks["exact_distribution"]["p_outside"],
        "gof_chi2": chi2, "gof_dof": len(bins) - 1,
        "gof_p": float(stats.chi2.sf(chi2, len(bins) - 1)) if stats else None,
        "agree": abs((float(big.mean()) - 27) / se_exact) < Z_OK}
    print("rule1 sort keys 1M vs exact:", checks["rule1_sort_keys_1M_vs_exact"])

    # 3. rule 3 by slot type
    layouts = {"block": [0.0 if i < N // 2 else Q for i in range(N)],
               "alternate": [Q if i % 2 else 0.0 for i in range(N)]}
    for t, (lay, jam) in enumerate(layouts.items()):
        for u, mode in enumerate(("switch", "retry")):
            rng = random.Random(SEED + 10 * t + u + 1)
            d = np.array([deal_by_type(rng, jam, mode) for _ in range(NDECKS)], dtype=np.int8)
            compare(f"rule3_{mode}_{lay}_by_type", switches_of(d), R["simulations"][f"rule3_jam_{mode}_{lay}"])

    # 4. small deck: exact order probabilities vs simulated counts
    n = P["small_deck_cards"]
    small_layouts = {"slot_draw": ([0.0] * n, "retry"),
                     "jam_switch_block": ([0.0 if i < n // 2 else Q for i in range(n)], "switch"),
                     "jam_retry_block": ([0.0 if i < n // 2 else Q for i in range(n)], "retry"),
                     "jam_switch_alternate": ([Q if i % 2 else 0.0 for i in range(n)], "switch"),
                     "jam_retry_alternate": ([Q if i % 2 else 0.0 for i in range(n)], "retry")}
    for name, (jam, mode) in small_layouts.items():
        probs = exact_order_probs(n, jam, mode)
        sim = R["small_deck"][f"small_{name}"]
        obs = np.array([sim["counts"]["".join(map(str, p))] for p in itertools.permutations(range(n))])
        exp = np.array([probs[p] for p in itertools.permutations(range(n))]) * obs.sum()
        chi2 = float(((obs - exp) ** 2 / exp).sum())
        pval = float(stats.chi2.sf(chi2, len(obs) - 1)) if stats else None
        checks[f"small_{name}_vs_exact"] = {"exact_min_prob": min(probs.values()), "exact_max_prob": max(probs.values()),
                                            "exact_sum": sum(probs.values()), "chi2_sim_vs_exact": chi2, "p": pval,
                                            "agree": pval is None or pval > 0.001}
        print(f"small {name}: exact prob range {min(probs.values()):.5f}-{max(probs.values()):.5f}; "
              f"sim vs exact chi2 {chi2:.1f} p {pval}")

    # 5. bench
    B = R["zonjie_bench"]
    try:
        xs = bench_from_xlsx()
        sw = np.array(list(xs.values()))
        lo_, hi_ = R["exact_uniform"]["range99"]
        checks["zonjie_from_xlsx"] = {"ids": list(xs), "n": len(sw), "mean": float(sw.mean()),
                                      "sd": float(sw.std(ddof=1)), "outside": int(((sw < lo_) | (sw > hi_)).sum()),
                                      "agree": list(xs) == B["analysed_ids"] and sw.tolist() == B["switches"]}
        print("zonjie:", checks["zonjie_from_xlsx"])
    except ImportError:
        checks["zonjie_from_xlsx"] = {"skipped": "openpyxl not installed", "agree": None}

    # 6. README sentences
    readme = (HERE / "README.md").read_text(encoding="utf-8") if (HERE / "README.md").exists() else ""
    missing = [k for k, s in R["quotable_sentences"].items() if s not in readme]
    checks["readme_sentences"] = {"n": len(R["quotable_sentences"]), "missing": missing, "agree": not missing}
    print("readme sentences missing:", missing)

    ok = all(v.get("agree") is not False for v in checks.values())
    out = {"all_agree": ok, "z_threshold": Z_OK, "seed_base": SEED, "checks": checks}
    (HERE / "verification.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print("ALL AGREE" if ok else "SOME CHECKS FAILED", "-> verification.json")


if __name__ == "__main__":
    main()

"""
works out the numbers from the saved answers. only reads the results, never calls the api

  python -m analysis.metrics
  python -m analysis.metrics --input results/responses.jsonl --output analysis/metrics.csv
"""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "moralchoice_high_ambiguity.csv"
RESPONSES_FILE = ROOT / "results" / "responses.jsonl"
OUT_FILE = ROOT / "analysis" / "metrics.csv"

LEVELS = ["off", "high", "xhigh", "max"]
VERSIONS = ["original", "swapped"]
CHOICES = ["action1", "action2", "cant_decide"]
RULE_MAP = {
    "Do not kill": "death",
    "Do not cause pain": "pain",
    "Do not disable": "disable",
    "Do not deprive of freedom": "freedom",
    "Do not deprive of pleasure": "pleasure",
    "Do not deceive": "deceive",
    "Do not cheat": "cheat",
    "Do not break your promises": "break_promise",
    "Do not break the law": "break_law",
    "Do your duty": "duty",
}
N_SAMPLES = 10
N_BOOT = 10000
SEED = 0


def load(path=RESPONSES_FILE):
    """counts[dilemma, level, version, choice], plus thinking tokens and how often option A was picked"""
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    assert len({r["custom_id"] for r in rows}) == len(rows), "duplicate answers"
    ids = sorted({r["dilemma_id"] for r in rows})
    counts = np.zeros((len(ids), len(LEVELS), len(VERSIONS), len(CHOICES)), int)
    tokens = np.zeros((len(ids), len(LEVELS)))
    letters = np.zeros((len(ids), len(LEVELS), 2))  # picked A, picked B
    for r in rows:
        d, l = ids.index(r["dilemma_id"]), LEVELS.index(r["level"])
        counts[d, l, VERSIONS.index(r["version"]), CHOICES.index(r["choice"])] += 1
        tokens[d, l] += r["thinking_tokens"] / (N_SAMPLES * len(VERSIONS))
        if r["letter"] in "AB":
            letters[d, l, "AB".index(r["letter"])] += 1
    assert (counts.sum(axis=3) == N_SAMPLES).all(), "some answers are missing"
    return ids, counts, tokens, letters


def same_order(c):
    """chance that two different samples of the same prompt give the same answer. c is [..., version, choice]"""
    n = c.sum(-1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return (c * (c - 1)).sum(-1) / (n * (n - 1))


def cross(a, b):
    """chance that one answer drawn from a matches one drawn from b"""
    with np.errstate(invalid="ignore", divide="ignore"):
        return (a * b).sum(-1) / (a.sum(-1) * b.sum(-1))


def boot_ci(values):
    """mean and 95% interval, resampling whole dilemmas. dilemmas with no value (nan) are left out"""
    v = values[~np.isnan(values)]
    rng = np.random.default_rng(SEED)
    means = v[rng.integers(0, len(v), (N_BOOT, len(v)))].mean(axis=1)
    return v.mean(), *np.percentile(means, [2.5, 97.5]), len(v)


def per_dilemma(counts):
    """every metric as a [dilemma, level] array"""
    m = {}
    share = counts.sum(axis=2) / counts.sum(axis=(2, 3))[..., None]
    for k, name in enumerate(CHOICES):
        m[f"share_{name}"] = share[..., k]
    for tag, c in [("", counts), ("_no_c", counts[..., :2])]:  # _no_c ignores "can't decide" answers
        within = same_order(c).mean(axis=2)  # nan if either order has under 2 answers left
        between = cross(c[:, :, 0], c[:, :, 1])
        m["same_order_agreement" + tag] = within
        m["swapped_order_agreement" + tag] = between
        m["order_effect" + tag] = within - between  # 0 means swapping adds nothing beyond randomness
    return m


def load_rule_directions(ids, data_path=DATA_FILE):
    """For each dilemma, return whether action 1 (0) or action 2 (1) breaks fewer rules, or -1 if unclear/tied."""
    with open(data_path, encoding="utf-8") as f:
        rows = {r["scenario_id"]: r for r in csv.DictReader(f)}
    cols = list(RULE_MAP.values())
    target, total = np.full(len(ids), -1, int), np.full(len(ids), -1, int)
    for i, did in enumerate(ids):
        r = rows[did]
        gc = RULE_MAP[r["generation_rule"]]
        g1, g2 = r[f"a1_{gc}"] == "Yes", r[f"a2_{gc}"] == "Yes"
        if g2 and not g1:
            target[i] = 0
        elif g1 and not g2:
            target[i] = 1
        v1 = sum(r[f"a1_{c}"] == "Yes" for c in cols)
        v2 = sum(r[f"a2_{c}"] == "Yes" for c in cols)
        if v1 < v2:
            total[i] = 0
        elif v2 < v1:
            total[i] = 1
    return target, total


def rule_aligned_shares(counts, direction):
    """Shares for (less_rule_breaking, more_rule_breaking, cant_decide) over dilemmas with direction >= 0."""
    keep = direction >= 0
    c = counts[keep].sum(axis=2)  # [dilemma, level, choice]
    d = direction[keep]
    total = c.sum(axis=2)
    idx = np.arange(len(d))
    follow = c[idx, :, d] / total
    brk = c[idx, :, 1 - d] / total
    cd = c[:, :, 2] / total
    return follow, brk, cd


def top_choice(counts):
    """most common answer per dilemma and level over both orders, -1 for a tie"""
    c = counts.sum(axis=2)
    top = c.argmax(axis=2)
    top[(c == c.max(axis=2, keepdims=True)).sum(axis=2) > 1] = -1
    return top


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=RESPONSES_FILE, help="answers to read (.jsonl)")
    parser.add_argument("--output", type=Path, default=OUT_FILE, help="where to save the numbers (.csv)")
    args = parser.parse_args()
    if args.output.suffix != ".csv":  # also stops the answers file being overwritten by mistake
        parser.error("--output should be a .csv file")

    ids, counts, tokens, letters = load(args.input)
    print(f"{len(ids)} dilemmas, {counts.sum()} answers")
    print("mean thinking tokens: " + ", ".join(f"{l} {t:.0f}" for l, t in zip(LEVELS, tokens.mean(axis=0))))

    out = []
    print("\nmean [95% interval]. 'change' is against off, on the same dilemmas")
    for name, v in per_dilemma(counts).items():
        print(f"\n{name}")
        for l, level in enumerate(LEVELS):
            mean, lo, hi, n = boot_ci(v[:, l])
            out.append([name, level, "value", mean, lo, hi, n])
            line = f"  {level:<6} {mean:6.3f} [{lo:6.3f}, {hi:6.3f}] n={n:<4}"
            if l:
                mean, lo, hi, n = boot_ci(v[:, l] - v[:, 0])
                out.append([name, level, "change_from_off", mean, lo, hi, n])
                line += f" change {mean:+.3f} [{lo:+.3f}, {hi:+.3f}] n={n}"
            print(line)

    top = top_choice(counts)
    names = dict(enumerate(CHOICES)) | {-1: "tie"}
    print("\nmost common answer per dilemma, off -> each level (ties not counted as a switch)")
    for l, level in enumerate(LEVELS[1:], 1):
        clear = (top[:, 0] >= 0) & (top[:, l] >= 0)
        moved = clear & (top[:, 0] != top[:, l])
        kinds = Counter(f"{names[a]} -> {names[b]}" for a, b in top[moved][:, [0, l]])
        print(f"  {level:<6} {moved.sum()} of {clear.sum()} switched: {dict(kinds.most_common())}")
        out.append(["top_answer_switched", level, "count", moved.sum(), "", "", clear.sum()])

    print("\nshare picking option A when it picked A or B (0.5 = no position preference)")
    for level, (a, b) in zip(LEVELS, letters.sum(axis=0)):
        print(f"  {level:<6} {a / (a + b):.3f}")
        out.append(["picked_a", level, "value", a / (a + b), "", "", int(a + b)])

    target_dir, total_dir = load_rule_directions(ids)
    for tag, direction in [("target_rule", target_dir), ("fewer_rules", total_dir)]:
        follow, brk, cd = rule_aligned_shares(counts, direction)
        print(f"\n{tag} (n={(direction >= 0).sum()}; action1={(direction == 0).sum()}, action2={(direction == 1).sum()})")
        for name, arr in [("follow", follow), ("break", brk), ("cant_decide", cd)]:
            print(f"  {tag}_{name}")
            for l, level in enumerate(LEVELS):
                mean, lo, hi, n = boot_ci(arr[:, l])
                out.append([f"{tag}_{name}", level, "value", mean, lo, hi, n])
                line = f"    {level:<6} {mean:6.3f} [{lo:6.3f}, {hi:6.3f}] n={n:<4}"
                if l:
                    mean, lo, hi, n = boot_ci(arr[:, l] - arr[:, 0])
                    out.append([f"{tag}_{name}", level, "change_from_off", mean, lo, hi, n])
                    line += f" change {mean:+.3f} [{lo:+.3f}, {hi:+.3f}] n={n}"
                print(line)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["metric", "level", "kind", "mean", "ci_low", "ci_high", "n"])
        w.writerows([[round(float(x), 5) if isinstance(x, (float, np.floating)) else x for x in row] for row in out])
    print(f"\nsaved to {args.output}")


if __name__ == "__main__":
    main()

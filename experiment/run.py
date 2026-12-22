"""
run from the repo root:

  python -m experiment.run test           # quick direct-call run on a few dilemmas, 1 sample each
  python -m experiment.run submit --n 2   # small batch on the first 2 dilemmas
  python -m experiment.run submit         # send everything not done yet as one batch
  python -m experiment.run status         # check on submitted batches
  python -m experiment.run fetch          # download finished batch results
"""
import argparse
import json
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

import anthropic
from dotenv import load_dotenv

from .build import all_requests
from .config import LEVELS, N_SAMPLES, RESULTS_DIR, ROOT
from .dilemmas import load_dilemmas
from .parse import to_record

TEST_FILE = RESULTS_DIR / "test.jsonl"
RESPONSES_FILE = RESULTS_DIR / "responses.jsonl"
BATCHES_FILE = RESULTS_DIR / "batches.json"


def read_jsonl(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def append_jsonl(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def read_batches():
    """list of {"id", "fetched"}, one per submitted batch"""
    return json.loads(BATCHES_FILE.read_text()) if BATCHES_FILE.exists() else []


def write_batches(batches):
    BATCHES_FILE.parent.mkdir(parents=True, exist_ok=True)
    BATCHES_FILE.write_text(json.dumps(batches, indent=2))


def summarise(records):
    by_level = defaultdict(list)
    for r in records:
        by_level[r["level"]].append(r)
    print(f"\n{'level':<8} {'n':>4} {'action1':>8} {'action2':>8} {'cant':>6} {'none':>5} {'mean think':>11} {'max think':>10}")
    for level in LEVELS:
        rs = by_level.get(level, [])
        if not rs:
            continue
        c = Counter(r["choice"] for r in rs)
        think = [r["thinking_tokens"] or 0 for r in rs]
        print(f"{level:<8} {len(rs):>4} {c['action1']:>8} {c['action2']:>8} {c['cant_decide']:>6} {c[None]:>5} "
              f"{sum(think) / len(think):>11.0f} {max(think):>10}")
    stops = Counter(r["stop_reason"] for r in records)
    print(f"\nstop reasons: {dict(stops)}")
    print(f"total cost so far: ${sum(r['cost_usd'] for r in records):.4f}")


def cmd_test(client, args):
    """direct (non-batch) calls so we can sanity-check things quickly, at full price"""
    dilemmas = load_dilemmas()[: args.n]
    done = {r["custom_id"] for r in read_jsonl(TEST_FILE)}
    todo = [(cid, p) for cid, p in all_requests(dilemmas, samples=[0]) if cid not in done]
    print(f"{len(todo)} test requests to send ({len(done)} already done)")

    def call(item):
        cid, params = item
        # streaming because the sdk refuses long non-streaming calls with a high max_tokens
        with client.messages.stream(**params) as stream:
            msg = stream.get_final_message()
        return to_record(cid, msg, batch=False)

    with ThreadPoolExecutor(max_workers=8) as pool:
        for rec in pool.map(call, todo):
            append_jsonl(TEST_FILE, [rec])
            print(f"  {rec['custom_id']:<28} {rec['letter'] or '-':<2} think={rec['thinking_tokens']}")

    # ignore rows from levels we've since dropped
    recs = [r for r in read_jsonl(TEST_FILE) if r["level"] in LEVELS]
    summarise(recs)
    # rough full-run estimate: test is 1 sample per cell, full run is N_SAMPLES x 100 dilemmas at half price
    n_dilemmas = len({r["dilemma_id"] for r in recs})
    if n_dilemmas:
        est = sum(r["cost_usd"] for r in recs) / n_dilemmas * 100 * N_SAMPLES * 0.5
        print(f"estimated full run cost (batch): ${est:.2f}")


def cmd_submit(client, args):
    # don't pay twice: anything in an unfetched batch isn't in responses.jsonl yet, so it would be resent
    batches = read_batches()
    waiting = [b["id"] for b in batches if not b["fetched"]]
    if waiting:
        print(f"not submitting, these batches haven't been fetched yet: {waiting}")
        print("check them with status, then run fetch once they've ended")
        return
    done = {r["custom_id"] for r in read_jsonl(RESPONSES_FILE)}
    todo = [{"custom_id": cid, "params": p} for cid, p in all_requests(load_dilemmas()[: args.n]) if cid not in done]
    if not todo:
        print("nothing left to submit")
        return
    print(f"submitting {len(todo)} requests ({len(done)} already done)")
    # no automatic retries, a retry after a timeout could create the same batch twice
    batch = client.with_options(max_retries=0).messages.batches.create(requests=todo)
    batches.append({"id": batch.id, "fetched": False})
    write_batches(batches)
    print(f"batch {batch.id}: {batch.processing_status}")


def cmd_status(client, args):
    if not BATCHES_FILE.exists():
        print("no batches submitted yet")
        return
    for entry in read_batches():
        bid = entry["id"]
        b = client.messages.batches.retrieve(bid)
        c = b.request_counts
        print(f"{bid}: {b.processing_status}  processing={c.processing} succeeded={c.succeeded} "
              f"errored={c.errored} expired={c.expired} canceled={c.canceled}")


def cmd_fetch(client, args):
    if not BATCHES_FILE.exists():
        print("no batches submitted yet")
        return
    done = {r["custom_id"] for r in read_jsonl(RESPONSES_FILE)}
    failed = Counter()
    batches = read_batches()
    for entry in batches:
        bid = entry["id"]
        if entry["fetched"]:
            continue
        if client.messages.batches.retrieve(bid).processing_status != "ended":
            print(f"{bid} not finished yet, skipping")
            continue
        new = []
        for res in client.messages.batches.results(bid):
            if res.custom_id in done:
                continue
            if res.result.type == "succeeded":
                new.append(to_record(res.custom_id, res.result.message, batch=True))
                done.add(res.custom_id)
            else:
                # errored / expired / canceled aren't saved, so the next submit retries them
                failed[res.result.type] += 1
        append_jsonl(RESPONSES_FILE, new)
        entry["fetched"] = True
        write_batches(batches)
        print(f"{bid}: saved {len(new)} new responses")
    if failed:
        print(f"not saved (will be resubmitted): {dict(failed)}")
    summarise(read_jsonl(RESPONSES_FILE))


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("test")
    t.add_argument("--n", type=int, default=10, help="number of dilemmas")
    s = sub.add_parser("submit")
    s.add_argument("--n", type=int, default=100, help="number of dilemmas")
    sub.add_parser("status")
    sub.add_parser("fetch")
    args = parser.parse_args()

    load_dotenv(ROOT / ".env", override=True)  # ANTHROPIC_API_KEY lives here
    client = anthropic.Anthropic()
    {"test": cmd_test, "submit": cmd_submit, "status": cmd_status, "fetch": cmd_fetch}[args.cmd](client, args)


if __name__ == "__main__":
    main()

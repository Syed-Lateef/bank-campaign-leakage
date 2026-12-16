"""Download the cited release, verify its bytes and export aggregate results."""

import csv
import hashlib
import io
import json
from pathlib import Path
from figures import call_rule, draw
import sqlite3
import urllib.request
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results"
OUT.mkdir(exist_ok=True)
DATA = ROOT / "data" / "source.zip"


def archive():
    # Never silently analyse a different release or a partial download.
    if not DATA.exists():
        DATA.parent.mkdir(exist_ok=True)
        with urllib.request.urlopen(URL, timeout=180) as response:
            payload = response.read()
        if hashlib.sha256(payload).hexdigest() != SHA256:
            raise ValueError("Unexpected UCI release. Check the source and checksum.")
        DATA.write_bytes(payload)
    if hashlib.sha256(DATA.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Invalid data/source.zip. Remove it and run again.")
    return ZipFile(DATA)


def export(name, rows):
    # The same table drives the published CSV and the chart.
    with (OUT / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


URL = "https://archive.ics.uci.edu/static/public/222/bank+marketing.zip"
SHA256 = "e0bf5f5de5b846e2f18e9d90606637267d46dfa260e0f17bb12e605db5efbeb4"


PRIOR = "Prior outcome"
LEAK = "With duration"
BANDS = ["under 1 min", "1–3 min", "3–6 min", "6–10 min", "10+ min"]
HISTORY = ("success", "failure", "nonexistent")


def read_rows():
    """Use the complete date-ordered file, never the shuffled 10% sample."""
    with archive() as z, ZipFile(io.BytesIO(z.read("bank-additional.zip"))) as inner:
        content = inner.read("bank-additional/bank-additional-full.csv").decode()
    return list(csv.DictReader(io.StringIO(content), delimiter=";"))


def audit(rows):
    """Reject invalid analysis fields. Flag ambiguous repeats without dropping them."""
    for i, r in enumerate(rows, 1):
        if (
            r.get("y") not in ("yes", "no")
            or r.get("poutcome") not in HISTORY
            or not (r.get("duration") or "").isdigit()
        ):
            raise ValueError(f"Check outcome, history or duration in record {i}")
    return dict(
        records=len(rows),
        fields=len(rows[0]),
        yes=count_yes(rows),
        repeats=len(rows) - len({tuple(r.values()) for r in rows}),
        unknown=sum("unknown" in r.values() for r in rows),
        blank=sum(any(v in ("", None) for v in r.values()) for r in rows),
        zero_seconds=sum(int(r["duration"]) == 0 for r in rows),
    )


def count_yes(rows):
    return sum(r["y"] == "yes" for r in rows)


def learn(rows, cut):
    """SQL counts both periods but builds the ranking from the early period alone."""
    db = sqlite3.connect(":memory:")
    try:
        db.row_factory = sqlite3.Row
        db.execute("CREATE TABLE campaigns(split, prior, seconds, subscribed)")
        db.executemany(
            "INSERT INTO campaigns VALUES (?,?,?,?)",
            (
                (
                    "train" if i < cut else "test",
                    r["poutcome"],
                    int(r["duration"]),
                    r["y"] == "yes",
                )
                for i, r in enumerate(rows)
            ),
        )
        return [dict(r) for r in db.execute((ROOT / "segments.sql").read_text())]
    finally:
        db.close()


def allocate(segments, budget):
    """Give every row at the cutoff the same inclusion probability, even across groups."""
    if budget < 0:
        raise ValueError("Negative capacity")
    allocation = []
    for score in sorted({s["score"] for s in segments}, reverse=True):
        tied = [s for s in segments if s["score"] == score]
        n = sum(s["test_n"] for s in tied)
        take = min(n, budget)
        for s in tied:
            allocation.append(
                dict(
                    segment=s["segment"],
                    available=s["test_n"],
                    selected=take * s["test_n"] / n if n else 0,
                    hits=take * s["test_yes"] / n if n else 0,
                )
            )
        budget -= take
    if budget:
        raise ValueError("Insufficient test rows")
    return allocation


def expected_hits(segments, budget):
    return sum(r["hits"] for r in allocate(segments, budget))


def compare(segments, n, positives, pct):
    """Same number of places for all three lists. Round only for export."""
    budget = n * pct // 100
    for strategy in ("Random", PRIOR, LEAK):
        buckets = [s for s in segments if s["strategy"] == strategy]
        hits = (
            positives * budget / n
            if strategy == "Random"
            else expected_hits(buckets, budget)
        )
        yield dict(
            strategy=strategy,
            budget_pct=pct,
            calls=budget,
            expected_subscriptions=round(hits, 2),
            conversion_pct=round(hits * 100 / budget, 2),
            recall_pct=round(hits * 100 / positives, 2),
        )


def timeline(rows, history):
    """Freeze scores, then replay a separate one-in-five quota within each later block."""
    blocks = []
    for i in range(10):
        start, end = len(rows) * i // 10, len(rows) * (i + 1) // 10
        part = rows[start:end]
        block = dict(
            block=i + 1,
            first=start + 1,
            last=end,
            n=len(part),
            yes=count_yes(part),
            prior_success=sum(r["poutcome"] == "success" for r in part),
        )
        if i >= 7:
            local = []
            for s in history:
                subset = [r for r in part if r["poutcome"] == s["segment"]]
                local.append(dict(s, test_n=len(subset), test_yes=count_yes(subset)))
            calls = len(part) // 5
            block.update(
                calls=calls,
                random_pct=round(100 * block["yes"] / len(part), 2),
                history_pct=round(100 * expected_hits(local, calls) / calls, 2),
            )
        blocks.append(block)
    return blocks


def details(rows, cut, segments, quality):
    """Export compact chart inputs plus six illustrative, non-identifying examples."""
    history = [s for s in segments if s["strategy"] == PRIOR]
    duration = []
    for band in BANDS:
        cells = [s for s in segments if s["segment"].endswith("/" + band)]
        duration.append(
            dict(
                band=band,
                **{
                    k: sum(s[k] for s in cells)
                    for k in ("train_n", "train_yes", "test_n", "test_yes")
                },
            )
        )
    # Deliberately show both outcomes for each history. These are not a random sample.
    examples = []
    for prior in HISTORY:
        for y in ("yes", "no"):
            i = next(
                i
                for i in range(cut, len(rows))
                if rows[i]["poutcome"] == prior and rows[i]["y"] == y
            )
            examples.append(
                dict(row=i + 1, prior=prior, seconds=int(rows[i]["duration"]), y=y)
            )
    return dict(
        audit=quality,
        cut=cut,
        examples=examples,
        history=history,
        duration=duration,
        blocks=timeline(rows, history),
    )


def main():
    rows = read_rows()
    if len(rows) != 41188:
        raise ValueError("Unexpected release size")
    quality = audit(rows)
    cut = len(rows) * 7 // 10
    segments = learn(rows, cut)
    export("segments", segments)
    n, positives = len(rows) - cut, count_yes(rows[cut:])
    curve = [r for pct in range(1, 101) for r in compare(segments, n, positives, pct)]
    export("curve", curve)
    export("capacity", [r for r in curve if r["budget_pct"] in (10, 20, 30, 50, 100)])
    focus = [r for r in curve if r["budget_pct"] == 20]
    summary = dict(training=cut, holdout=n, subscriptions=positives, top_20=focus)
    report = details(rows, cut, segments, quality)
    for name, data in (("summary", summary), ("walkthrough", report)):
        (OUT / f"{name}.json").write_text(
            json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    call_rule(OUT, allocate(report["history"], focus[0]["calls"]))
    draw(OUT, report, curve)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

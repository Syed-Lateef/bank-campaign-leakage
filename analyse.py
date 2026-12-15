"""Download the cited release, verify its bytes and export aggregate results."""
import csv
import hashlib
import io
import json
from pathlib import Path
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
    # The same table drives the downloadable CSV and the chart.
    with (OUT / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def finish(metrics, title, subtitle, body):
    report = json.dumps(metrics, indent=2, sort_keys=True) + "\n"
    (OUT / "summary.json").write_text(report, encoding="utf-8")
    print(report)
    chart = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 400" role="img">
<title>{title}</title><desc>{subtitle}</desc>
<rect width="800" height="400" fill="#f4f7fc" rx="20"/>
<g font-family="Arial, sans-serif" fill="#16233f">
<text x="40" y="54" font-size="26" font-weight="bold">{title}</text>
<text x="40" y="86" font-size="17" fill="#51617c">{subtitle}</text>
{body}
</g></svg>"""
    (OUT / "chart.svg").write_text(chart + "\n", encoding="utf-8")


URL = "https://archive.ics.uci.edu/static/public/222/bank+marketing.zip"
SHA256 = "e0bf5f5de5b846e2f18e9d90606637267d46dfa260e0f17bb12e605db5efbeb4"


def expected_hits(segments, budget):
    """Allocate capacity by training score. Average over tied records."""
    hits = 0.0
    for score in sorted({s["score"] for s in segments}, reverse=True):
        tied = [s for s in segments if s["score"] == score]
        n = sum(s["test_n"] for s in tied)
        if n:
            take = min(n, budget)
            hits += take * sum(s["test_yes"] for s in tied) / n
            budget -= take
        if budget == 0:
            return hits
    raise ValueError("Insufficient test rows")


def main():
    with archive() as z, ZipFile(io.BytesIO(z.read("bank-additional.zip"))) as inner:
        content = inner.read("bank-additional/bank-additional-full.csv").decode()
    rows = list(csv.DictReader(io.StringIO(content), delimiter=";"))
    assert len(rows) == 41188 and all(r["y"] in ("yes", "no") for r in rows)
    cut = len(rows) * 7 // 10
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.execute("CREATE TABLE campaigns(split, prior, seconds, subscribed)")
    db.executemany("INSERT INTO campaigns VALUES (?,?,?,?)", (
        ("train" if i < cut else "test", r["poutcome"], int(r["duration"]), r["y"] == "yes")
        for i, r in enumerate(rows)
    ))
    segments = [dict(r) for r in db.execute((ROOT / "segments.sql").read_text())]
    export("segments", segments)
    n = len(rows) - cut
    positives = sum(r["y"] == "yes" for r in rows[cut:])
    results = []
    for pct in (10, 20, 30, 50, 100):
        budget = n * pct // 100
        for strategy in ("Random", "Prior outcome", "With duration"):
            buckets = [s for s in segments if s["strategy"] == strategy]
            hits = expected_hits(buckets, budget) if buckets else positives * budget / n
            assert 0 <= hits <= min(budget, positives)
            if pct == 100:
                assert abs(hits - positives) < 1e-6
            results.append(dict(strategy=strategy, budget_pct=pct, calls=budget,
                                expected_subscriptions=round(hits, 2),
                                conversion_pct=round(hits * 100 / budget, 2),
                                recall_pct=round(hits * 100 / positives, 2)))
    export("capacity", results)
    focus = [r for r in results if r["budget_pct"] == 20]
    chart = ""
    for i, (r, color) in enumerate(zip(focus, ["#8294b4", "#2853e3", "#bd5738"])):
        y = 132 + 78 * i
        w = round(r["conversion_pct"] * 5)
        chart += f'<text x="40" y="{y+22}" font-size="18">{r["strategy"]}</text>'
        chart += f'<rect x="186" y="{y}" width="500" height="32" rx="6" fill="#e1e8f4"/>'
        chart += f'<rect x="186" y="{y}" width="{w}" height="32" rx="6" fill="{color}"/>'
        chart += f'<text x="760" y="{y+23}" text-anchor="end" font-size="18">{r["conversion_pct"]:.1f}%</text>'
    chart += '<text x="40" y="366" font-size="16" fill="#a43e25">Duration is only known once the call ends.</text>'
    finish(dict(training=cut, holdout=n, subscriptions=positives, top_20=focus),
           "What if we could call only one person in five?",
           f"Expected conversion among {focus[0]['calls']:,} selected records · later 30% of the file", chart)


if __name__ == "__main__":
    main()

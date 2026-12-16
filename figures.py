"""Build self-contained GitHub figures from the same counts used by the portfolio."""

from html import escape

BLUE, GREY, ORANGE, TEAL = "#2457ce", "#70819b", "#b65024", "#007869"
INK, MUTED, RULE = "#122645", "#475d78", "#dfe7f2"


def text(x, y, value, size=16, colour=INK, anchor="start", weight=400):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{colour}">{escape(str(value))}</text>'


def box(x, y, w, h, fill, r=4):
    return f'<rect x="{x}" y="{y}" width="{w:.2f}" height="{h:.2f}" rx="{r}" fill="{fill}"/>'


def save(out, name, title, subtitle, body, caption, height):
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 {height}" role="img">
<title>{escape(title)}</title><desc>{escape(subtitle+" "+caption)}</desc>
{box(0,0,880,height,"#f6f9fe",18)}
<g font-family="Arial, sans-serif">
{text(32,45,title,25,weight=700)}
{text(32,75,subtitle,16,MUTED)}
{body}
{text(32,height-25,caption,16,MUTED)}
</g></svg>
"""
    (out / f"{name}.svg").write_text(svg, encoding="utf-8")


def bars(out, name, title, subtitle, rows, caption):
    """Zero-based percentage scale with an explicit denominator beside each mark."""
    body = ""
    for i, (label, pct, detail, colour) in enumerate(rows):
        y = 105 + i * 48
        body += text(32, y + 18, label, 16)
        body += box(207, y, 380, 23, RULE) + box(207, y, pct * 3.8, 23, colour)
        body += text(659, y + 18, f"{pct:.2f}%", 16, colour, "end", 700)
        body += text(848, y + 18, detail, 16, MUTED, "end")
    save(out, name, title, subtitle, body, caption, 156 + 48 * len(rows))


def draw(out, report, curve):
    focus = [r for r in curve if r["budget_pct"] == 20]
    # Compare only choices the bank could make before dialling.
    # Both bars have the full call list as their denominator.
    body = ""
    calls = focus[0]["calls"]
    for i, (row, label, colour) in enumerate(
        zip(focus[:2], ["Pick at random", "Use past replies"], [GREY, BLUE])
    ):
        y = 112 + 85 * i
        body += text(32, y, label, 18, INK, weight=700)
        body += text(
            848,
            y,
            f'About {row["expected_subscriptions"]:,.0f} of {calls:,}',
            18,
            INK,
            "end",
            700,
        )
        body += box(32, y + 13, 816, 21, RULE) + box(
            32, y + 13, 816 * row["expected_subscriptions"] / calls, 21, colour
        )
    gain = focus[1]["expected_subscriptions"] - focus[0]["expected_subscriptions"]
    save(
        out,
        "chart",
        "How many on each list opened a deposit?",
        f"Each list has {calls:,} names. The coloured part shows who opened a deposit. The rest didn’t.",
        body,
        f"Using past replies identified about {gain:,.0f} more people who opened a deposit.",
        287,
    )
    blocks = report["blocks"]
    body = ""
    for i, b in enumerate(blocks):
        x = 44 + i * 81
        # Each equal-height column represents every record in its block.
        share = b["yes"] / b["n"]
        height = 180 * share
        body += box(x, 105, 58, 180, "#dfe2e7", 0)
        body += box(x, 285 - height, 58, height, "#163f85", 0)
        body += text(x + 29, 129, f"{share:.2%}", 14, INK, "middle", 700)
        body += text(x + 29, 310, i + 1, 15, MUTED, "middle")
    save(
        out,
        "timeline",
        "What percentage opened a deposit?",
        "Each full bar is 100% of a block of about 4,119 records. Dark blue shows who signed up. Grey shows who didn’t.",
        body,
        "The bank’s records run from earliest to latest. I learned from blocks 1–7 and tested on blocks 8–10.",
        375,
    )
    for_history = []
    for h, name in zip(report["history"], ["Said yes", "Said no", "No earlier offer"]):
        for split, colour in [("train", GREY), ("test", BLUE)]:
            n, y = h[split + "_n"], h[split + "_yes"]
            for_history.append(
                (
                    name if split == "train" else "Later",
                    100 * y / n,
                    f"{y:,} of {n:,}",
                    colour,
                )
            )
    bars(
        out,
        "history",
        "Who opened a deposit this time?",
        "Grey shows earlier sign-up rates. Blue shows the same groups in the later records.",
        for_history,
        "Customers who said yes before had the highest deposit rate in both periods.",
    )
    bars(
        out,
        "duration",
        "Why call length looks so useful",
        "Later sign-up rates grouped by the length of the latest call",
        [
            (
                d["band"],
                100 * d["test_yes"] / d["test_n"],
                f'{d["test_yes"]:,} of {d["test_n"]:,}',
                ORANGE,
            )
            for d in report["duration"]
        ],
        "A customer who wants the deposit may stay on the line to complete the paperwork.",
    )
    # Each point uses the same pre-call ranking. Only the list size changes.
    body = ""
    for p in range(0, 101, 25):
        y = 330 - p * 2
        body += box(88, y, 735, 1, RULE, 0) + text(76, y + 5, f"{p}%", 14, MUTED, "end")
        body += text(88 + p * 7.35, 356, f"{p}%", 14, MUTED, "middle")
    body += text(455, 388, "Share of the later list selected", 16, INK, "middle")
    series = [r for r in curve if r["strategy"] == "Prior outcome"]
    for key, colour in [("conversion_pct", BLUE), ("recall_pct", TEAL)]:
        points = " ".join(
            f'{88+7.35*r["budget_pct"]:.2f},{330-2*r[key]:.2f}' for r in series
        )
        body += f'<polyline points="{points}" fill="none" stroke="{colour}" stroke-width="4"/>'
        body += f'<circle cx="235" cy="{330-2*series[19][key]}" r="6" fill="{colour}" stroke="white" stroke-width="2"/>'
    body += text(88, 109, "Sign-ups among selected records", 16, BLUE, weight=700)
    body += text(446, 109, "Share of all sign-ups reached", 16, TEAL, weight=700)
    save(
        out,
        "tradeoff",
        "A longer list reaches more people",
        "Using past replies to pick 1% to 100% of the names. The two markers show the 20% list.",
        body,
        "At full capacity every sign-up is on the list, but only about one in four selected records is a sign-up.",
        440,
    )
    pairs = []
    for b in blocks[7:]:
        pairs.extend(
            [
                (f'Block {b["block"]} · random', b["random_pct"], "823 names", GREY),
                ("Use past replies", b["history_pct"], "823 names", BLUE),
            ]
        )
    bars(
        out,
        "stability",
        "Would the rule have worked every time?",
        "Keep the earlier ranking. Choose one in five separately in each of the last three groups.",
        pairs,
        "Most of the advantage appears in the last group. A fresh trial is needed before rollout.",
    )

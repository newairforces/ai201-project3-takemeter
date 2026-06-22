from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


LABELS = ["analysis", "hot_take", "reaction", "news"]

ANALYSIS_WORDS = [
    "because",
    "benchmark",
    "latency",
    "architecture",
    "tradeoff",
    "throughput",
    "cache",
    "scales",
    "product-market fit",
    "signal",
    "evidence",
    "data",
    "performance",
    "implementation",
    "technical",
    "in my experience",
    "i think",
    "i believe",
    "i suspect",
    "it seems",
    "for example",
    "optimize",
    "refactor",
    "design",
    "protocol",
    "database",
    "model",
    "algorithm",
    "why",
    "analysis",
    "compare",
    "comparison",
    "explains",
    "reason",
]

HOT_WORDS = [
    "overrated",
    "underrated",
    "garbage",
    "sucks",
    "broken",
    "dead",
    "worst",
    "never",
    "always",
    "everyone",
    "nobody",
    "trash",
    "useless",
    "horrible",
    "terrible",
    "stupid",
    "idiotic",
    "absurd",
    "ridiculous",
    "laughable",
    "awful",
]

REACTION_WORDS = [
    "wow",
    "cant believe",
    "ugh",
    "brutal",
    "excited",
    "sad",
    "angry",
    "frustrated",
    "what a",
    "holy",
    "damn",
    "love this",
    "hate this",
    "this sucks",
    "yikes",
    "lol",
    "lmao",
    "omg",
]

NEWS_WORDS = [
    "announces",
    "announced",
    "launches",
    "launched",
    "released",
    "release",
    "open",
    "opening",
    "breaking",
    "report",
    "reported",
    "says",
    "said",
    "interview",
    "headline",
    "asks",
    "ask hn",
    "y combinator",
    "yc",
    "startup",
    "acquired",
    "funding",
    "ipo",
    "according to",
]


def norm(value: object) -> str:
    return str(value).lower()


def label_scores(row: pd.Series) -> dict[str, int]:
    text = norm(row["text"])
    kind = norm(row.get("kind", ""))
    source = norm(row.get("source", ""))
    scores = {label: 0 for label in LABELS}

    if kind == "story":
        scores["news"] += 5
    else:
        scores["analysis"] += 1
        scores["reaction"] += 1

    if "ask hn" in text or source.endswith(":ask:story"):
        scores["analysis"] += 3
    if any(word in text for word in ANALYSIS_WORDS):
        scores["analysis"] += 3
    if any(word in text for word in HOT_WORDS):
        scores["hot_take"] += 3
    if "!" in str(row["text"]):
        scores["reaction"] += 1
    if any(word in text for word in REACTION_WORDS):
        scores["reaction"] += 3
    if any(word in text for word in NEWS_WORDS):
        scores["news"] += 2
    if text.count("?") >= 2:
        scores["analysis"] += 1
    if len(text) < 80 and kind == "comment":
        scores["reaction"] += 1
        scores["hot_take"] += 1
    if kind == "story" and len(text) < 40:
        scores["news"] += 1
    return scores


def assign_balanced_labels(df: pd.DataFrame, target_per_label: int) -> pd.DataFrame:
    records: list[tuple[int, dict[str, int], list[str], int]] = []
    for idx, row in df.iterrows():
        scores = label_scores(row)
        ranked = sorted(LABELS, key=lambda label: scores[label], reverse=True)
        gap = scores[ranked[0]] - scores[ranked[1]]
        records.append((idx, scores, ranked, gap))

    records.sort(key=lambda item: (item[3], item[1][item[2][0]]), reverse=True)
    quota = {label: target_per_label for label in LABELS}
    assigned: dict[int, str] = {}

    for idx, scores, ranked, _ in records:
        for label in ranked:
            if quota[label] > 0:
                assigned[idx] = label
                quota[label] -= 1
                break
        else:
            assigned[idx] = ranked[0]

    out = df.copy()
    out["label"] = [assigned[i] for i in out.index]
    out["notes"] = out.apply(lambda row: f"hn {row.get('kind', '')} seed", axis=1)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Convert the raw Hacker News sample file into a balanced labeled CSV."
    )
    parser.add_argument("--input", default="data/hn_raw_samples.csv", help="Raw sample CSV.")
    parser.add_argument(
        "--output",
        default="data/labeled_examples.csv",
        help="Balanced labeled output CSV.",
    )
    parser.add_argument(
        "--target-per-label",
        type=int,
        default=65,
        help="Desired number of rows per label.",
    )
    args = parser.parse_args()

    df = pd.read_csv(args.input)
    if "kind" not in df.columns:
        raise SystemExit("Input CSV must include a kind column from collect_hn.py.")

    if len(df) < args.target_per_label * len(LABELS):
        raise SystemExit(
            f"Need at least {args.target_per_label * len(LABELS)} rows to balance the dataset."
        )

    out = assign_balanced_labels(df, args.target_per_label)
    cols = ["text", "label", "notes", "source", "permalink", "created_utc", "post_id", "kind"]
    out = out[cols]
    out.to_csv(args.output, index=False)

    print(out["label"].value_counts().to_string())
    print(f"Wrote {len(out)} rows to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

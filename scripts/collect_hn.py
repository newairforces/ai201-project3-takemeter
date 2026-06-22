from __future__ import annotations

import argparse
import csv
import html
import time
from collections import deque
from dataclasses import dataclass
from typing import Deque, Dict, Iterable, Iterator, List, Optional, Set

import requests


HN_API_BASE = "https://hacker-news.firebaseio.com/v0"


@dataclass(frozen=True)
class HNRow:
    text: str
    label: str
    notes: str
    source: str
    permalink: str
    created_utc: int
    post_id: str
    kind: str


def fetch_json(url: str, timeout: int = 30) -> object:
    response = requests.get(url, timeout=timeout)
    response.raise_for_status()
    return response.json()


def strip_html(text: str) -> str:
    if not text:
        return ""
    return html.unescape(text.replace("<p>", "\n\n").replace("<i>", "").replace("</i>", ""))


def get_story_ids(section: str, limit: int) -> List[int]:
    url = f"{HN_API_BASE}/{section}stories.json"
    ids = fetch_json(url)
    if not isinstance(ids, list):
        raise ValueError(f"Unexpected payload for {section}stories: {ids!r}")
    return [int(item) for item in ids[:limit]]


def get_item(item_id: int) -> Optional[Dict[str, object]]:
    url = f"{HN_API_BASE}/item/{item_id}.json"
    payload = fetch_json(url)
    if payload is None:
        return None
    if not isinstance(payload, dict):
        raise ValueError(f"Unexpected item payload for {item_id}: {payload!r}")
    return payload


def item_permalink(item: Dict[str, object]) -> str:
    item_type = item.get("type")
    item_id = item.get("id")
    if item_type == "story":
        return f"https://news.ycombinator.com/item?id={item_id}"
    if item_type == "comment":
        return f"https://news.ycombinator.com/item?id={item_id}"
    return f"https://news.ycombinator.com/item?id={item_id}"


def item_text(item: Dict[str, object], include_story_title: bool = True) -> str:
    item_type = item.get("type")
    if item_type == "story":
        title = strip_html(str(item.get("title") or "").strip())
        text = title
        if include_story_title and item.get("text"):
            story_text = strip_html(str(item.get("text") or "").strip())
            if story_text:
                text = f"{title}\n\n{story_text}" if title else story_text
        return text
    if item_type == "comment":
        return strip_html(str(item.get("text") or "").strip())
    return ""


def collect_rows(
    sections: List[str],
    total_limit: int,
    comments_per_story: int,
    include_story_titles: bool,
    sleep_s: float,
) -> List[HNRow]:
    rows: List[HNRow] = []
    seen_ids: Set[int] = set()

    for section in sections:
        for story_id in get_story_ids(section, total_limit):
            if len(rows) >= total_limit:
                break
            story = get_item(story_id)
            if not story or story.get("deleted") or story.get("dead"):
                continue
            if story.get("type") != "story":
                continue

            story_text = item_text(story, include_story_title=include_story_titles)
            if story_text:
                story_id_int = int(story.get("id") or 0)
                if story_id_int not in seen_ids:
                    rows.append(
                        HNRow(
                            text=story_text,
                            label="",
                            notes="",
                            source=f"hn:{section}:story",
                            permalink=item_permalink(story),
                            created_utc=int(story.get("time") or 0),
                            post_id=str(story_id_int),
                            kind="story",
                        )
                    )
                    seen_ids.add(story_id_int)

            kids = story.get("kids") or []
            if not isinstance(kids, list):
                continue

            queue: Deque[int] = deque(int(kid) for kid in kids[:comments_per_story])
            while queue and len(rows) < total_limit:
                comment_id = queue.popleft()
                if comment_id in seen_ids:
                    continue
                comment = get_item(comment_id)
                time.sleep(sleep_s)
                if not comment or comment.get("deleted") or comment.get("dead"):
                    continue
                if comment.get("type") != "comment":
                    continue

                text = item_text(comment, include_story_title=include_story_titles)
                if not text:
                    continue
                rows.append(
                    HNRow(
                        text=text,
                        label="",
                        notes="",
                        source=f"hn:{section}:comment",
                        permalink=item_permalink(comment),
                        created_utc=int(comment.get("time") or 0),
                        post_id=str(comment_id),
                        kind="comment",
                    )
                )
                seen_ids.add(comment_id)

                nested_kids = comment.get("kids") or []
                if isinstance(nested_kids, list):
                    for nested in nested_kids[:5]:
                        nested_id = int(nested)
                        if nested_id not in seen_ids and len(rows) < total_limit:
                            queue.append(nested_id)

            if len(rows) >= total_limit:
                break

    return rows


def write_csv(rows: Iterable[HNRow], output_path: str) -> None:
    fieldnames = [
        "text",
        "label",
        "notes",
        "source",
        "permalink",
        "created_utc",
        "post_id",
        "kind",
    ]
    with open(output_path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "text": row.text,
                    "label": row.label,
                    "notes": row.notes,
                    "source": row.source,
                    "permalink": row.permalink,
                    "created_utc": row.created_utc,
                    "post_id": row.post_id,
                    "kind": row.kind,
                }
            )


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Collect public Hacker News items through the official API and write a CSV template."
    )
    parser.add_argument(
        "--sections",
        nargs="+",
        default=["top", "new", "ask", "show"],
        choices=["top", "new", "ask", "show", "best"],
        help="HN story sections to sample.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=250,
        help="Maximum number of rows to collect across all sections.",
    )
    parser.add_argument(
        "--comments-per-story",
        type=int,
        default=10,
        help="How many top-level comments to inspect per story.",
    )
    parser.add_argument(
        "--output",
        default="data/hn_raw_samples.csv",
        help="Output CSV path.",
    )
    parser.add_argument(
        "--no-story-title",
        action="store_true",
        help="Do not include the story title in story rows.",
    )
    parser.add_argument(
        "--sleep",
        type=float,
        default=0.0,
        help="Optional pause between nested item requests.",
    )
    return parser


def main() -> int:
    parser = build_arg_parser()
    args = parser.parse_args()

    rows = collect_rows(
        sections=list(args.sections),
        total_limit=args.limit,
        comments_per_story=args.comments_per_story,
        include_story_titles=not args.no_story_title,
        sleep_s=args.sleep,
    )
    write_csv(rows, args.output)

    print(f"Wrote {len(rows)} rows to {args.output}")
    print("Next step: open the CSV and fill the label and notes columns manually.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

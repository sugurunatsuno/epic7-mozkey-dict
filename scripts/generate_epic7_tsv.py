#!/usr/bin/env python3
"""Generate a Mozkey 1.2.0 external dictionary TSV for Epic Seven characters."""

from __future__ import annotations

import argparse
import json
import os
import re
import urllib.request
from collections import defaultdict
from pathlib import Path

DEFAULT_SOURCE_URL = os.environ.get(
    "EPIC7_SOURCE_URL",
    "https://static.smilegatemegaport.com/gameRecord/epic7/epic7_hero.json",
)
DEFAULT_OVERRIDES_PATH = Path("data/overrides.tsv")
DEFAULT_OUTPUT_PATH = Path("dist/epic7_chars.tsv")
MAX_CANDIDATES_PER_READING = 64

# 末尾のカタカナ名（例: "執行人 ヴィルドレッド" -> "ヴィルドレッド", "バカンスのユピネ" -> "ユピネ"）を抽出
TRAILING_KATAKANA_RE = re.compile(r"([ァ-ヶヴー・]+)$")


def katakana_to_hiragana(text: str) -> str:
    """カタカナをひらがなへ変換する（長音符 'ー' は維持し、中黒 '・' は除去）。"""
    chars: list[str] = []
    for ch in text:
        code = ord(ch)
        if 0x30A1 <= code <= 0x30F6:  # ァ〜ヶ（ヴを含む）
            chars.append(chr(code - 0x60))
        elif ch == "・":
            continue
        else:
            chars.append(ch)
    return "".join(chars)


def expand_reading_variants(reading: str) -> set[str]:
    """表記ゆれしやすい読み（ヴ/ぶ、ヴィ/び等）を自動展開する。"""
    variants = {reading}
    b_form = (
        reading.replace("ゔぁ", "ば")
        .replace("ゔぃ", "び")
        .replace("ゔぇ", "べ")
        .replace("ゔぉ", "ぼ")
        .replace("ゔ", "ぶ")
    )
    variants.add(b_form)
    return variants


def extract_readings(full_name: str) -> set[str]:
    """正式名称からベースとなるキャラ名の読み候補を抽出する。"""
    normalized = full_name.strip()
    if not normalized:
        return set()
    tail = re.split(r"[\s　の]+", normalized)[-1]
    match = TRAILING_KATAKANA_RE.search(tail)
    if not match:
        return set()
    base_reading = katakana_to_hiragana(match.group(1))
    if not base_reading:
        return set()
    return expand_reading_variants(base_reading)


def parse_hero_names(payload: object) -> list[str]:
    """取得JSONから日本語の正式キャラ名一覧を抽出する。"""
    items: list[object] = []
    if isinstance(payload, dict):
        if isinstance(payload.get("ja"), list):
            items = payload["ja"]
        else:
            items = list(payload.values())
    elif isinstance(payload, list):
        items = payload

    names: set[str] = set()
    for item in items:
        if isinstance(item, dict):
            name = item.get("name") or item.get("name_ja")
            if isinstance(name, str) and name.strip():
                names.add(name.strip())
        elif isinstance(item, str) and item.strip():
            names.add(item.strip())
    return sorted(names)


def fetch_character_names(url: str) -> list[str]:
    """外部JSONから日本語の正式キャラ名一覧を取得する。"""
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "epic7-mozkey-dict/1.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    return parse_hero_names(payload)


def load_overrides(path: Path) -> list[tuple[str, str]]:
    """手動マッピング（例外キャラ・最新キャラ・略称）を読み込む。"""
    if not path.exists():
        return []
    pairs: list[tuple[str, str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        parts = stripped.split("\t")
        if len(parts) >= 2:
            reading = parts[0].strip()
            surface = parts[1].strip()
            if reading and surface:
                pairs.append((reading, surface))
    return pairs


def build_tsv(names: list[str], overrides: list[tuple[str, str]]) -> str:
    """読み -> 候補リストを構築し、Mozkey 1.2.0 準拠の2列TSVを返す。"""
    buckets: dict[str, list[str]] = defaultdict(list)

    def add_entry(reading: str, surface: str) -> None:
        if not reading or not surface:
            return
        if surface not in buckets[reading] and len(buckets[reading]) < MAX_CANDIDATES_PER_READING:
            buckets[reading].append(surface)

    # 短い名称（通常版）が先頭に来るよう文字数昇順で登録
    for name in sorted(names, key=lambda s: (len(s), s)):
        for reading in sorted(extract_readings(name)):
            add_entry(reading, name)

    # 手動定義をマージ（読みの表記ゆれ展開も適用）
    for reading, surface in overrides:
        for variant in sorted(expand_reading_variants(reading)):
            add_entry(variant, surface)

    lines: list[str] = []
    for reading in sorted(buckets.keys()):
        for surface in buckets[reading]:
            lines.append(f"{reading}\t{surface}")
    return "\n".join(lines) + ("\n" if lines else "")


def validate_tsv_content(tsv_content: str) -> int:
    """Mozkey 1.2.0 外部辞書フォーマットに適合するか検証し、行数を返す。"""
    lines = tsv_content.splitlines()
    if not lines:
        raise ValueError("Generated TSV is empty")

    counts: dict[str, int] = defaultdict(int)
    for idx, line in enumerate(lines, 1):
        cols = line.split("\t")
        if len(cols) != 2 or not cols[0] or not cols[1]:
            raise ValueError(f"Invalid TSV format at line {idx}: {line!r}")
        counts[cols[0]] += 1
        if counts[cols[0]] > MAX_CANDIDATES_PER_READING:
            raise ValueError(
                f"Reading {cols[0]!r} exceeds {MAX_CANDIDATES_PER_READING} candidates"
            )
    return len(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate Mozkey 1.2.0 external dictionary TSV for Epic Seven."
    )
    parser.add_argument("--source-url", default=DEFAULT_SOURCE_URL)
    parser.add_argument("--overrides", type=Path, default=DEFAULT_OVERRIDES_PATH)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    args = parser.parse_args()

    names = fetch_character_names(args.source_url)
    overrides = load_overrides(args.overrides)
    tsv_content = build_tsv(names, overrides)
    entry_count = validate_tsv_content(tsv_content)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(tsv_content, encoding="utf-8", newline="\n")
    print(f"Generated {args.output} ({entry_count} entries from {len(names)} heroes)")


if __name__ == "__main__":
    main()

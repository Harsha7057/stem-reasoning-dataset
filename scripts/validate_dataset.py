#!/usr/bin/env python3
"""Validate JSONL schema, uniqueness, length statistics, and anomalies for stem-reasoning-dataset."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
from typing import Any

REQUIRED_KEYS = (
    "id",
    "domain",
    "difficulty",
    "instruction",
    "input",
    "given_and_assumptions",
    "step_by_step",
    "final_answer",
    "sanity_check",
)

EXPECTED_DOMAINS = (
    "physics",
    "applied_math",
    "chemistry_materials",
    "computational_science",
)

EXPECTED_DIFFICULTIES = (
    "foundational",
    "intermediate",
    "challenging",
)

MIN_LENGTH_THRESHOLDS = {
    "id": 4,
    "instruction": 25,
    "input": 8,
    "given_and_assumptions": 25,
    "step_by_step": 100,
    "final_answer": 4,
    "sanity_check": 25,
}

PLACEHOLDER_MARKERS = ("TODO", "TBD", "FIXME", "PLACEHOLDER")


def default_dataset_path() -> Path:
    """Return the default path to data/train.jsonl relative to the repository root."""
    return Path(__file__).resolve().parent.parent / "data" / "train.jsonl"


def normalize_text(text: str) -> str:
    """Normalize whitespace and casing for near-duplicate instruction detection."""
    return " ".join(text.strip().lower().split())


def validate_record(
    record: Any,
    line_num: int,
    seen_ids: dict[str, int],
    seen_instructions: dict[str, int],
    seen_norm_instructions: dict[str, int],
) -> tuple[list[str], list[str]]:
    """Validate a single parsed JSON object and return (errors, anomalies)."""
    errors: list[str] = []
    anomalies: list[str] = []

    if not isinstance(record, dict):
        errors.append(f"Line {line_num}: expected JSON object, got {type(record).__name__}")
        return errors, anomalies

    missing = [k for k in REQUIRED_KEYS if k not in record]
    extra = [k for k in record if k not in REQUIRED_KEYS]
    if missing:
        errors.append(f"Line {line_num}: missing required keys: {', '.join(missing)}")
    if extra:
        anomalies.append(f"Line {line_num}: unexpected extra keys: {', '.join(extra)}")

    for key in REQUIRED_KEYS:
        if key not in record:
            continue
        val = record[key]
        if not isinstance(val, str):
            errors.append(
                f"Line {line_num}: field '{key}' must be str, got {type(val).__name__}"
            )
            continue
        stripped = val.strip()
        if not stripped:
            errors.append(f"Line {line_num}: field '{key}' is empty or whitespace-only")
            continue

        min_len = MIN_LENGTH_THRESHOLDS.get(key)
        if min_len is not None and len(stripped) < min_len:
            anomalies.append(
                f"Line {line_num} ({record.get('id', '?')}): unusually short '{key}' "
                f"({len(stripped)} chars < {min_len})"
            )

        upper_val = stripped.upper()
        for marker in PLACEHOLDER_MARKERS:
            if marker in upper_val.split():
                anomalies.append(
                    f"Line {line_num} ({record.get('id', '?')}): placeholder token '{marker}' in '{key}'"
                )

    rec_id = record.get("id")
    if isinstance(rec_id, str) and rec_id.strip():
        if rec_id in seen_ids:
            errors.append(
                f"Line {line_num}: duplicate id '{rec_id}' (first seen on line {seen_ids[rec_id]})"
            )
        else:
            seen_ids[rec_id] = line_num

    instruction = record.get("instruction")
    if isinstance(instruction, str) and instruction.strip():
        if instruction in seen_instructions:
            errors.append(
                f"Line {line_num}: duplicate instruction (first seen on line {seen_instructions[instruction]})"
            )
        else:
            seen_instructions[instruction] = line_num
            norm_inst = normalize_text(instruction)
            if norm_inst in seen_norm_instructions:
                anomalies.append(
                    f"Line {line_num} ({record.get('id', '?')}): normalized instruction matches "
                    f"line {seen_norm_instructions[norm_inst]}"
                )
            else:
                seen_norm_instructions[norm_inst] = line_num

    domain = record.get("domain")
    if isinstance(domain, str) and domain not in EXPECTED_DOMAINS:
        anomalies.append(
            f"Line {line_num} ({record.get('id', '?')}): unexpected domain '{domain}'"
        )

    difficulty = record.get("difficulty")
    if isinstance(difficulty, str) and difficulty not in EXPECTED_DIFFICULTIES:
        anomalies.append(
            f"Line {line_num} ({record.get('id', '?')}): unexpected difficulty '{difficulty}'"
        )

    return errors, anomalies


def validate_file(path: Path) -> int:
    """Read and validate a JSONL dataset file, print summary report, and return exit code."""
    if not path.is_file():
        print(f"ERROR: Dataset file not found: {path}", file=sys.stderr)
        return 1

    total_rows = 0
    errors: list[str] = []
    anomalies: list[str] = []
    seen_ids: dict[str, int] = {}
    seen_instructions: dict[str, int] = {}
    seen_norm_instructions: dict[str, int] = {}

    domain_counts: Counter[str] = Counter()
    difficulty_counts: Counter[str] = Counter()
    matrix_counts: dict[str, Counter[str]] = defaultdict(Counter)
    field_lengths: dict[str, list[int]] = {k: [] for k in REQUIRED_KEYS}
    line_lengths: list[int] = []

    with path.open("r", encoding="utf-8") as fh:
        for line_num, raw_line in enumerate(fh, start=1):
            stripped_line = raw_line.rstrip("\r\n")
            if not stripped_line.strip():
                errors.append(f"Line {line_num}: blank line encountered")
                continue

            total_rows += 1
            line_lengths.append(len(stripped_line))

            try:
                record = json.loads(stripped_line)
            except json.JSONDecodeError as exc:
                errors.append(f"Line {line_num}: invalid JSON ({exc.msg} at col {exc.colno})")
                continue

            rec_errors, rec_anomalies = validate_record(
                record,
                line_num,
                seen_ids,
                seen_instructions,
                seen_norm_instructions,
            )
            errors.extend(rec_errors)
            anomalies.extend(rec_anomalies)

            if isinstance(record, dict):
                dom = record.get("domain")
                diff = record.get("difficulty")
                if isinstance(dom, str):
                    domain_counts[dom] += 1
                if isinstance(diff, str):
                    difficulty_counts[diff] += 1
                if isinstance(dom, str) and isinstance(diff, str):
                    matrix_counts[dom][diff] += 1
                for key in REQUIRED_KEYS:
                    val = record.get(key)
                    if isinstance(val, str):
                        field_lengths[key].append(len(val))

    print(f"=== Dataset Validation Report: {path} ===")
    print(f"Total rows parsed: {total_rows}")
    print(f"Unique IDs:        {len(seen_ids)}")
    print(f"Unique prompts:    {len(seen_instructions)}")
    print()

    print("Counts by domain:")
    for dom in sorted(set(EXPECTED_DOMAINS) | set(domain_counts.keys())):
        print(f"  - {dom:22s}: {domain_counts[dom]}")
    print()

    print("Counts by difficulty:")
    for diff in sorted(
        set(EXPECTED_DIFFICULTIES) | set(difficulty_counts.keys()),
        key=lambda x: EXPECTED_DIFFICULTIES.index(x) if x in EXPECTED_DIFFICULTIES else 99,
    ):
        print(f"  - {diff:22s}: {difficulty_counts[diff]}")
    print()

    print("Domain x Difficulty breakdown:")
    header = f"  {'domain':22s} | {'foundational':>12s} | {'intermediate':>12s} | {'challenging':>11s} | {'total':>5s}"
    print(header)
    print("  " + "-" * (len(header) - 2))
    for dom in sorted(set(EXPECTED_DOMAINS) | set(matrix_counts.keys())):
        f_cnt = matrix_counts[dom]["foundational"]
        i_cnt = matrix_counts[dom]["intermediate"]
        c_cnt = matrix_counts[dom]["challenging"]
        tot = domain_counts[dom]
        print(f"  {dom:22s} | {f_cnt:12d} | {i_cnt:12d} | {c_cnt:11d} | {tot:5d}")
    print()

    print("Character length statistics (min / avg / max):")
    for key in REQUIRED_KEYS:
        lengths = field_lengths[key]
        if lengths:
            print(
                f"  - {key:22s}: min={min(lengths):4d}, "
                f"avg={sum(lengths) / len(lengths):6.1f}, max={max(lengths):4d}"
            )
    if line_lengths:
        print(
            f"  - {'raw_json_line':22s}: min={min(line_lengths):4d}, "
            f"avg={sum(line_lengths) / len(line_lengths):6.1f}, max={max(line_lengths):4d}"
        )
    print()

    print(f"Potential anomalies ({len(anomalies)}):")
    if anomalies:
        for item in anomalies:
            print(f"  [WARN] {item}")
    else:
        print("  None")
    print()

    print(f"Validation errors ({len(errors)}):")
    if errors:
        for err in errors:
            print(f"  [ERROR] {err}")
        return 1

    print("  None — dataset passed all schema, uniqueness, and formatting checks.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate STEM reasoning JSONL dataset files."
    )
    parser.add_argument(
        "path",
        nargs="?",
        type=Path,
        default=default_dataset_path(),
        help="Path to JSONL file (default: data/train.jsonl)",
    )
    args = parser.parse_args(argv)
    return validate_file(args.path)


if __name__ == "__main__":
    raise SystemExit(main())

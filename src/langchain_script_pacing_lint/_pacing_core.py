"""Deterministic offline helpers for narration timing, storyboard pacing, and captions."""

from __future__ import annotations

import math
import re
from typing import Any

DEFAULT_NARRATION_WPM: float = 150.0
MAX_SCRIPT_WORDS: int = 5000
MAX_LONGFORM_SECONDS: float = 1800.0
MIN_CAPTION_CHARS: int = 12


def _validate_positive(name: str, value: float) -> float:
    v = float(value)
    if not math.isfinite(v) or v <= 0.0:
        raise ValueError(f"{name} must be a positive finite number, got {value}.")
    return v


def count_words(text: str) -> int:
    """Count whitespace-delimited words in a narration script."""
    if not isinstance(text, str):
        raise ValueError("script_text must be a string.")
    return len(text.split())


def format_srt_timestamp(ms: int) -> str:
    """Format milliseconds as an SRT timestamp (HH:MM:SS,mmm)."""
    if ms < 0:
        raise ValueError(f"Timestamp milliseconds must be non-negative, got {ms}.")
    millis = ms % 1000
    total_secs = ms // 1000
    secs = total_secs % 60
    mins = (total_secs // 60) % 60
    hours = total_secs // 3600
    return f"{hours:02d}:{mins:02d}:{secs:02d},{millis:03d}"


def format_vtt_timestamp(ms: int) -> str:
    """Format milliseconds as a WebVTT timestamp (HH:MM:SS.mmm)."""
    if ms < 0:
        raise ValueError(f"Timestamp milliseconds must be non-negative, got {ms}.")
    millis = ms % 1000
    total_secs = ms // 1000
    secs = total_secs % 60
    mins = (total_secs // 60) % 60
    hours = total_secs // 3600
    return f"{hours:02d}:{mins:02d}:{secs:02d}.{millis:03d}"


def estimate_narration_seconds(text: str, wpm: float = DEFAULT_NARRATION_WPM) -> float:
    """Estimate spoken narration duration in seconds at wpm words per minute."""
    speed = _validate_positive("wpm", wpm)
    words = count_words(text)
    return (words / speed) * 60.0


def estimate_script_duration(
    script_text: str,
    wpm: float = DEFAULT_NARRATION_WPM,
    max_words: int = MAX_SCRIPT_WORDS,
    max_runtime_seconds: float = MAX_LONGFORM_SECONDS,
) -> dict[str, Any]:
    """Validate script length and estimate spoken runtime with pacing diagnostics."""
    speed = _validate_positive("wpm", wpm)
    max_rt = _validate_positive("max_runtime_seconds", max_runtime_seconds)
    if max_words <= 0:
        raise ValueError(f"max_words must be positive, got {max_words}.")

    words = count_words(script_text)
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", script_text.strip()) if p.strip()]
    sentences = [s.strip() for s in re.split(r"[.!?]+", script_text.strip()) if s.strip()]
    est_seconds = round((words / speed) * 60.0, 2)
    est_ms = int(round(est_seconds * 1000.0))

    errors: list[str] = []
    warnings: list[str] = []

    if words == 0:
        errors.append("Script is empty; provide spoken narration text.")
    exceeds_word_limit = words > max_words
    if exceeds_word_limit:
        errors.append(
            f"Word count ({words}) exceeds configured script limit ({max_words} words)."
        )

    exceeds_max_runtime = est_seconds > max_rt
    if exceeds_max_runtime:
        errors.append(
            f"Estimated duration ({est_seconds}s) exceeds max runtime ({max_rt}s)."
        )

    if speed < 110.0:
        warnings.append(f"Narration speed ({speed} WPM) is unusually slow for spoken delivery.")
    elif speed > 195.0:
        warnings.append(f"Narration speed ({speed} WPM) is fast; verify subtitle reading speed.")

    avg_words_per_sentence = round(words / len(sentences), 2) if sentences else 0.0
    if sentences and avg_words_per_sentence > 28.0:
        warnings.append(
            f"Average sentence length is {avg_words_per_sentence} words; shorter clauses improve narration rhythm."
        )

    status = "reject" if errors else ("warn" if warnings else "pass")

    return {
        "status": status,
        "word_count": words,
        "sentence_count": len(sentences),
        "paragraph_count": len(paragraphs),
        "average_words_per_sentence": avg_words_per_sentence,
        "wpm": speed,
        "estimated_seconds": est_seconds,
        "estimated_minutes": round(est_seconds / 60.0, 2),
        "formatted_duration_srt": format_srt_timestamp(est_ms),
        "formatted_duration_vtt": format_vtt_timestamp(est_ms),
        "exceeds_word_limit": exceeds_word_limit,
        "exceeds_max_runtime": exceeds_max_runtime,
        "errors": errors,
        "warnings": warnings,
    }


def plan_shot_timings(
    script_text: str,
    wpm: float = DEFAULT_NARRATION_WPM,
    target_shot_seconds: float = 5.0,
) -> list[dict[str, Any]]:
    """Split a script into timed storyboard shot beats targeting target_shot_seconds."""
    speed = _validate_positive("wpm", wpm)
    target = _validate_positive("target_shot_seconds", target_shot_seconds)
    words = script_text.split()
    if not words:
        return []

    words_per_shot = max(1, int(round((speed / 60.0) * target)))
    ms_per_word = 60_000.0 / speed
    beats: list[dict[str, Any]] = []
    cursor_ms = 0

    for idx in range(0, len(words), words_per_shot):
        chunk = words[idx : idx + words_per_shot]
        dur_ms = max(500, int(round(len(chunk) * ms_per_word)))
        end_ms = cursor_ms + dur_ms
        beats.append(
            {
                "index": len(beats) + 1,
                "start_ms": cursor_ms,
                "end_ms": end_ms,
                "duration_ms": dur_ms,
                "duration_seconds": round(dur_ms / 1000.0, 2),
                "start_srt": format_srt_timestamp(cursor_ms),
                "end_srt": format_srt_timestamp(end_ms),
                "start_vtt": format_vtt_timestamp(cursor_ms),
                "end_vtt": format_vtt_timestamp(end_ms),
                "word_count": len(chunk),
                "text": " ".join(chunk),
            }
        )
        cursor_ms = end_ms
    return beats


def audit_storyboard_pacing(
    script_text: str,
    wpm: float = DEFAULT_NARRATION_WPM,
    target_shot_seconds: float = 5.0,
    min_shot_seconds: float = 2.0,
    max_shot_seconds: float = 10.0,
    max_runtime_seconds: float = MAX_LONGFORM_SECONDS,
    max_words: int = MAX_SCRIPT_WORDS,
) -> dict[str, Any]:
    """Plan timed storyboard beats and audit cut durations against pacing guardrails."""
    min_s = _validate_positive("min_shot_seconds", min_shot_seconds)
    max_s = _validate_positive("max_shot_seconds", max_shot_seconds)
    if min_s > max_s:
        raise ValueError("min_shot_seconds must be <= max_shot_seconds.")
    max_rt = _validate_positive("max_runtime_seconds", max_runtime_seconds)

    words = count_words(script_text)
    beats = plan_shot_timings(script_text, wpm=wpm, target_shot_seconds=target_shot_seconds)

    if not beats:
        return {
            "status": "reject",
            "word_count": 0,
            "total_seconds": 0.0,
            "shot_count": 0,
            "average_shot_seconds": 0.0,
            "too_short_shots": 0,
            "too_long_shots": 0,
            "exceeds_word_limit": False,
            "exceeds_max_runtime": False,
            "errors": ["Script is empty; no storyboard shots could be planned."],
            "warnings": [],
            "shots": [],
        }

    total_ms = sum(b["duration_ms"] for b in beats)
    total_seconds = round(total_ms / 1000.0, 2)
    too_short = sum(1 for b in beats if (b["duration_ms"] / 1000.0) < min_s)
    too_long = sum(1 for b in beats if (b["duration_ms"] / 1000.0) > max_s)
    exceeds_word_limit = words > max_words
    exceeds_max_runtime = total_seconds > max_rt

    errors: list[str] = []
    warnings: list[str] = []

    if exceeds_word_limit:
        errors.append(f"Word count ({words}) exceeds {max_words}-word script limit.")
    if exceeds_max_runtime:
        errors.append(f"Total storyboard runtime ({total_seconds}s) exceeds {max_rt}s ceiling.")
    if too_short > 0:
        warnings.append(
            f"{too_short} shot beat(s) are shorter than {min_s}s; consider merging trailing fragments."
        )
    if too_long > 0:
        warnings.append(
            f"{too_long} shot beat(s) exceed {max_s}s; consider splitting long narration stretches."
        )

    status = "reject" if errors else ("warn" if warnings else "pass")

    return {
        "status": status,
        "word_count": words,
        "total_seconds": total_seconds,
        "shot_count": len(beats),
        "average_shot_seconds": round(total_seconds / len(beats), 2),
        "too_short_shots": too_short,
        "too_long_shots": too_long,
        "exceeds_word_limit": exceeds_word_limit,
        "exceeds_max_runtime": exceeds_max_runtime,
        "errors": errors,
        "warnings": warnings,
        "shots": beats,
    }


def chunk_captions(text: str, max_chars: int = 42) -> list[str]:
    """Wrap narration text into readable subtitle lines capped at max_chars per cue."""
    if not isinstance(text, str):
        raise ValueError("script_text must be a string.")
    cap = max(MIN_CAPTION_CHARS, int(max_chars))
    chunks: list[str] = []
    current = ""
    for word in text.split():
        if not current:
            current = word
        elif len(current) + 1 + len(word) <= cap:
            current = f"{current} {word}"
        else:
            chunks.append(current)
            current = word
    if current:
        chunks.append(current)
    return chunks


def build_caption_cues(
    script_text: str,
    max_chars: int = 42,
    wpm: float = DEFAULT_NARRATION_WPM,
    subtitle_format: str = "srt",
) -> dict[str, Any]:
    """Chunk narration text into readable timed SRT or WebVTT caption cues."""
    fmt = str(subtitle_format or "srt").strip().lower()
    if fmt not in ("srt", "vtt"):
        raise ValueError(f"subtitle_format must be 'srt' or 'vtt', got {subtitle_format!r}.")
    speed = _validate_positive("wpm", wpm)
    cap = max(MIN_CAPTION_CHARS, int(max_chars))

    lines = chunk_captions(script_text, max_chars=cap)
    ms_per_word = 60_000.0 / speed
    cues: list[dict[str, Any]] = []
    cursor_ms = 0

    for idx, line in enumerate(lines, start=1):
        word_cnt = max(1, len(line.split()))
        dur_ms = max(600, int(round(word_cnt * ms_per_word)))
        end_ms = cursor_ms + dur_ms
        cues.append(
            {
                "index": idx,
                "start_ms": cursor_ms,
                "end_ms": end_ms,
                "start_srt": format_srt_timestamp(cursor_ms),
                "end_srt": format_srt_timestamp(end_ms),
                "start_vtt": format_vtt_timestamp(cursor_ms),
                "end_vtt": format_vtt_timestamp(end_ms),
                "char_count": len(line),
                "text": line,
            }
        )
        cursor_ms = end_ms

    if fmt == "vtt":
        blocks = ["WEBVTT", ""]
        for cue in cues:
            blocks.append(f"{cue['start_vtt']} --> {cue['end_vtt']}")
            blocks.append(cue["text"])
            blocks.append("")
        rendered = "\n".join(blocks).strip() + ("\n" if cues else "")
    else:
        blocks = []
        for cue in cues:
            blocks.append(str(cue["index"]))
            blocks.append(f"{cue['start_srt']} --> {cue['end_srt']}")
            blocks.append(cue["text"])
            blocks.append("")
        rendered = "\n".join(blocks).strip() + ("\n" if cues else "")

    return {
        "format": fmt,
        "max_chars": cap,
        "cue_count": len(cues),
        "total_seconds": round(cursor_ms / 1000.0, 2),
        "max_line_chars": max((c["char_count"] for c in cues), default=0),
        "cues": cues,
        "rendered": rendered,
    }

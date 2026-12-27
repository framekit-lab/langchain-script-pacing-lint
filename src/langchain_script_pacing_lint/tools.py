"""LangChain tools for offline narration duration, storyboard pacing, and SRT/VTT cue chunking."""

from __future__ import annotations

import json
from typing import Any, Literal, Type

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from ._pacing_core import (
    DEFAULT_NARRATION_WPM,
    MAX_LONGFORM_SECONDS,
    MAX_SCRIPT_WORDS,
    audit_storyboard_pacing,
    build_caption_cues,
    estimate_script_duration,
)


class _EstimateScriptDurationInput(BaseModel):
    script_text: str = Field(
        description="Plain-text spoken narration script to count and time."
    )
    wpm: float = Field(
        default=DEFAULT_NARRATION_WPM,
        description="Positive words-per-minute narration speed (default 150.0).",
    )
    max_words: int = Field(
        default=MAX_SCRIPT_WORDS,
        description="Upper word-count guardrail (default 5000).",
    )
    max_runtime_seconds: float = Field(
        default=MAX_LONGFORM_SECONDS,
        description="Maximum allowed runtime in seconds (default 1800.0 for 30 minutes).",
    )


class _AuditStoryboardPacingInput(BaseModel):
    script_text: str = Field(
        description="Plain-text spoken narration script to partition into timed storyboard beats."
    )
    wpm: float = Field(
        default=DEFAULT_NARRATION_WPM,
        description="Positive words-per-minute narration rate (default 150.0).",
    )
    target_shot_seconds: float = Field(
        default=5.0,
        description="Target duration per storyboard shot beat in seconds (default 5.0).",
    )
    min_shot_seconds: float = Field(
        default=2.0,
        description="Minimum acceptable shot beat duration before flagging as too short (default 2.0).",
    )
    max_shot_seconds: float = Field(
        default=10.0,
        description="Maximum acceptable shot beat duration before flagging as too long (default 10.0).",
    )
    max_runtime_seconds: float = Field(
        default=MAX_LONGFORM_SECONDS,
        description="Maximum allowed total runtime in seconds (default 1800.0).",
    )
    max_words: int = Field(
        default=MAX_SCRIPT_WORDS,
        description="Maximum allowed word count (default 5000).",
    )


class _ChunkSubtitleCuesInput(BaseModel):
    script_text: str = Field(
        description="Plain-text narration script to segment into readable subtitle lines."
    )
    max_chars: int = Field(
        default=42,
        description="Maximum characters per caption line (enforced minimum 12, default 42).",
    )
    wpm: float = Field(
        default=DEFAULT_NARRATION_WPM,
        description="Positive words-per-minute narration speed used for cue timing (default 150.0).",
    )
    subtitle_format: Literal["srt", "vtt"] = Field(
        default="srt",
        description="Output subtitle format: 'srt' or 'vtt' (default 'srt').",
    )


class EstimateScriptDurationTool(BaseTool):
    """Count words, estimate spoken runtime, and validate long-form script limits offline."""

    name: str = "estimate_script_duration"
    description: str = (
        "Count words, sentences, and paragraphs in a plain-text narration script, estimate spoken "
        "duration at a target WPM rate with SRT/VTT formatted totals, and check configurable "
        "word-count (default 5000 words) and runtime (default 1800s) guardrails offline."
    )
    args_schema: Type[BaseModel] = _EstimateScriptDurationInput

    def _run(
        self,
        script_text: str,
        wpm: float = DEFAULT_NARRATION_WPM,
        max_words: int = MAX_SCRIPT_WORDS,
        max_runtime_seconds: float = MAX_LONGFORM_SECONDS,
        **_: Any,
    ) -> str:
        report = estimate_script_duration(
            script_text=script_text,
            wpm=wpm,
            max_words=max_words,
            max_runtime_seconds=max_runtime_seconds,
        )
        return json.dumps(report, indent=2)


class AuditStoryboardPacingTool(BaseTool):
    """Partition a narration script into timed storyboard shot beats and audit pacing guardrails."""

    name: str = "audit_storyboard_pacing"
    description: str = (
        "Split a narration script into deterministic timed storyboard shot beats targeting "
        "target_shot_seconds and audit shot count, average cut length, too-short cuts, "
        "too-long cuts, and overall word/runtime limits offline."
    )
    args_schema: Type[BaseModel] = _AuditStoryboardPacingInput

    def _run(
        self,
        script_text: str,
        wpm: float = DEFAULT_NARRATION_WPM,
        target_shot_seconds: float = 5.0,
        min_shot_seconds: float = 2.0,
        max_shot_seconds: float = 10.0,
        max_runtime_seconds: float = MAX_LONGFORM_SECONDS,
        max_words: int = MAX_SCRIPT_WORDS,
        **_: Any,
    ) -> str:
        report = audit_storyboard_pacing(
            script_text=script_text,
            wpm=wpm,
            target_shot_seconds=target_shot_seconds,
            min_shot_seconds=min_shot_seconds,
            max_shot_seconds=max_shot_seconds,
            max_runtime_seconds=max_runtime_seconds,
            max_words=max_words,
        )
        return json.dumps(report, indent=2)


class ChunkSubtitleCuesTool(BaseTool):
    """Wrap narration text into readable timed SRT or WebVTT caption cues offline."""

    name: str = "chunk_subtitle_cues"
    description: str = (
        "Wrap a narration script into readable subtitle lines capped at max_chars (default 42, "
        "minimum 12) and emit deterministic timed SRT or WebVTT caption cues offline."
    )
    args_schema: Type[BaseModel] = _ChunkSubtitleCuesInput

    def _run(
        self,
        script_text: str,
        max_chars: int = 42,
        wpm: float = DEFAULT_NARRATION_WPM,
        subtitle_format: str = "srt",
        **_: Any,
    ) -> str:
        report = build_caption_cues(
            script_text=script_text,
            max_chars=max_chars,
            wpm=wpm,
            subtitle_format=subtitle_format,
        )
        return json.dumps(report, indent=2)

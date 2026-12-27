import json
import pytest

from langchain_script_pacing_lint import (
    AuditStoryboardPacingTool,
    ChunkSubtitleCuesTool,
    EstimateScriptDurationTool,
    ScriptPacingLintToolkit,
)
from langchain_script_pacing_lint._pacing_core import (
    MAX_LONGFORM_SECONDS,
    count_words,
    format_srt_timestamp,
    format_vtt_timestamp,
)


def test_toolkit_exposes_three_tools() -> None:
    tools = {tool.name: tool for tool in ScriptPacingLintToolkit().get_tools()}
    assert set(tools) == {
        "estimate_script_duration",
        "audit_storyboard_pacing",
        "chunk_subtitle_cues",
    }
    assert isinstance(tools["estimate_script_duration"], EstimateScriptDurationTool)
    assert isinstance(tools["audit_storyboard_pacing"], AuditStoryboardPacingTool)
    assert isinstance(tools["chunk_subtitle_cues"], ChunkSubtitleCuesTool)


def test_estimate_script_duration_pass_warn_and_reject() -> None:
    tool = EstimateScriptDurationTool()

    sample = "One two three four five six seven eight nine ten."
    assert count_words(sample) == 10
    ok = json.loads(tool.invoke({"script_text": sample, "wpm": 120.0}))
    assert ok["status"] == "pass"
    assert ok["word_count"] == 10
    assert ok["estimated_seconds"] == 5.0
    assert ok["formatted_duration_srt"] == "00:00:05,000"
    assert ok["formatted_duration_vtt"] == "00:00:05.000"
    assert ok["exceeds_word_limit"] is False
    assert ok["exceeds_max_runtime"] is False

    slow = json.loads(tool.invoke({"script_text": sample, "wpm": 95.0}))
    assert slow["status"] == "warn"
    assert any("slow" in w for w in slow["warnings"])

    empty = json.loads(tool.invoke({"script_text": "   "}))
    assert empty["status"] == "reject"
    assert len(empty["errors"]) >= 1

    over_words = "word " * 5001
    over = json.loads(
        tool.invoke(
            {
                "script_text": over_words,
                "wpm": 150.0,
                "max_words": 5000,
                "max_runtime_seconds": MAX_LONGFORM_SECONDS,
            }
        )
    )
    assert over["status"] == "reject"
    assert over["exceeds_word_limit"] is True
    assert over["exceeds_max_runtime"] is True


def test_audit_storyboard_pacing_pass_warn_and_reject() -> None:
    tool = AuditStoryboardPacingTool()

    even_script = "word " * 30
    ok = json.loads(
        tool.invoke(
            {
                "script_text": even_script,
                "wpm": 150.0,
                "target_shot_seconds": 4.0,
                "min_shot_seconds": 2.0,
                "max_shot_seconds": 8.0,
            }
        )
    )
    assert ok["status"] == "pass"
    assert ok["shot_count"] == 3
    assert ok["too_short_shots"] == 0
    assert ok["too_long_shots"] == 0

    short_tail = "word " * 22
    warn = json.loads(
        tool.invoke(
            {
                "script_text": short_tail,
                "wpm": 150.0,
                "target_shot_seconds": 4.0,
                "min_shot_seconds": 2.0,
                "max_shot_seconds": 8.0,
            }
        )
    )
    assert warn["status"] == "warn"
    assert warn["too_short_shots"] == 1

    empty = json.loads(tool.invoke({"script_text": "  "}))
    assert empty["status"] == "reject"
    assert empty["shot_count"] == 0


def test_chunk_subtitle_cues_srt_and_vtt() -> None:
    tool = ChunkSubtitleCuesTool()
    text = "Long form documentary narration needs clean readable subtitle lines for viewers."

    srt = json.loads(
        tool.invoke(
            {
                "script_text": text,
                "max_chars": 32,
                "wpm": 150.0,
                "subtitle_format": "srt",
            }
        )
    )
    assert srt["format"] == "srt"
    assert srt["cue_count"] == len(srt["cues"])
    assert srt["max_line_chars"] <= 32
    assert "-->" in srt["rendered"]
    assert "," in srt["cues"][0]["end_srt"]

    vtt = json.loads(
        tool.invoke(
            {
                "script_text": text,
                "max_chars": 32,
                "wpm": 150.0,
                "subtitle_format": "vtt",
            }
        )
    )
    assert vtt["format"] == "vtt"
    assert vtt["rendered"].startswith("WEBVTT")
    assert format_srt_timestamp(3_661_042) == "01:01:01,042"
    assert format_vtt_timestamp(3_661_042) == "01:01:01.042"


def test_invalid_parameters_raise_errors() -> None:
    with pytest.raises(ValueError):
        EstimateScriptDurationTool().invoke({"script_text": "hello world", "wpm": 0})
    with pytest.raises(ValueError):
        AuditStoryboardPacingTool().invoke(
            {"script_text": "hello world", "min_shot_seconds": 12.0, "max_shot_seconds": 4.0}
        )

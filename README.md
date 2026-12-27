# langchain-script-pacing-lint

LangChain tools for offline spoken narration duration estimation, storyboard shot pacing audits, and deterministic `.SRT` / `.VTT` subtitle cue chunking for long-form 16:9 video scripts.

All calculations run locally in pure Python using `langchain-core`, `pydantic`, and the Python standard library — zero GPU, zero external API keys, and zero outbound network calls required.

## Installation

```bash
pip install langchain-script-pacing-lint
```

## Included Tools

| Tool class | Tool `name` | Purpose |
| --- | --- | --- |
| `EstimateScriptDurationTool` | `estimate_script_duration` | Count words, sentences, and paragraphs, estimate spoken runtime at a configurable WPM rate, format `SRT`/`VTT` total duration, and check word-count (default `5,000 words`) and runtime (default `1,800s`) ceilings. |
| `AuditStoryboardPacingTool` | `audit_storyboard_pacing` | Partition a narration script into deterministic timed storyboard shot beats and flag beats shorter than `min_shot_seconds` or longer than `max_shot_seconds`, plus total runtime guardrails. |
| `ChunkSubtitleCuesTool` | `chunk_subtitle_cues` | Wrap narration text into readable subtitle lines capped at `max_chars` (default `42`, minimum `12`) and emit timed `SRT` or `WebVTT` subtitle output. |

## Quickstart

```python
import json
from langchain_script_pacing_lint import ScriptPacingLintToolkit

toolkit = ScriptPacingLintToolkit()
tools = {tool.name: tool for tool in toolkit.get_tools()}

duration = json.loads(
    tools["estimate_script_duration"].invoke(
        {
            "script_text": "Long-form documentary scripts benefit from steady spoken rhythm and clear visual beats.",
            "wpm": 150.0,
        }
    )
)
print(duration["status"], duration["estimated_seconds"], duration["formatted_duration_srt"])

cues = json.loads(
    tools["chunk_subtitle_cues"].invoke(
        {
            "script_text": "Long-form documentary scripts benefit from steady spoken rhythm and clear visual beats.",
            "max_chars": 42,
            "subtitle_format": "vtt",
        }
    )
)
print(cues["rendered"])
```

## LangGraph Example

```python
from langchain_script_pacing_lint import ScriptPacingLintToolkit
from langgraph.prebuilt import ToolNode

toolkit = ScriptPacingLintToolkit()
tools = toolkit.get_tools()
tool_node = ToolNode(tools)

# Bind `tools` to any tool-calling chat model:
# llm_with_tools = llm.bind_tools(tools)
```

## Local Package vs. Hosted Video Pipeline

Use `langchain-script-pacing-lint` locally when you need deterministic spoken duration checks, storyboard beat pacing guardrails, and `.SRT`/`.VTT` subtitle cue wrapping inside Python agents or CI pipelines.

For turning original English scripts (up to 5,000 words) into finished 16:9 1080p MP4 long-form documentaries and explainers across 5 visual presets with `.SRT`/`.VTT` captions and YouTube chapters:

- [LangChain Integration Guide](https://sagacut.com/docs/langchain)
- [SagaCut](https://sagacut.com/)
- [Script-to-Video Workflow](https://sagacut.com/script-to-video-ai)
- [1080p Long-Form Samples](https://sagacut.com/samples)

## License

MIT — Copyright (c) 2026 framekit-lab

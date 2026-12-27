"""Toolkit bundling the three offline script pacing and subtitle chunking tools."""

from __future__ import annotations

from langchain_core.tools import BaseTool, BaseToolkit

from .tools import (
    AuditStoryboardPacingTool,
    ChunkSubtitleCuesTool,
    EstimateScriptDurationTool,
)


class ScriptPacingLintToolkit(BaseToolkit):
    """LangChain toolkit for offline narration duration, storyboard pacing, and caption cues."""

    def get_tools(self) -> list[BaseTool]:
        return [
            EstimateScriptDurationTool(),
            AuditStoryboardPacingTool(),
            ChunkSubtitleCuesTool(),
        ]

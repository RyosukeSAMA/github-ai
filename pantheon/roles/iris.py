"""Iris turns a visual brief into one image using the workspace media service."""
from __future__ import annotations

import re

from pantheon.core.base import Role, Task, TaskResult


def requests_image(text: str) -> bool:
    """Conservative gate for paid automatic routing. Explicit Iris mode also accepts bare briefs."""
    if re.search(r"\b(?:prompts?|critique|review|don't|do not|without|how to|how can|can you explain)\b|提示词|不要|不用|如何|怎么|评价|分析", text, re.I):
        return False
    return bool(re.search(
        r"\b(?:draw|illustrate|paint)\b|\b(?:generate|create|make|render|design)\b.{0,48}"
        r"\b(?:images?|illustrations?|posters?|pictures?|logos?|portraits?|artwork|wallpapers?|banners?)\b"
        r"|(?:画一|绘制|作图|生图|出图|(?:生成|做|设计|创建).{0,16}(?:图|海报|照片|壁纸|头像|插画|封面|logo))",
        text, re.I,
    ))


class Iris(Role):
    name = "iris"
    description = "Generates a finished image from a visual brief (one paid image request)"
    default_provider = "none"

    def run(self, task: Task, context: list[dict] | None = None) -> TaskResult:
        # Hand off structured data, never parse a tool call from user-controlled text.
        return TaskResult(self.name, "", metadata={"image_request": {"prompt": task.content}})

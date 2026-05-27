"""
ToolRegistry — Quản lý danh sách tool mà agent có thể sử dụng.

Hỗ trợ đăng ký, tìm kiếm bằng keyword, liệt kê và xóa tool.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


# ---------------------------------------------------------------------------
# ToolMetadata dataclass
# ---------------------------------------------------------------------------

@dataclass
class ToolMetadata:
    """Metadata mô tả một tool trong registry."""

    name: str
    description: str = ""
    input_schema: dict[str, Any] = field(default_factory=dict)
    output_schema: dict[str, Any] = field(default_factory=dict)
    permissions: list[str] = field(default_factory=list)
    cost_hint: float = 0.0
    latency_hint_ms: int = 0


# ---------------------------------------------------------------------------
# ToolRegistry
# ---------------------------------------------------------------------------

class ToolRegistry:
    """Registry trung tâm lưu trữ và tìm kiếm tool metadata."""

    def __init__(self) -> None:
        self._tools: dict[str, ToolMetadata] = {}

    # -- CRUD -------------------------------------------------------------

    def register(self, tool: ToolMetadata) -> None:
        """Đăng ký (hoặc ghi đè) một tool vào registry."""
        self._tools[tool.name] = tool

    def get(self, name: str) -> ToolMetadata:
        """Lấy metadata của tool theo tên. Raise ``KeyError`` nếu không tồn tại."""
        if name not in self._tools:
            raise KeyError(f"Tool '{name}' không tồn tại trong registry.")
        return self._tools[name]

    def remove(self, name: str) -> None:
        """Xóa tool khỏi registry. Raise ``KeyError`` nếu không tồn tại."""
        if name not in self._tools:
            raise KeyError(f"Tool '{name}' không tồn tại trong registry.")
        del self._tools[name]

    def list_all(self) -> list[ToolMetadata]:
        """Trả về danh sách tất cả tool đã đăng ký."""
        return list(self._tools.values())

    # -- search -----------------------------------------------------------

    def search(self, query: str, top_k: int = 5) -> list[ToolMetadata]:
        """Tìm kiếm tool bằng keyword matching trên ``name`` + ``description``.

        Thuật toán đơn giản: đếm số keyword xuất hiện trong
        ``name`` và ``description`` (case-insensitive), sắp xếp giảm dần.

        Parameters
        ----------
        query:
            Chuỗi tìm kiếm (có thể chứa nhiều từ).
        top_k:
            Số kết quả tối đa trả về.
        """
        keywords = query.lower().split()
        if not keywords:
            return self.list_all()[:top_k]

        scored: list[tuple[int, ToolMetadata]] = []
        for tool in self._tools.values():
            haystack = f"{tool.name} {tool.description}".lower()
            score = sum(1 for kw in keywords if kw in haystack)
            if score > 0:
                scored.append((score, tool))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        return [tool for _, tool in scored[:top_k]]

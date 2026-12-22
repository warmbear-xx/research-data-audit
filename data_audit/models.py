"""核心数据结构：单条问题 + 单份材料的核对结果。"""
from __future__ import annotations

from dataclasses import dataclass, field

LEVEL_ERROR = "error"      # 阻断级：必须修复
LEVEL_WARNING = "warning"  # 提示级：建议修复，不阻断


@dataclass(frozen=True)
class Issue:
    """一条核对问题。level / 字段 / 说明。"""
    level: str
    field_name: str
    message: str

    def as_dict(self) -> dict:
        return {"level": self.level, "field": self.field_name, "message": self.message}


@dataclass
class AuditResult:
    """一份材料的核对结果。"""
    row_id: str
    title: str
    filename: str
    status: str                       # passed / warning / failed
    issues: list[Issue] = field(default_factory=list)

    @property
    def error_count(self) -> int:
        return sum(1 for i in self.issues if i.level == LEVEL_ERROR)

    @property
    def warning_count(self) -> int:
        return sum(1 for i in self.issues if i.level == LEVEL_WARNING)

    @property
    def needs_review(self) -> bool:
        """是否需要人工复核：warning 或 failed 都要看。"""
        return self.status in ("warning", "failed")

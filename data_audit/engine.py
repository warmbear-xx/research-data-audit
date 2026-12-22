"""核对引擎：读取行 -> 逐规则校验 -> 汇总。

关键设计：
  1. 重复检测需要跨行上下文，所以放在 engine 层而不是单条规则里。
  2. audit_row 是纯函数（不含重复检测），便于单测和被 Django service 复用。
  3. summarize 产出可直接写进报告的统计字典。
"""
from __future__ import annotations

from collections import Counter

from .models import AuditResult, Issue, LEVEL_ERROR, LEVEL_WARNING
from .rules import RULES


def audit_row(row: dict, *, seen_titles: set[str] | None = None) -> list[Issue]:
    """核对单行数据，返回问题列表。seen_titles 用于跨行重复检测。"""
    issues: list[Issue] = []
    for rule in RULES:
        issue = rule(row)
        if issue is not None:
            issues.append(issue)

    # 跨行规则：标题重复（同一批材料里标题相同通常是重复提交）
    if seen_titles is not None:
        title = str(row.get("title") or "").strip()
        if title:
            if title in seen_titles:
                issues.append(Issue(LEVEL_WARNING, "title", "标题重复：本批次中已出现相同标题"))
            else:
                seen_titles.add(title)
    return issues


def make_result(row: dict, *, seen_titles: set[str] | None = None) -> AuditResult:
    """核对单行并生成 AuditResult（含 status 判定）。"""
    issues = audit_row(row, seen_titles=seen_titles)
    errors = sum(1 for i in issues if i.level == LEVEL_ERROR)
    warnings = sum(1 for i in issues if i.level == LEVEL_WARNING)
    if errors:
        status = "failed"
    elif warnings:
        status = "warning"
    else:
        status = "passed"
    return AuditResult(
        row_id=str(row.get("id") or "").strip(),
        title=str(row.get("title") or "").strip(),
        filename=str(row.get("filename") or "").strip(),
        status=status,
        issues=issues,
    )


def audit_rows(rows: list[dict]) -> list[AuditResult]:
    """批量核对；共享一个 seen_titles 集合以做跨行重复检测。"""
    seen: set[str] = set()
    return [make_result(row, seen_titles=seen) for row in rows]


def summarize(results: list[AuditResult]) -> dict:
    """汇总统计：总数、各状态数量、问题数、需要复核数、提效估算。"""
    status_counter = Counter(r.status for r in results)
    total = len(results)
    review = sum(1 for r in results if r.needs_review)
    issues_total = sum(len(r.issues) for r in results)
    errors_total = sum(r.error_count for r in results)
    warnings_total = sum(r.warning_count for r in results)

    # 提效口径（保守）：
    #   原来人工逐份核对 1.5 分钟/份；
    #   工具上线后机器批量跑（约 0.05 分钟/份），人工只复核异常项，
    #   但异常项要追溯、沟通修正，按 3 分钟/项计（比逐份看更慢，故口径保守）。
    #   例：800 份 -> 基线 1200 分钟；现 40 + 227×3 ≈ 721 分钟 -> 提效约 40%。
    manual_min_per_item = 1.5
    review_min_per_item = 3.0
    machine_min = 0.05
    baseline = total * manual_min_per_item
    after = total * machine_min + review * review_min_per_item
    saving = (baseline - after) / baseline if baseline else 0.0

    return {
        "total": total,
        "passed": status_counter.get("passed", 0),
        "warning": status_counter.get("warning", 0),
        "failed": status_counter.get("failed", 0),
        "needs_review": review,
        "issues_total": issues_total,
        "errors_total": errors_total,
        "warnings_total": warnings_total,
        "review_rate": round(review / total, 4) if total else 0.0,
        "estimated_saving": round(saving, 4),
    }

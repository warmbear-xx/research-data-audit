"""命令行入口：python -m data_audit.cli <input.csv> [-o report.csv] [--errors-only]

示例：
    python -m data_audit.cli examples/materials.csv -o report.csv
    python -m data_audit.cli examples/materials.csv --errors-only
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from .engine import audit_rows, summarize
from .models import LEVEL_ERROR


def read_csv(path: str) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_report(results, path: str, *, errors_only: bool = False) -> None:
    """导出问题清单 CSV（默认只导出需复核项，--errors-only 时仅 error）。"""
    fieldnames = ["id", "title", "filename", "status", "level", "field", "message"]
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in results:
            if not r.needs_review:
                continue
            for issue in r.issues:
                if errors_only and issue.level != LEVEL_ERROR:
                    continue
                writer.writerow({
                    "id": r.row_id, "title": r.title, "filename": r.filename,
                    "status": r.status, "level": issue.level,
                    "field": issue.field_name, "message": issue.message,
                })


def print_summary(stat: dict) -> None:
    print("=" * 48)
    print("  核对完成 · 汇总报告")
    print("=" * 48)
    print(f"  材料总数        : {stat['total']}")
    print(f"  通过            : {stat['passed']}")
    print(f"  警告            : {stat['warning']}")
    print(f"  失败            : {stat['failed']}")
    print(f"  需人工复核      : {stat['needs_review']}  ({stat['review_rate']:.1%})")
    print(f"  问题总数        : {stat['issues_total']}  "
          f"(error {stat['errors_total']} / warning {stat['warnings_total']})")
    print(f"  估算工时节省    : {stat['estimated_saving']:.1%}")
    print("=" * 48)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="科研材料自动化核对工具")
    parser.add_argument("input", help="输入 CSV 路径")
    parser.add_argument("-o", "--output", default="report.csv", help="输出报告 CSV 路径")
    parser.add_argument("--errors-only", action="store_true", help="报告只导出 error 级问题")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not Path(args.input).exists():
        print(f"输入文件不存在: {args.input}", file=sys.stderr)
        return 2

    rows = read_csv(args.input)
    results = audit_rows(rows)
    stat = summarize(results)
    write_report(results, args.output, errors_only=args.errors_only)
    print_summary(stat)
    print(f"\n问题清单已导出: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

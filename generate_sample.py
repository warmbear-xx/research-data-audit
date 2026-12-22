"""生成演示用材料清单（默认 800 条，复现简历里的 800+ 场景）。

刻意掺入 ~30% 的异常数据，用来演示「异常识别」和人工复核聚焦的效果。
用法：python generate_sample.py 800 -o examples/materials.csv
"""
from __future__ import annotations

import argparse
import csv
import random

CATEGORIES = ["论文", "项目", "数据", "报告", "专利", "其他"]
EXTS = [".pdf", ".docx", ".xlsx", ".csv", ".txt"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("count", nargs="?", type=int, default=800)
    parser.add_argument("-o", "--output", default="examples/materials.csv")
    args = parser.parse_args()

    random.seed(42)  # 可复现
    rows = []
    for i in range(1, args.count + 1):
        row = {
            "id": f"MAT-{i:04d}",
            "title": f"课题组材料-{i:04d}",
            "filename": f"material_{i:04d}{random.choice(EXTS)}",
            "size_bytes": str(random.randint(20_000, 8_000_000)),
            "category": random.choice(CATEGORIES),
            "year": str(random.randint(2018, 2026)),
        }
        # 注入异常：约 30%
        r = random.random()
        if r < 0.06:
            row["title"] = ""                      # 空标题 -> error
        elif r < 0.12:
            row["filename"] = f"m{i:04d}.exe"     # 非法类型 -> error
        elif r < 0.18:
            row["category"] = ""                   # 空分类 -> warning
        elif r < 0.23:
            row["size_bytes"] = "0"                # 空文件 -> error
        elif r < 0.28:
            row["year"] = "1980"                   # 年份异常 -> error
        elif r < 0.30:
            row["filename"] = f"m{i:04d}.pdf"     # 非标准命名 -> 仅影响文件名规则
        rows.append(row)

    with open(args.output, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "title", "filename", "size_bytes", "category", "year"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"已生成 {len(rows)} 条演示数据 -> {args.output}")


if __name__ == "__main__":
    main()

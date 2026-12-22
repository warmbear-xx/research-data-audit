"""规则引擎：每条规则是一个纯函数 (row: dict) -> Issue | None。

新增规则只需写一个函数并注册到 RULES，无需改引擎主流程 —— 这是
「规则可插拔」的设计，也是被追问「规则怎么扩展」时的答案。

口径与 Django 项目的 data_audit.py 保持一致：
  - 标题非空、长度上限
  - 文件类型白名单、大小上限
  - 分类口径（必填 + 合法枚举）
并新增独立工具场景特有的规则：编号格式、年份范围、重复检测。
"""
from __future__ import annotations

import os
from datetime import datetime

from .models import Issue, LEVEL_ERROR, LEVEL_WARNING

ALLOWED_EXTENSIONS = {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".csv", ".txt"}
MAX_FILE_BYTES = 50 * 1024 * 1024  # 50 MB
VALID_CATEGORIES = {"论文", "项目", "数据", "报告", "专利", "其他"}
CURRENT_YEAR = datetime.now().year


def _get(row: dict, key: str, default: str = "") -> str:
    value = row.get(key, default)
    return "" if value is None else str(value).strip()


def rule_title(row: dict) -> Issue | None:
    title = _get(row, "title")
    if not title:
        return Issue(LEVEL_ERROR, "title", "标题不能为空")
    if len(title) > 200:
        return Issue(LEVEL_WARNING, "title", "标题超过 200 字符")
    return None


def rule_filename(row: dict) -> Issue | None:
    filename = _get(row, "filename")
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return Issue(LEVEL_ERROR, "filename", f"不支持的文件类型: {ext or '无扩展名'}")
    return None


def rule_size(row: dict) -> Issue | None:
    raw = _get(row, "size_bytes")
    if not raw:
        return Issue(LEVEL_WARNING, "size_bytes", "文件大小缺失，无法校验")
    try:
        size = int(float(raw))
    except ValueError:
        return Issue(LEVEL_ERROR, "size_bytes", f"文件大小不是数字: {raw}")
    if size <= 0:
        return Issue(LEVEL_ERROR, "size_bytes", "文件为空")
    if size > MAX_FILE_BYTES:
        return Issue(LEVEL_ERROR, "size_bytes", "文件超过 50MB 上限")
    return None


def rule_category(row: dict) -> Issue | None:
    category = _get(row, "category")
    if not category:
        return Issue(LEVEL_WARNING, "category", "未填写材料分类，可能影响汇总口径")
    if category not in VALID_CATEGORIES:
        return Issue(LEVEL_ERROR, "category", f"非法分类: {category}，应为 {sorted(VALID_CATEGORIES)}")
    return None


def rule_year(row: dict) -> Issue | None:
    raw = _get(row, "year")
    if not raw:
        return Issue(LEVEL_WARNING, "year", "年份缺失")
    try:
        year = int(float(raw))
    except ValueError:
        return Issue(LEVEL_ERROR, "year", f"年份不是数字: {raw}")
    if year < 1990 or year > CURRENT_YEAR + 1:
        return Issue(LEVEL_ERROR, "year", f"年份超出合理范围 [1990, {CURRENT_YEAR + 1}]: {year}")
    return None


def rule_row_id(row: dict) -> Issue | None:
    row_id = _get(row, "id")
    if not row_id:
        return Issue(LEVEL_ERROR, "id", "材料编号不能为空")
    # 约定编号形如 MAT-0001
    if not (row_id.startswith("MAT-") and row_id[4:].isdigit()):
        return Issue(LEVEL_WARNING, "id", f"编号格式不规范（建议 MAT-0001）: {row_id}")
    return None


# 规则注册表：顺序即报告中的展示顺序
RULES = [
    rule_row_id,
    rule_title,
    rule_filename,
    rule_size,
    rule_category,
    rule_year,
]

"""科研材料自动化核对工具 (research-data-audit).

独立 CLI：批量扫描材料清单，按可配置规则做格式/口径/异常校验，
输出结构化审计报告（CSV + 终端汇总），把人工逐份核对变成「只看异常项」。

设计原则：规则与 Django 项目里的 data_audit.py 保持同一套口径，
规则引擎是纯函数、可单测，既能命令行跑历史数据，也能被其他服务 import。
"""
from .models import Issue, AuditResult
from .engine import audit_rows, audit_row, summarize

__all__ = ["Issue", "AuditResult", "audit_rows", "audit_row", "summarize"]

"""单元测试：规则判定、状态汇总、重复检测、提效估算。"""
import unittest

from data_audit.engine import audit_row, audit_rows, make_result, summarize
from data_audit.models import LEVEL_ERROR, LEVEL_WARNING


def good_row(**overrides) -> dict:
    row = {
        "id": "MAT-0001", "title": "样本材料", "filename": "a.pdf",
        "size_bytes": "1024", "category": "论文", "year": "2025",
    }
    row.update(overrides)
    return row


class RuleTests(unittest.TestCase):
    def test_valid_row_passes(self):
        issues = audit_row(good_row())
        self.assertEqual(issues, [])

    def test_empty_title_is_error(self):
        issues = audit_row(good_row(title="  "))
        self.assertTrue(any(i.field_name == "title" and i.level == LEVEL_ERROR for i in issues))

    def test_bad_extension_is_error(self):
        issues = audit_row(good_row(filename="a.exe"))
        self.assertTrue(any(i.field_name == "filename" and i.level == LEVEL_ERROR for i in issues))

    def test_zero_size_is_error(self):
        issues = audit_row(good_row(size_bytes="0"))
        self.assertTrue(any(i.field_name == "size_bytes" and i.level == LEVEL_ERROR for i in issues))

    def test_illegal_category_is_error(self):
        issues = audit_row(good_row(category="未知"))
        self.assertTrue(any(i.field_name == "category" and i.level == LEVEL_ERROR for i in issues))

    def test_empty_category_is_warning(self):
        issues = audit_row(good_row(category=""))
        self.assertTrue(any(i.level == LEVEL_WARNING for i in issues))

    def test_year_out_of_range_is_error(self):
        issues = audit_row(good_row(year="1980"))
        self.assertTrue(any(i.field_name == "year" and i.level == LEVEL_ERROR for i in issues))


class ResultTests(unittest.TestCase):
    def test_status_failed_when_error(self):
        result = make_result(good_row(title=""))
        self.assertEqual(result.status, "failed")
        self.assertTrue(result.needs_review)

    def test_status_warning_when_only_warning(self):
        result = make_result(good_row(category=""))
        self.assertEqual(result.status, "warning")
        self.assertTrue(result.needs_review)

    def test_status_passed(self):
        result = make_result(good_row())
        self.assertEqual(result.status, "passed")
        self.assertFalse(result.needs_review)

    def test_duplicate_title_detected(self):
        rows = [good_row(id="MAT-0001"), good_row(id="MAT-0002")]
        results = audit_rows(rows)
        # 第二行应带重复警告
        self.assertTrue(any("重复" in i.message for i in results[1].issues))


class SummaryTests(unittest.TestCase):
    def test_summary_counts(self):
        rows = [good_row(id="MAT-0001"), good_row(id="MAT-0002", title="")]
        stat = summarize(audit_rows(rows))
        self.assertEqual(stat["total"], 2)
        self.assertEqual(stat["passed"], 1)
        self.assertEqual(stat["failed"], 1)
        self.assertEqual(stat["needs_review"], 1)
        self.assertIsInstance(stat["estimated_saving"], float)

    def test_saving_positive_at_scale(self):
        # 异常率低时工具才划算：100 条里 10 条异常 -> 提效应为正
        rows = [good_row(id=f"MAT-{i:04d}", title=f"材料-{i:04d}") for i in range(100)]
        for i in range(10):
            rows[i]["title"] = ""
        stat = summarize(audit_rows(rows))
        self.assertGreater(stat["estimated_saving"], 0)

    def test_high_error_rate_can_be_negative(self):
        # 边界：异常率过高时复核成本 > 人工逐份，提效可为负（口径诚实）
        rows = [good_row(id="MAT-0001"), good_row(id="MAT-0002", title="")]
        stat = summarize(audit_rows(rows))
        self.assertLess(stat["estimated_saving"], 0)


if __name__ == "__main__":
    unittest.main()

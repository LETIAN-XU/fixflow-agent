from datetime import datetime
import unittest

from src.analyzer import analyze_ticket
from src.report import generate_markdown_report


class AnalyzerTest(unittest.TestCase):
    def test_elevator_issue_is_high_priority(self) -> None:
        result = analyze_ticket(
            "3栋2单元电梯运行异响并且卡顿，很多住户正在使用。",
            contact="13800000000",
            now=datetime(2026, 5, 28, 10, 0, 0),
        )
        self.assertEqual(result.category, "电梯设备")
        self.assertEqual(result.urgency, "高")
        self.assertEqual(result.team, "电梯维保组")
        self.assertEqual(result.location, "3栋2单元")

    def test_cleaning_issue_is_low_priority(self) -> None:
        result = analyze_ticket(
            "2栋楼道垃圾桶旁边有异味，需要安排保洁清理。",
            location="2栋楼道",
            contact="13800000000",
        )
        self.assertEqual(result.category, "保洁环境")
        self.assertEqual(result.urgency, "低")

    def test_missing_information_is_flagged(self) -> None:
        result = analyze_ticket("漏水")
        self.assertIn("问题描述不足", result.missing_fields)
        self.assertIn("位置", result.missing_fields)
        self.assertIn("联系方式", result.missing_fields)

    def test_report_contains_core_sections(self) -> None:
        order = analyze_ticket(
            "地下车库积水，疑似水管漏水。",
            location="地下车库",
            contact="13800000000",
        ).to_dict()
        report = generate_markdown_report([order])
        self.assertIn("分类统计", report)
        self.assertIn("水务管道", report)
        self.assertIn("处理建议", report)


if __name__ == "__main__":
    unittest.main()


from __future__ import annotations

from collections import Counter
from datetime import datetime
from pathlib import Path


def generate_markdown_report(
    orders: list[dict[str, str]],
    *,
    title: str = "FixFlow物业报修工单分析报告",
    now: datetime | None = None,
) -> str:
    now = now or datetime.now()
    total = len(orders)
    by_category = Counter(order.get("category", "未分类") for order in orders)
    by_urgency = Counter(order.get("urgency", "未知") for order in orders)
    by_status = Counter(order.get("status", "未知") for order in orders)
    high_orders = [order for order in orders if order.get("urgency") == "高"]

    lines = [
        f"# {title}",
        "",
        f"- 生成时间：{now.strftime('%Y-%m-%d %H:%M:%S')}",
        f"- 工单总数：{total}",
        f"- 高优先级工单：{len(high_orders)}",
        "",
        "## 分类统计",
        "",
        "| 类型 | 数量 |",
        "|---|---:|",
    ]
    for category, count in by_category.most_common():
        lines.append(f"| {category} | {count} |")

    lines.extend(["", "## 紧急程度统计", "", "| 紧急程度 | 数量 |", "|---|---:|"])
    for urgency in ["高", "中", "低", "未知"]:
        if by_urgency.get(urgency):
            lines.append(f"| {urgency} | {by_urgency[urgency]} |")

    lines.extend(["", "## 状态统计", "", "| 状态 | 数量 |", "|---|---:|"])
    for status, count in by_status.most_common():
        lines.append(f"| {status} | {count} |")

    lines.extend(["", "## 重点工单", ""])
    if high_orders:
        for order in high_orders[:8]:
            lines.append(
                f"- `{order.get('order_id', '')}` {order.get('location') or '位置待补充'}："
                f"{order.get('summary', '')}；建议组：{order.get('team', '')}"
            )
    else:
        lines.append("- 暂无高优先级工单。")

    lines.extend(["", "## 处理建议", ""])
    lines.extend(_summary_suggestions(by_category, high_orders))
    return "\n".join(lines) + "\n"


def save_report(markdown: str, path: str | Path) -> Path:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    return output_path


def _summary_suggestions(
    by_category: Counter[str],
    high_orders: list[dict[str, str]],
) -> list[str]:
    suggestions: list[str] = []
    if high_orders:
        suggestions.append("- 高优先级工单需要设置专人跟进，避免只派单不闭环。")
    if by_category:
        top_category, top_count = by_category.most_common(1)[0]
        suggestions.append(f"- 当前最高频问题是“{top_category}”，共 {top_count} 单，建议复盘是否存在重复故障点。")
    suggestions.append("- 每日下班前汇总未完成工单，更新状态、责任组和下一步动作。")
    return suggestions


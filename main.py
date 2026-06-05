from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from src.analyzer import analyze_ticket
from src.config import load_env_file
from src.feishu import send_text
from src.report import generate_markdown_report, save_report
from src.storage import append_order, load_orders, load_raw_tickets, write_orders


DEFAULT_ORDER_PATH = Path("data/workorders.csv")


def main() -> None:
    load_env_file()
    parser = argparse.ArgumentParser(description="FixFlow Agent 物业报修工单智能分派系统")
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze_parser = subparsers.add_parser("analyze", help="分析一条报修文本")
    analyze_parser.add_argument("--text", required=True, help="报修描述")
    analyze_parser.add_argument("--location", default="", help="报修位置")
    analyze_parser.add_argument("--reporter", default="", help="报修人")
    analyze_parser.add_argument("--contact", default="", help="联系方式")
    analyze_parser.add_argument("--save", action="store_true", help="保存到 data/workorders.csv")
    analyze_parser.add_argument("--json", action="store_true", help="以 JSON 输出")

    import_parser = subparsers.add_parser("import", help="批量导入 CSV 报修记录")
    import_parser.add_argument("--csv", required=True, help="原始报修 CSV")
    import_parser.add_argument("--output", default=str(DEFAULT_ORDER_PATH), help="输出工单 CSV")
    import_parser.add_argument("--replace", action="store_true", help="覆盖输出文件而不是追加")

    report_parser = subparsers.add_parser("report", help="生成 Markdown 分析报告")
    report_parser.add_argument("--input", default=str(DEFAULT_ORDER_PATH), help="工单 CSV")
    report_parser.add_argument("--output", default="reports/workorder_report.md", help="报告输出路径")

    feishu_parser = subparsers.add_parser("send-feishu", help="发送飞书机器人文本消息")
    feishu_parser.add_argument("--webhook", help="飞书机器人 Webhook；默认读取 FEISHU_WEBHOOK_URL")
    feishu_parser.add_argument("--secret", help="签名密钥；默认读取 FEISHU_SIGNING_SECRET")
    feishu_parser.add_argument("--text", required=True, help="发送内容")

    args = parser.parse_args()
    if args.command == "analyze":
        handle_analyze(args)
    elif args.command == "import":
        handle_import(args)
    elif args.command == "report":
        handle_report(args)
    elif args.command == "send-feishu":
        webhook = args.webhook or os.getenv("FEISHU_WEBHOOK_URL", "")
        secret = args.secret or os.getenv("FEISHU_SIGNING_SECRET", "")
        if not webhook:
            parser.error("请通过 .env 配置 FEISHU_WEBHOOK_URL，或传入 --webhook")
        result = send_text(webhook, args.text, signing_secret=secret)
        print(json.dumps(result, ensure_ascii=False, indent=2))


def handle_analyze(args: argparse.Namespace) -> None:
    analysis = analyze_ticket(
        args.text,
        location=args.location,
        reporter=args.reporter,
        contact=args.contact,
    )
    data = analysis.to_dict()
    if args.save:
        append_order(DEFAULT_ORDER_PATH, data)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    print(analysis.feishu_text)
    print()
    print(f"处理建议：{analysis.suggestion}")


def handle_import(args: argparse.Namespace) -> None:
    raw_rows = load_raw_tickets(args.csv)
    analyzed_rows = []
    count = 0
    for row in raw_rows:
        text = row.get("description") or row.get("报修描述") or row.get("内容") or ""
        analysis = analyze_ticket(
            text,
            location=row.get("location") or row.get("位置") or "",
            reporter=row.get("reporter") or row.get("报修人") or "",
            contact=row.get("contact") or row.get("联系方式") or "",
        )
        analyzed_rows.append(analysis.to_dict())
        count += 1
    if args.replace:
        write_orders(args.output, analyzed_rows)
    else:
        for row in analyzed_rows:
            append_order(args.output, row)
    print(f"已导入并分析 {count} 条工单，输出文件：{args.output}")


def handle_report(args: argparse.Namespace) -> None:
    orders = load_orders(args.input)
    markdown = generate_markdown_report(orders)
    output_path = save_report(markdown, args.output)
    print(f"已生成报告：{output_path}")


if __name__ == "__main__":
    main()

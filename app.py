from __future__ import annotations

from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs
import argparse

from src.analyzer import analyze_ticket
from src.report import generate_markdown_report, save_report
from src.storage import append_order, load_orders


ORDER_PATH = Path("data/workorders.csv")
REPORT_PATH = Path("reports/workorder_report.md")


class FixFlowHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path.startswith("/report"):
            self._render_report()
            return
        self._render_home()

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8")
        form = {key: values[0] for key, values in parse_qs(body).items()}
        analysis = analyze_ticket(
            form.get("description", ""),
            location=form.get("location", ""),
            reporter=form.get("reporter", ""),
            contact=form.get("contact", ""),
        )
        append_order(ORDER_PATH, analysis.to_dict())
        self.send_response(303)
        self.send_header("Location", f"/?created={analysis.order_id}")
        self.end_headers()

    def log_message(self, format: str, *args: object) -> None:
        return

    def _render_home(self) -> None:
        orders = load_orders(ORDER_PATH)
        created = "created=" in self.path
        html = layout(
            "FixFlow Agent",
            f"""
            <section class="toolbar">
              <div>
                <h1>物业报修工单智能分派系统</h1>
                <p>输入报修描述，系统会自动识别类型、紧急程度、责任组和跟进要求。</p>
              </div>
              <a class="button secondary" href="/report">查看分析报告</a>
            </section>
            {success_notice(created)}
            <main class="grid">
              <section class="panel">
                <h2>新建报修工单</h2>
                <form method="post">
                  <label>报修描述
                    <textarea name="description" required placeholder="例如：3栋2单元电梯运行有异响，早上卡顿过一次，很多住户在用。"></textarea>
                  </label>
                  <div class="form-row">
                    <label>位置
                      <input name="location" placeholder="例如：3栋2单元" />
                    </label>
                    <label>报修人
                      <input name="reporter" placeholder="例如：前台客服" />
                    </label>
                  </div>
                  <label>联系方式
                    <input name="contact" placeholder="手机号或内部 IM" />
                  </label>
                  <button type="submit">分析并生成工单</button>
                </form>
              </section>
              <section class="panel">
                <h2>工单概览</h2>
                {summary_blocks(orders)}
              </section>
            </main>
            <section class="panel table-panel">
              <h2>最近工单</h2>
              {orders_table(orders)}
            </section>
            """,
        )
        self._send_html(html)

    def _render_report(self) -> None:
        orders = load_orders(ORDER_PATH)
        markdown = generate_markdown_report(orders)
        save_report(markdown, REPORT_PATH)
        html = layout(
            "FixFlow Report",
            f"""
            <section class="toolbar">
              <div>
                <h1>工单分析报告</h1>
                <p>报告已同步保存到 {escape(str(REPORT_PATH))}</p>
              </div>
              <a class="button secondary" href="/">返回工单面板</a>
            </section>
            <pre class="report">{escape(markdown)}</pre>
            """,
        )
        self._send_html(html)

    def _send_html(self, html: str) -> None:
        encoded = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)


def success_notice(show: bool) -> str:
    if not show:
        return ""
    return '<div class="notice">工单已生成并保存到 data/workorders.csv。</div>'


def summary_blocks(orders: list[dict[str, str]]) -> str:
    total = len(orders)
    high = sum(1 for order in orders if order.get("urgency") == "高")
    pending = sum(1 for order in orders if order.get("status") == "待处理")
    latest = orders[-1].get("team", "暂无") if orders else "暂无"
    return f"""
      <div class="metrics">
        <div><strong>{total}</strong><span>累计工单</span></div>
        <div><strong>{high}</strong><span>高优先级</span></div>
        <div><strong>{pending}</strong><span>待处理</span></div>
        <div><strong>{escape(latest)}</strong><span>最新责任组</span></div>
      </div>
    """


def orders_table(orders: list[dict[str, str]]) -> str:
    if not orders:
        return "<p class='empty'>暂无工单，先提交一条报修记录。</p>"
    rows = []
    for order in reversed(orders[-12:]):
        rows.append(
            "<tr>"
            f"<td>{escape(order.get('order_id', ''))}</td>"
            f"<td>{escape(order.get('category', ''))}</td>"
            f"<td><span class='badge {badge_class(order.get('urgency', ''))}'>{escape(order.get('urgency', ''))}</span></td>"
            f"<td>{escape(order.get('location', '') or '待补充')}</td>"
            f"<td>{escape(order.get('team', ''))}</td>"
            f"<td>{escape(order.get('summary', ''))}</td>"
            "</tr>"
        )
    return (
        "<div class='table-wrap'><table><thead><tr>"
        "<th>工单号</th><th>类型</th><th>紧急</th><th>位置</th><th>责任组</th><th>摘要</th>"
        "</tr></thead><tbody>"
        + "".join(rows)
        + "</tbody></table></div>"
    )


def badge_class(urgency: str) -> str:
    return {"高": "high", "中": "medium", "低": "low"}.get(urgency, "low")


def layout(title: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{escape(title)}</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f6f7f9;
      --ink: #1f2933;
      --muted: #687382;
      --line: #d8dde5;
      --panel: #ffffff;
      --accent: #146c94;
      --accent-dark: #0d4d6d;
      --danger: #b42318;
      --warning: #a15c07;
      --ok: #276749;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      line-height: 1.5;
    }}
    .shell {{ width: min(1180px, calc(100% - 32px)); margin: 28px auto; }}
    .toolbar {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 20px;
      margin-bottom: 18px;
    }}
    h1 {{ margin: 0; font-size: 28px; letter-spacing: 0; }}
    h2 {{ margin: 0 0 16px; font-size: 18px; letter-spacing: 0; }}
    p {{ margin: 6px 0 0; color: var(--muted); }}
    .grid {{ display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(280px, 0.8fr); gap: 18px; }}
    .panel {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 20px;
    }}
    .table-panel {{ margin-top: 18px; }}
    label {{ display: block; margin-bottom: 14px; color: #334155; font-weight: 600; }}
    input, textarea {{
      display: block;
      width: 100%;
      margin-top: 7px;
      border: 1px solid #cbd5e1;
      border-radius: 6px;
      padding: 11px 12px;
      font: inherit;
      color: var(--ink);
      background: #fff;
    }}
    textarea {{ min-height: 132px; resize: vertical; }}
    .form-row {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
    button, .button {{
      display: inline-flex;
      align-items: center;
      justify-content: center;
      border: 0;
      border-radius: 6px;
      padding: 11px 16px;
      background: var(--accent);
      color: white;
      font: inherit;
      font-weight: 700;
      text-decoration: none;
      cursor: pointer;
      min-height: 44px;
    }}
    button:hover, .button:hover {{ background: var(--accent-dark); }}
    .secondary {{ background: #334155; }}
    .metrics {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
    .metrics div {{ border: 1px solid var(--line); border-radius: 8px; padding: 14px; min-height: 82px; }}
    .metrics strong {{ display: block; font-size: 24px; overflow-wrap: anywhere; }}
    .metrics span {{ display: block; color: var(--muted); font-size: 14px; margin-top: 4px; }}
    .notice {{ margin-bottom: 18px; border: 1px solid #9fd3b1; background: #ecf8f0; color: #1d6b3a; padding: 12px 14px; border-radius: 8px; }}
    .table-wrap {{ overflow-x: auto; }}
    table {{ width: 100%; border-collapse: collapse; min-width: 860px; }}
    th, td {{ border-bottom: 1px solid var(--line); padding: 11px 10px; text-align: left; vertical-align: top; }}
    th {{ color: #475569; font-size: 13px; background: #f8fafc; }}
    .badge {{ display: inline-block; min-width: 34px; text-align: center; border-radius: 999px; padding: 3px 9px; font-weight: 700; }}
    .high {{ color: var(--danger); background: #fee4e2; }}
    .medium {{ color: var(--warning); background: #fff4d6; }}
    .low {{ color: var(--ok); background: #dcfce7; }}
    .empty {{ color: var(--muted); }}
    .report {{ white-space: pre-wrap; background: #101828; color: #e5e7eb; padding: 20px; border-radius: 8px; overflow-x: auto; }}
    @media (max-width: 760px) {{
      .toolbar, .grid {{ display: block; }}
      .toolbar .button {{ margin-top: 14px; width: 100%; }}
      .panel {{ margin-bottom: 16px; }}
      .form-row, .metrics {{ grid-template-columns: 1fr; }}
      h1 {{ font-size: 23px; }}
    }}
  </style>
</head>
<body>
  <div class="shell">
    {body}
  </div>
</body>
</html>"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Run FixFlow Agent web dashboard")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8000, type=int)
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), FixFlowHandler)
    print(f"FixFlow Agent running at http://{args.host}:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()


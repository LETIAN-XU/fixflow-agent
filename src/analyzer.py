from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
import re
from typing import Iterable
from uuid import uuid4


CATEGORY_RULES = [
    {
        "id": "elevator",
        "label": "电梯设备",
        "team": "电梯维保组",
        "base_score": 45,
        "keywords": ["电梯", "轿厢", "梯门", "困人", "卡顿", "异响", "下坠", "按钮失灵"],
        "action": "立即安排电梯维保人员巡检，必要时暂停使用并张贴提示。",
    },
    {
        "id": "plumbing",
        "label": "水务管道",
        "team": "水电维修组",
        "base_score": 30,
        "keywords": ["漏水", "渗水", "水管", "下水道", "堵塞", "返水", "积水", "水压"],
        "action": "先确认阀门和渗漏点，安排水电人员上门排查并做好防水保护。",
    },
    {
        "id": "electricity",
        "label": "供电照明",
        "team": "水电维修组",
        "base_score": 35,
        "keywords": ["停电", "跳闸", "插座", "照明", "灯", "漏电", "电线", "配电", "火花"],
        "action": "先隔离疑似故障点，安排持证电工检查线路和配电设备。",
    },
    {
        "id": "access",
        "label": "门禁安防",
        "team": "安防运维组",
        "base_score": 25,
        "keywords": ["门禁", "闸机", "道闸", "刷卡", "人脸", "摄像头", "监控", "打不开"],
        "action": "核查门禁设备、电源和权限配置，必要时临时开放人工核验通道。",
    },
    {
        "id": "cleaning",
        "label": "保洁环境",
        "team": "保洁服务组",
        "base_score": 15,
        "keywords": ["垃圾", "异味", "脏", "保洁", "清扫", "污渍", "杂物", "蚊虫"],
        "action": "安排保洁人员现场处理，并记录是否需要增加巡检频次。",
    },
    {
        "id": "hvac",
        "label": "空调暖通",
        "team": "暖通维修组",
        "base_score": 25,
        "keywords": ["空调", "制冷", "制热", "暖气", "通风", "新风", "温度", "噪音"],
        "action": "检查空调运行状态、滤网和温控设置，必要时安排暖通维修。",
    },
    {
        "id": "network",
        "label": "网络通信",
        "team": "网络运维组",
        "base_score": 20,
        "keywords": ["网络", "wifi", "无线", "宽带", "信号", "断网", "网线", "路由器"],
        "action": "确认影响范围，检查网络设备、电源和上联线路。",
    },
    {
        "id": "safety",
        "label": "安全隐患",
        "team": "应急值班组",
        "base_score": 55,
        "keywords": ["烟", "火", "燃气", "裂缝", "坠落", "玻璃", "危险", "安全隐患", "刺鼻"],
        "action": "先进行现场安全隔离，通知值班负责人并评估是否需要联动外部单位。",
    },
]

URGENCY_WEIGHTS = {
    "困人": 45,
    "冒烟": 45,
    "火花": 40,
    "漏电": 40,
    "燃气": 45,
    "火警": 45,
    "下坠": 40,
    "大面积": 30,
    "积水": 25,
    "停电": 25,
    "打不开": 15,
    "卡顿": 20,
    "异响": 15,
    "刺鼻": 20,
    "危险": 25,
    "多户": 15,
    "很多": 10,
    "公共": 10,
}

LOCATION_PATTERNS = [
    r"\d+\s*栋\s*\d+\s*单元\s*\d+\s*室",
    r"\d+\s*栋\s*\d+\s*单元",
    r"\d+\s*号楼\s*\d+\s*层",
    r"\d+\s*栋",
    r"[A-Za-z]\s*座\s*\d+\s*层",
    r"地下车库|车库|大堂|电梯厅|楼道|卫生间|配电房|机房|门禁口|前台|大厅",
]


@dataclass
class WorkOrderAnalysis:
    order_id: str
    created_at: str
    raw_text: str
    summary: str
    category_id: str
    category: str
    urgency: str
    urgency_score: int
    team: str
    location: str
    reporter: str
    contact: str
    status: str
    matched_keywords: str
    missing_fields: str
    risk_note: str
    suggestion: str
    follow_up: str
    feishu_text: str

    def to_dict(self) -> dict[str, str | int]:
        return asdict(self)


def analyze_ticket(
    text: str,
    *,
    location: str = "",
    reporter: str = "",
    contact: str = "",
    now: datetime | None = None,
) -> WorkOrderAnalysis:
    now = now or datetime.now()
    cleaned = _clean_text(text)
    category = _classify(cleaned)
    matched = _matched_keywords(cleaned, category["keywords"])
    inferred_location = location.strip() or _extract_location(cleaned)
    urgency_score = _urgency_score(cleaned, category["base_score"])
    urgency = _urgency_label(urgency_score)
    summary = _summarize(cleaned)
    missing = _missing_fields(cleaned, inferred_location, contact)
    risk_note = _risk_note(category["label"], urgency, missing)
    suggestion = _suggestion(category["action"], urgency, missing)
    follow_up = _follow_up(urgency)
    order_id = f"FF-{now.strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:6].upper()}"
    feishu_text = _feishu_text(
        order_id=order_id,
        category=category["label"],
        urgency=urgency,
        team=category["team"],
        location=inferred_location or "位置待补充",
        summary=summary,
        follow_up=follow_up,
    )

    return WorkOrderAnalysis(
        order_id=order_id,
        created_at=now.strftime("%Y-%m-%d %H:%M:%S"),
        raw_text=cleaned,
        summary=summary,
        category_id=category["id"],
        category=category["label"],
        urgency=urgency,
        urgency_score=urgency_score,
        team=category["team"],
        location=inferred_location,
        reporter=reporter.strip(),
        contact=contact.strip(),
        status="待处理",
        matched_keywords=", ".join(matched),
        missing_fields=", ".join(missing),
        risk_note=risk_note,
        suggestion=suggestion,
        follow_up=follow_up,
        feishu_text=feishu_text,
    )


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def _classify(text: str) -> dict[str, object]:
    if not text:
        return {
            "id": "other",
            "label": "其他问题",
            "team": "客服调度组",
            "base_score": 10,
            "keywords": [],
            "action": "先联系报修人补充问题描述，再进行人工分派。",
        }

    scores: list[tuple[int, dict[str, object]]] = []
    lowered = text.lower()
    for rule in CATEGORY_RULES:
        score = 0
        for keyword in rule["keywords"]:
            if str(keyword).lower() in lowered:
                score += 1
        scores.append((score, rule))

    best_score, best_rule = max(scores, key=lambda item: item[0])
    if best_score == 0:
        return {
            "id": "other",
            "label": "其他问题",
            "team": "客服调度组",
            "base_score": 10,
            "keywords": [],
            "action": "由客服调度组先核实诉求，再转派对应专业人员。",
        }
    return best_rule


def _matched_keywords(text: str, keywords: Iterable[str]) -> list[str]:
    lowered = text.lower()
    return [keyword for keyword in keywords if keyword.lower() in lowered]


def _extract_location(text: str) -> str:
    for pattern in LOCATION_PATTERNS:
        match = re.search(pattern, text)
        if match:
            return re.sub(r"\s+", "", match.group(0))
    return ""


def _urgency_score(text: str, base_score: int) -> int:
    lowered = text.lower()
    score = base_score
    for keyword, weight in URGENCY_WEIGHTS.items():
        if keyword.lower() in lowered:
            score += weight
    if not text:
        score = 5
    return min(score, 100)


def _urgency_label(score: int) -> str:
    if score >= 70:
        return "高"
    if score >= 35:
        return "中"
    return "低"


def _summarize(text: str) -> str:
    if not text:
        return "缺少报修描述"
    if len(text) <= 60:
        return text
    return text[:57] + "..."


def _missing_fields(text: str, location: str, contact: str) -> list[str]:
    missing: list[str] = []
    if len(text) < 8:
        missing.append("问题描述不足")
    if not location:
        missing.append("位置")
    if not contact:
        missing.append("联系方式")
    return missing


def _risk_note(category: str, urgency: str, missing: list[str]) -> str:
    if urgency == "高":
        return f"{category}可能影响人员安全或公共服务连续性，需要优先响应。"
    if missing:
        return "关键信息不完整，可能影响派单速度，需要客服先补充确认。"
    if urgency == "中":
        return "问题已有明确影响，建议当天完成初步处理并反馈进度。"
    return "当前风险较低，可按常规巡检或服务单处理。"


def _suggestion(base_action: str, urgency: str, missing: list[str]) -> str:
    parts = []
    if missing:
        parts.append(f"先补充{', '.join(missing)}。")
    parts.append(base_action)
    if urgency == "高":
        parts.append("处理过程中保留现场照片和时间节点，便于后续复盘。")
    return "".join(parts)


def _follow_up(urgency: str) -> str:
    if urgency == "高":
        return "30分钟内响应，2小时内反馈处理进展。"
    if urgency == "中":
        return "4小时内响应，当日反馈初步处理结果。"
    return "1个工作日内响应，纳入常规服务单跟进。"


def _feishu_text(
    *,
    order_id: str,
    category: str,
    urgency: str,
    team: str,
    location: str,
    summary: str,
    follow_up: str,
) -> str:
    return (
        f"【FixFlow工单】{order_id}\n"
        f"类型：{category}\n"
        f"紧急程度：{urgency}\n"
        f"位置：{location}\n"
        f"建议处理组：{team}\n"
        f"问题摘要：{summary}\n"
        f"跟进要求：{follow_up}"
    )

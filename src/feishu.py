from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
import urllib.request


def build_text_payload(
    text: str,
    *,
    signing_secret: str = "",
    timestamp: int | None = None,
) -> dict[str, object]:
    payload: dict[str, object] = {"msg_type": "text", "content": {"text": text}}
    if signing_secret:
        current_timestamp = timestamp if timestamp is not None else int(time.time())
        payload["timestamp"] = str(current_timestamp)
        payload["sign"] = generate_signature(current_timestamp, signing_secret)
    return payload


def generate_signature(timestamp: int, signing_secret: str) -> str:
    string_to_sign = f"{timestamp}\n{signing_secret}".encode("utf-8")
    digest = hmac.new(string_to_sign, msg=b"", digestmod=hashlib.sha256).digest()
    return base64.b64encode(digest).decode("utf-8")


def send_text(
    webhook_url: str,
    text: str,
    *,
    signing_secret: str = "",
    timeout: int = 8,
) -> dict[str, object]:
    if not webhook_url.startswith("https://") and not webhook_url.startswith("http://127.0.0.1"):
        raise ValueError("Webhook 必须使用 HTTPS；仅本地测试允许 http://127.0.0.1")

    payload = json.dumps(
        build_text_payload(text, signing_secret=signing_secret),
        ensure_ascii=False,
    ).encode("utf-8")
    request = urllib.request.Request(
        webhook_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        body = response.read().decode("utf-8")
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        return {"raw": body}


def send_text_from_env(text: str, *, timeout: int = 8) -> dict[str, object]:
    webhook_url = os.getenv("FEISHU_WEBHOOK_URL", "").strip()
    if not webhook_url:
        raise RuntimeError("未配置 FEISHU_WEBHOOK_URL，请在本机 .env 中填写真实 Webhook")
    signing_secret = os.getenv("FEISHU_SIGNING_SECRET", "").strip()
    return send_text(
        webhook_url,
        text,
        signing_secret=signing_secret,
        timeout=timeout,
    )

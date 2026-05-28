from __future__ import annotations

import json
import urllib.request


def build_text_payload(text: str) -> dict[str, object]:
    return {"msg_type": "text", "content": {"text": text}}


def send_text(webhook_url: str, text: str, *, timeout: int = 8) -> dict[str, object]:
    payload = json.dumps(build_text_payload(text)).encode("utf-8")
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


import base64
import hashlib
import hmac
import unittest

from src.feishu import build_text_payload, generate_signature


class FeishuTest(unittest.TestCase):
    def test_plain_text_payload(self) -> None:
        payload = build_text_payload("FixFlow测试")
        self.assertEqual(payload["msg_type"], "text")
        self.assertEqual(payload["content"], {"text": "FixFlow测试"})
        self.assertNotIn("sign", payload)

    def test_signed_payload(self) -> None:
        timestamp = 1_700_000_000
        secret = "test-secret"
        expected = base64.b64encode(
            hmac.new(
                f"{timestamp}\n{secret}".encode("utf-8"),
                msg=b"",
                digestmod=hashlib.sha256,
            ).digest()
        ).decode("utf-8")

        self.assertEqual(generate_signature(timestamp, secret), expected)
        payload = build_text_payload(
            "FixFlow测试",
            signing_secret=secret,
            timestamp=timestamp,
        )
        self.assertEqual(payload["timestamp"], str(timestamp))
        self.assertEqual(payload["sign"], expected)


if __name__ == "__main__":
    unittest.main()

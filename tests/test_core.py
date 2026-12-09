"""실제 API 호출 없이 핵심 클래스의 동작과 예외 처리를 검증한다."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError

from qr_checker.api_client import SafeBrowsingClient
from qr_checker.qr_reader import QRDecoder
from qr_checker.service import LinkCheckService
from qr_checker.storage import ResultStorage
from qr_checker.url_tools import URLValidator


SAMPLES = Path(__file__).resolve().parents[1] / "samples"


class UrlValidatorTests(unittest.TestCase):
    def setUp(self):
        self.validator = URLValidator()

    def test_actual_host(self):
        _, host = self.validator.validate("https://campus.example.other.example/login")
        self.assertEqual(host, "campus.example.other.example")

    def test_trim_and_port(self):
        url, _ = self.validator.validate(" https://example.com:443/a ")
        self.assertEqual(url, "https://example.com:443/a")

    def test_invalid_inputs(self):
        invalid_urls = [
            "", "hello", "javascript:alert(1)", "file:///a", "https://",
            "https://a:99999", "https://user:pass@example.com/",
            "https://a\nb.com", "https://a\\b.com", "https://a..com",
            "https://-a.com", "https://example.com:0",
        ]
        for value in invalid_urls:
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.validator.validate(value)

    def test_idn(self):
        _, host = self.validator.validate("https://한국.example/")
        self.assertEqual(host, "한국.example")


class SafeBrowsingClientTests(unittest.TestCase):
    def setUp(self):
        self.client = SafeBrowsingClient()

    def test_empty_success(self):
        self.assertEqual(SafeBrowsingClient.parse_response({})["status"], "clear")

    def test_match(self):
        parsed = SafeBrowsingClient.parse_response({
            "matches": [{"threatType": "MALWARE"}, {"threatType": "SOCIAL_ENGINEERING"}]
        })
        self.assertEqual(parsed["threats"], ["MALWARE", "SOCIAL_ENGINEERING"])

    def test_malformed_never_clear(self):
        malformed_cases = [
            None, [], "", {"error": {}}, {"unknown": 1},
            {"matches": None}, {"matches": [{}]},
        ]
        for value in malformed_cases:
            with self.subTest(value=value):
                self.assertEqual(SafeBrowsingClient.parse_response(value)["status"], "error")

    @patch("qr_checker.api_client.build_opener")
    def test_missing_key_makes_no_request(self, builder):
        self.assertEqual(self.client.lookup("https://example.com", "")["status"], "error")
        builder.assert_not_called()

    @patch("qr_checker.api_client.build_opener")
    def test_request_and_response(self, builder):
        response = MagicMock(status=200)
        response.read.return_value = b"{}"
        builder.return_value.open.return_value.__enter__.return_value = response

        result = self.client.lookup("https://example.com/path?x=1", "test-key")
        self.assertEqual(result["status"], "clear")

        args, kwargs = builder.return_value.open.call_args
        request = args[0]
        self.assertTrue(request.full_url.startswith(
            "https://safebrowsing.googleapis.com/v4/threatMatches:find?"
        ))
        self.assertEqual(request.method, "POST")
        payload = json.loads(request.data)
        self.assertEqual(
            payload["threatInfo"]["threatEntries"],
            [{"url": "https://example.com/path?x=1"}],
        )
        self.assertEqual(kwargs["timeout"], 10)

    @patch("qr_checker.api_client.build_opener")
    def test_http_network_timeout_failures(self, builder):
        errors = [
            HTTPError("https://api/?key=secret", code, "", {}, None)
            for code in [400, 401, 403, 429, 500]
        ]
        errors += [URLError("secret"), TimeoutError("secret")]
        for error in errors:
            builder.return_value.open.side_effect = error
            result = self.client.lookup("https://example.com", "secret")
            self.assertEqual(result["status"], "error")
            self.assertNotIn("secret", str(result))

    @patch("qr_checker.api_client.build_opener")
    def test_non_json(self, builder):
        response = MagicMock(status=200)
        response.read.return_value = b"<html>bad</html>"
        builder.return_value.open.return_value.__enter__.return_value = response
        self.assertEqual(self.client.lookup("https://example.com", "key")["status"], "error")


class LinkCheckServiceTests(unittest.TestCase):
    def test_demo_never_calls_api(self):
        mock_api = MagicMock()
        service = LinkCheckService(api_client=mock_api)
        cases = [
            ("https://clear.example/notice", "clear"),
            ("https://phishing.example/login", "threat"),
            ("https://error.example/timeout", "error"),
        ]
        for url, status in cases:
            result = service.check(url, demo=True)
            self.assertEqual(result["status"], status)
            self.assertIn("시연", result["source"])
        mock_api.lookup.assert_not_called()

    def test_unknown_demo_rejected(self):
        service = LinkCheckService()
        self.assertEqual(service.check("https://example.com", demo=True)["status"], "error")

    def test_invalid_input_never_calls_api(self):
        mock_api = MagicMock()
        service = LinkCheckService(api_client=mock_api)
        self.assertEqual(service.check("plain text", "key")["status"], "error")
        mock_api.lookup.assert_not_called()

    def test_live_without_key_does_not_fall_back(self):
        service = LinkCheckService()
        result = service.check("https://phishing.example/login")
        self.assertEqual(result["status"], "error")
        self.assertNotIn("시연", result["source"])

    def test_saved_result_has_no_key(self):
        service = LinkCheckService()
        storage = ResultStorage()
        result = service.check("https://clear.example/notice", demo=True)
        result["api_key"] = "secret"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "결과.json"
            storage.save(path, result)
            saved = path.read_text(encoding="utf-8")
            self.assertNotIn("secret", saved)
            self.assertIn("시연", saved)
            self.assertIn("조회 당시", saved)

    def test_load_env_api_key(self):
        with tempfile.TemporaryDirectory() as folder:
            env_file = Path(folder) / ".env"
            env_file.write_text('SAFE_BROWSING_API_KEY="my-test-key"\n', encoding="utf-8")
            with patch.dict("os.environ", {}, clear=True):
                self.assertEqual(ResultStorage.load_env_api_key(env_file), "my-test-key")


class QRDecoderTests(unittest.TestCase):
    def setUp(self):
        self.decoder = QRDecoder()
        self.service = LinkCheckService()

    def test_three_demo_images_end_to_end(self):
        cases = [
            ("01_demo_clear.png", "clear"),
            ("02_demo_threat.png", "threat"),
            ("03_demo_error.png", "error"),
        ]
        for name, status in cases:
            text = self.decoder.decode(SAMPLES / name)
            self.assertEqual(self.service.check(text, demo=True)["status"], status)

    def test_text_qr(self):
        text = self.decoder.decode(SAMPLES / "04_plain_text.png")
        self.assertEqual(self.service.check(text, demo=True)["status"], "error")

    def test_live_sample_decoding(self):
        self.assertEqual(self.decoder.decode(SAMPLES / "05_live_example.png"), "https://example.com/")

    def test_no_qr(self):
        with self.assertRaises(ValueError):
            self.decoder.decode(SAMPLES / "06_no_qr.png")

    def test_invalid_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "가짜.png"
            path.write_text("not an image", encoding="utf-8")
            with self.assertRaises(ValueError):
                self.decoder.decode(path)

    def test_multiple_qr(self):
        import cv2
        import numpy as np

        img_a = cv2.imdecode(
            np.frombuffer((SAMPLES / "01_demo_clear.png").read_bytes(), dtype=np.uint8),
            cv2.IMREAD_COLOR,
        )
        img_b = cv2.imdecode(
            np.frombuffer((SAMPLES / "02_demo_threat.png").read_bytes(), dtype=np.uint8),
            cv2.IMREAD_COLOR,
        )
        canvas = np.full(
            (max(img_a.shape[0], img_b.shape[0]) + 80, img_a.shape[1] + img_b.shape[1] + 120, 3),
            255,
            np.uint8,
        )
        canvas[40:40 + img_a.shape[0], 40:40 + img_a.shape[1]] = img_a
        offset_x = img_a.shape[1] + 80
        canvas[40:40 + img_b.shape[0], offset_x:offset_x + img_b.shape[1]] = img_b

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "multi.png"
            ok, encoded = cv2.imencode(".png", canvas)
            self.assertTrue(ok)
            path.write_bytes(encoded.tobytes())
            with self.assertRaises(ValueError):
                self.decoder.decode(path)


if __name__ == "__main__":
    unittest.main()

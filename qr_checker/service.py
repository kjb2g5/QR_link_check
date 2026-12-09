"""URL 검증, 시연 모드, 실제 API 조회 흐름 제어 모듈."""

from datetime import datetime

from qr_checker.api_client import SafeBrowsingClient
from qr_checker.url_tools import URLValidator


class LinkCheckService:
    """검증기와 API 클라이언트를 조합해 URL 보안 검사를 수행하는 서비스 클래스."""

    DEMO_CASES = {
        "https://clear.example/notice": {},
        "https://phishing.example/login": {
            "matches": [{"threatType": "SOCIAL_ENGINEERING"}]
        },
        "https://error.example/timeout": None,
    }

    def __init__(self, validator=None, api_client=None):
        self._validator = validator or URLValidator()
        self._api_client = api_client or SafeBrowsingClient()

    def _check_demo(self, url):
        if url not in self.DEMO_CASES:
            return SafeBrowsingClient.build_error("시연 모드에서는 samples 폴더의 예제 주소만 사용하세요.")
        if self.DEMO_CASES[url] is None:
            return SafeBrowsingClient.build_error("[가상 상황] API 응답 시간 초과")
        return SafeBrowsingClient.parse_response(self.DEMO_CASES[url])

    def check(self, text, api_key="", demo=False):
        source = "시연용 가상 응답 (실제 조회 아님)" if demo else "Google Safe Browsing v4"
        result = {
            "url": text.strip(),
            "host": "",
            "source": source,
            "checked_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        }

        try:
            url, host = self._validator.validate(text)
        except ValueError as error:
            result.update(SafeBrowsingClient.build_error(str(error)))
            return result

        result["url"] = url
        result["host"] = host
        answer = self._check_demo(url) if demo else self._api_client.lookup(url, api_key)
        result.update(answer)
        return result

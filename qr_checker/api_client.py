"""Google Safe Browsing v4 API 연동 모듈."""

import json
import socket
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    """리디렉션을 차단해 API 키가 다른 서버로 전달되지 않도록 방지한다."""

    def redirect_request(self, request, file, code, message, headers, new_url):
        return None


class SafeBrowsingClient:
    """Google Safe Browsing v4 Lookup API 요청과 응답 해석을 담당하는 클래스."""

    ENDPOINT = "https://safebrowsing.googleapis.com/v4/threatMatches:find"
    THREAT_TYPES = [
        "MALWARE",
        "SOCIAL_ENGINEERING",
        "UNWANTED_SOFTWARE",
        "POTENTIALLY_HARMFUL_APPLICATION",
    ]
    HTTP_ERROR_MESSAGES = {
        400: "API 키 또는 요청 형식을 확인하세요.",
        401: "API 인증에 실패했습니다. 키를 확인하세요.",
        403: "API 활성화 여부와 키의 API 제한 설정을 확인하세요.",
        429: "API 요청 한도를 초과했습니다. 잠시 후 다시 조회하세요.",
    }

    def __init__(self, client_id="qr-link-check-student", client_version="2.0", timeout=10):
        self._client_id = client_id
        self._client_version = client_version
        self._timeout = timeout

    @staticmethod
    def build_error(message):
        return {"status": "error", "message": message, "threats": []}

    @classmethod
    def parse_response(cls, data):
        if not isinstance(data, dict) or "error" in data:
            return cls.build_error("API 응답 형식을 확인할 수 없습니다.")
        if data == {}:
            return {"status": "clear", "message": "알려진 위협 정보 없음", "threats": []}

        matches = data.get("matches")
        if not isinstance(matches, list):
            return cls.build_error("API 응답에 예상한 matches 목록이 없습니다.")
        if not matches:
            return {"status": "clear", "message": "알려진 위협 정보 없음", "threats": []}

        threats = set()
        for item in matches:
            if not isinstance(item, dict):
                return cls.build_error("위협 정보 응답을 해석하지 못했습니다.")
            threat_type = item.get("threatType")
            if not isinstance(threat_type, str) or not threat_type:
                return cls.build_error("위협 정보 응답을 해석하지 못했습니다.")
            threats.add(threat_type)

        return {
            "status": "threat",
            "message": "알려진 위협 정보 탐지 — 주의 필요",
            "threats": sorted(threats),
        }

    def _build_payload(self, url):
        return {
            "client": {
                "clientId": self._client_id,
                "clientVersion": self._client_version,
            },
            "threatInfo": {
                "threatTypes": self.THREAT_TYPES,
                "platformTypes": ["ANY_PLATFORM"],
                "threatEntryTypes": ["URL"],
                "threatEntries": [{"url": url}],
            },
        }

    def lookup(self, url, api_key):
        cleaned_key = api_key.strip()
        if not cleaned_key:
            return self.build_error("API 키가 없습니다. 키를 입력하거나 시연 모드를 선택하세요.")

        payload = self._build_payload(url)
        request = Request(
            self.ENDPOINT + "?" + urlencode({"key": cleaned_key}),
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with build_opener(NoRedirect()).open(request, timeout=self._timeout) as response:
                if response.status != 200:
                    return self.build_error("API가 정상 응답을 반환하지 않았습니다.")
                body = json.loads(response.read(1024 * 1024))
                return self.parse_response(body)
        except HTTPError as error:
            message = self.HTTP_ERROR_MESSAGES.get(error.code, f"API 서버 오류: HTTP {error.code}")
            return self.build_error(message)
        except (TimeoutError, socket.timeout):
            return self.build_error("응답 시간이 초과되었습니다. 다시 시도하세요.")
        except URLError:
            return self.build_error("네트워크 또는 TLS 연결에 실패했습니다.")
        except (ValueError, UnicodeError):
            return self.build_error("API 응답을 JSON으로 읽을 수 없습니다.")

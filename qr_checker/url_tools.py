"""HTTP(S) URL 형식 검증 모듈."""

import ipaddress
import re
from urllib.parse import urlsplit


class URLValidator:
    """입력 문자열이 조회 가능한 HTTP/HTTPS 주소인지 검증하는 클래스."""

    MAX_LENGTH = 8192
    ALLOWED_SCHEMES = ("http", "https")
    _LABEL_PATTERN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?")

    def _has_invalid_chars(self, url):
        if "\\" in url:
            return True
        for char in url:
            if char.isspace() or ord(char) < 32 or ord(char) == 127:
                return True
        return False

    def _validate_host(self, host):
        try:
            ipaddress.ip_address(host)
            return
        except ValueError:
            pass

        try:
            ascii_host = host.rstrip(".").encode("idna").decode("ascii")
        except UnicodeError as error:
            raise ValueError("호스트명을 해석할 수 없습니다.") from error

        if len(ascii_host) > 253:
            raise ValueError("호스트명 형식을 확인하세요.")

        for label in ascii_host.split("."):
            if not self._LABEL_PATTERN.fullmatch(label):
                raise ValueError("호스트명 형식을 확인하세요.")

    def validate(self, text):
        url = text.strip()
        if not url:
            raise ValueError("QR 이미지나 인터넷 주소를 먼저 입력하세요.")
        if len(url) > self.MAX_LENGTH:
            raise ValueError("이 프로그램은 8,192자 이하 주소만 지원합니다.")
        if self._has_invalid_chars(url):
            raise ValueError("주소에 공백, 제어 문자 또는 역슬래시가 있습니다.")

        try:
            parts = urlsplit(url)
            host = parts.hostname
            port = parts.port
        except ValueError as error:
            raise ValueError("주소의 호스트명이나 포트 형식이 잘못되었습니다.") from error

        if parts.scheme not in self.ALLOWED_SCHEMES or not host:
            raise ValueError("http:// 또는 https://로 시작하는 주소만 조회합니다.")
        if parts.username is not None or parts.password is not None:
            raise ValueError("사용자 정보(@)가 포함된 주소는 이 버전에서 지원하지 않습니다.")
        if port == 0:
            raise ValueError("포트 번호는 1부터 65535까지 입력하세요.")

        self._validate_host(host)
        return url, host

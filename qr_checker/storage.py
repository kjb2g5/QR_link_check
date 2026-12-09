"""조회 결과 JSON 저장 및 .env 키 로드 모듈."""

import json
import os
from pathlib import Path


class ResultStorage:
    """민감 정보를 제외한 조회 결과를 JSON 파일로 저장하는 클래스."""

    ALLOWED_FIELDS = ("url", "host", "source", "checked_at", "status", "message", "threats")
    NOTICE = "조회 당시 기록입니다. 현재 안전 여부를 보장하지 않습니다."

    def save(self, path, result):
        record = {key: result[key] for key in self.ALLOWED_FIELDS}
        record["notice"] = self.NOTICE
        Path(path).write_text(
            json.dumps(record, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    @staticmethod
    def load_env_api_key(env_path=None):
        env_key = os.environ.get("SAFE_BROWSING_API_KEY", "").strip()
        if env_key:
            return env_key

        target = Path(env_path) if env_path else Path(__file__).resolve().parents[1] / ".env"
        if not target.is_file():
            return ""

        try:
            for raw_line in target.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                if key.strip().removeprefix("export ").strip() == "SAFE_BROWSING_API_KEY":
                    return value.strip().strip('"').strip("'")
        except OSError:
            return ""
        return ""

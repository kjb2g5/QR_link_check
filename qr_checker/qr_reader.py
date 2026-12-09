"""OpenCV 기반 QR 이미지 해독 모듈."""

from pathlib import Path

import cv2
import numpy as np


class QRDecoder:
    """이미지 파일에서 단일 QR 문자열을 추출하고 미리보기를 생성하는 클래스."""

    MAX_FILE_SIZE = 15 * 1024 * 1024

    def __init__(self, max_file_size=None):
        self._max_file_size = max_file_size or self.MAX_FILE_SIZE
        self._detector = cv2.QRCodeDetector()

    def _load_image(self, file_path):
        if file_path.stat().st_size > self._max_file_size:
            raise ValueError("15MB 이하 이미지를 선택하세요.")
        # Windows 한글 경로 지원을 위해 바이트로 읽어 디코딩
        data = np.frombuffer(file_path.read_bytes(), dtype=np.uint8)
        image = cv2.imdecode(data, cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError("이미지 파일을 읽을 수 없습니다.")
        return image

    def decode(self, path):
        file_path = Path(path)
        try:
            image = self._load_image(file_path)
            found, points = self._detector.detectMulti(image)
            if found and points is not None and len(points) > 1:
                raise ValueError("QR이 여러 개 있습니다. 하나만 보이도록 잘라주세요.")
            text, _, _ = self._detector.detectAndDecode(image)
        except (cv2.error, UnicodeError) as error:
            raise ValueError("QR을 읽지 못했습니다. 더 선명한 이미지를 선택하세요.") from error

        if not text:
            raise ValueError("QR 내용을 읽지 못했습니다. 한 개의 선명한 QR을 선택하세요.")
        return text

    def load_preview_ppm(self, path, max_size=150):
        file_path = Path(path)
        image = self._load_image(file_path)
        h, w = image.shape[:2]
        scale = min(max_size / max(h, 1), max_size / max(w, 1), 1.0)
        new_w = max(1, int(w * scale))
        new_h = max(1, int(h * scale))
        resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        header = f"P6 {new_w} {new_h} 255\n".encode("ascii")
        return header + rgb.tobytes()

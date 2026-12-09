"""테스트 및 시연용 QR 샘플 이미지 생성 스크립트."""

from pathlib import Path

import qrcode
from PIL import Image


def main():
    folder = Path(__file__).parent / "samples"
    folder.mkdir(exist_ok=True)
    examples = {
        "01_demo_clear.png": "https://clear.example/notice",
        "02_demo_threat.png": "https://phishing.example/login",
        "03_demo_error.png": "https://error.example/timeout",
        "04_plain_text.png": "This is text, not a URL.",
        "05_live_example.png": "https://example.com/",
        "07_live_threat.png": "http://testsafebrowsing.appspot.com/s/malware.html",
    }
    for name, text in examples.items():
        qrcode.make(text).save(folder / name)
    Image.new("RGB", (400, 400), "white").save(folder / "06_no_qr.png")
    print("샘플 7개 생성 완료")


if __name__ == "__main__":
    main()

# 참고자료와 코드의 관계

확인일: 2026-11-05. 문서는 변경될 수 있으므로 최종 발표 전에 다시 확인하세요.

| 참고자료 | 링크 | 프로젝트에서 활용하는 내용 |
|---|---|---|
| Google Lookup API v4 | https://developers.google.com/safe-browsing/v4/lookup-api | POST 요청 본문, 빈 응답과 matches 구분 |
| Google API 시작하기 | https://developers.google.com/safe-browsing/v4/get-started | 프로젝트, API 활성화, 키 발급 |
| Google 사용 제한 | https://developers.google.com/safe-browsing/v4/usage-limits | 비상업적 용도, 할당량, 결과 안내와 한계 |
| Google REST 메서드 | https://developers.google.com/safe-browsing/v4/reference/rest/v4/threatMatches/find | 요청·응답 필드 의미 |
| OpenCV QRCodeDetector | https://docs.opencv.org/4.x/de/dc3/classcv_1_1QRCodeDetector.html | detectMulti, detectAndDecode 사용법 |
| Python urllib.parse | https://docs.python.org/3/library/urllib.parse.html | urlsplit, hostname, port 및 유효성 검사의 한계 |
| Python urllib.request | https://docs.python.org/3/library/urllib.request.html | Request와 HTTP 요청 전송 |
| Python Tkinter | https://docs.python.org/3/library/tkinter.html | 이벤트 처리, 위젯, 스레딩 관련 주의 |
| Python json | https://docs.python.org/3/library/json.html | API JSON과 결과 파일 저장 |
| KISA 스미싱·큐싱 공격 대응 | https://www.kisa.or.kr/1020601 | 주제 배경·예방 필요성. 이번 재확인 시 사이트 응답 지연 발생 |
| GitHub QR 인식 예제 | https://github.com/Kazuhito00/OpenCV-QRCodeDetector-Sample | OpenCV QR 검출·해독 사용 방식 참고 |
| GitHub 예제 파일 | https://github.com/Kazuhito00/OpenCV-QRCodeDetector-Sample/blob/main/sample_QRCodeDetector_detectAndDecode.py | QRCodeDetector 호출 부분 학습 |
| OpenCV Python 배포 | https://github.com/opencv/opencv-python | 설치 패키지 설명 |

## 참고와 직접 구현의 구분

- OpenCV가 수행: QR 위치 검출, QR 내용 해독. QR 인식 알고리즘 자체를 직접 구현했다고 설명하지 않습니다.
- Google이 수행: 위협 목록과 URL 대조. 새로운 악성 사이트를 스스로 학습하는 AI 모델이 아닙니다.
- 프로젝트에서 연결한 부분: 이미지 입력, URL 형식 검사, API 요청 생성, 응답 상태 분기, GUI, 오류 안내, 파일 저장, 시연 모드.
- GitHub 예제 전체 파일을 이 프로젝트에 복사하지 않았습니다. 예제는 참고 자료이며 나중에 코드를 직접 가져올 경우 해당 라이선스와 고지 사항을 유지해야 합니다. 저장소는 Apache-2.0으로 표시되어 있습니다.
- 이 프로토타입의 작성 과정에는 AI 지원이 포함되어 있습니다. 최종 제출에서 출처나 본인 작성 범위를 다르게 설명하지 않도록 기록을 남기세요.

## GitHub에 남길 개발 이력 예시

`QR 이미지 읽기 추가` → `URL 형식 검사 추가` → `Safe Browsing 연결` → `Tkinter 연결` → `오류 처리 및 테스트`.

실제 변경한 시점에만 커밋합니다. API 키와 개인 URL 조회 결과는 올리지 않습니다.

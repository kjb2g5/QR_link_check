# 누르기 전, 한 번 더! — QR LINK CHECK

확정 계획의 **Tkinter + OpenCV + Google Safe Browsing API** 흐름을 구현한 학습용 프로토타입입니다. QR 이미지에서 주소를 추출하고, 사용자가 조회 버튼을 누르면 Google의 알려진 위협 정보와 대조합니다. 대상 URL에는 접속하지 않습니다.

## 1. 먼저 실행하기 (Windows / VS Code)

ZIP을 **압축 해제**한 다음, `main.py`가 있는 `QR_link_check` 폴더를 VS Code에서 엽니다. Python 3.11 또는 3.12 환경을 권장합니다.

VS Code 터미널에서 아래 명령을 한 줄씩 실행하세요. 가상환경 활성화 없이 해당 Python을 직접 실행하므로 PowerShell 실행 정책 변경이 필요 없습니다.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

`py` 명령이 없으면 첫 줄의 `py`를 `python`으로 바꾸세요. `tkinter`는 Windows Python 설치 프로그램의 Tcl/Tk 항목이 필요합니다. 설치 확인은 `python -m tkinter`로 할 수 있습니다. macOS/Linux에서는 `python3 -m venv .venv`, `.venv/bin/python -m pip install -r requirements.txt`, `.venv/bin/python main.py`를 사용합니다. Linux는 배포판의 Tk 패키지가 별도로 필요할 수 있습니다.

추가 설치는 OpenCV 패키지 하나이며 NumPy는 함께 설치됩니다. `opencv-python-headless`는 OpenCV의 별도 영상 창 기능을 뺀 패키지입니다. 사용자 화면은 Tkinter가 담당하므로 이 프로젝트에서 사용할 수 있습니다. `opencv-python`과 중복 설치하지 마세요.

## 2. API 키 없이 먼저 시연하기

1. 화면 위의 **시연 모드**를 체크합니다.
2. **QR 이미지 선택**으로 `samples/01_demo_clear.png`를 엽니다.
3. 추출된 주소를 확인하고 **위협 정보 조회**를 누릅니다.
4. `02_demo_threat.png`, `03_demo_error.png`도 같은 방법으로 실행합니다.
5. **결과 저장**으로 조회 기록을 JSON 파일로 저장할 수 있습니다.

| 샘플 | 담긴 내용 | 기대 결과 |
|---|---|---|
| 01_demo_clear.png | https://clear.example/notice | [시연] 알려진 위협 정보 없음 |
| 02_demo_threat.png | https://phishing.example/login | [시연] 위협 정보 탐지 |
| 03_demo_error.png | https://error.example/timeout | [시연] 조회 실패 |
| 04_plain_text.png | 일반 영어 문장 | URL 형식 안내 |
| 05_live_example.png | https://example.com/ | 실제 모드에서 Google 조회용 입력 |
| 06_no_qr.png | 흰색 이미지 | QR 인식 실패 안내 |

**시연 결과는 직접 만든 고정 응답이며 Google의 실제 판단이 아닙니다.** `.example` 도메인은 설명용입니다. 임의의 주소를 시연 모드에 입력하면 판정을 만들어내지 않고 안내합니다. 시연 모드는 인터넷을 사용하지 않습니다. 05번의 실제 결과는 실행 시점의 API 응답에 따르며 특정 결과를 보장하지 않습니다.

## 3. 실제 외부 API 연결하기

상세 절차는 [API_SETUP.md](docs/API_SETUP.md)를 참고하세요.

1. 본인의 Google Cloud 프로젝트에서 **Safe Browsing API**를 활성화합니다.
2. API 키를 만들고 API 제한을 Safe Browsing API로 설정합니다.
3. 프로그램의 **시연 모드를 해제**합니다.
4. 비밀번호처럼 가려진 API 키 입력창에 키를 붙여 넣습니다.
5. `05_live_example.png`를 선택하거나 검사할 URL을 직접 입력하고 조회합니다.

API 키를 채팅에 보내거나 코드/README/GitHub에 넣지 마세요. 이 프로그램은 키를 파일에 저장하지 않습니다. 환경 변수 `SAFE_BROWSING_API_KEY`가 있으면 입력창 초기값으로 사용합니다.

**실제 모드에서는 전체 URL을 Google에 전송합니다.** 로그인 토큰, 비밀번호 초기화 주소, 개인정보가 들어간 주소는 발표 예제로 사용하지 마세요. 실제 모드는 API 오류가 나더라도 시연 결과로 자동 전환하지 않습니다.

## 4. 결과 해석

- `clear`: Google의 조회 대상 목록에서 일치 항목을 찾지 못했습니다. 안전 인증이 아닙니다.
- `threat`: Google 응답에 알려진 위협 항목이 있습니다. 위험할 가능성을 안내합니다.
- `error`: 입력을 처리하거나 API 조회를 완료하지 못했습니다. 위협 없음이 아닙니다.

오탐·미탐이 있을 수 있습니다. 단축 주소의 최종 목적지, 로그인 후 내용, 새로운 위협을 모두 확인하는 제품은 아닙니다. 결과 저장은 조회 당시의 기록이며 최신 판정으로 재사용하지 않습니다.

## 5. 코드 구성과 공부 순서

| 파일 | 역할 | 먼저 볼 함수 |
|---|---|---|
| main.py | 프로그램 실행 시작 | `run()` 호출 |
| qr_checker/qr_reader.py | 이미지 파일에서 QR 문자열 추출 
| qr_checker/url_tools.py | http(s) 형식과 호스트명 검사 
| qr_checker/api_client.py | Google API 요청·응답·오류 처리 | `lookup_url()`, `parse_response()` |
| qr_checker/service.py | 위 기능 연결 및 시연/실제 구분 | `check_url()` |
| qr_checker/gui.py | Tkinter 화면과 버튼 이벤트 | `run()` 내부 함수들 |
| qr_checker/storage.py | 조회 기록 JSON 저장 | `save_result()` |
| tests/test_core.py | 자동 기능 검증 | unittest 테스트 |

핵심 처리부터 읽고 GUI는 마지막에 읽으세요. API 통신은 상대적으로 느리므로 작업 스레드에서 처리하며, Queue로 결과를 전달하고 `after()`로 메인 스레드가 확인합니다. 이를 통해 조회 중 창이 멈추는 것을 줄입니다. 상세 설명과 질문 대비는 [CODE_GUIDE.md](docs/CODE_GUIDE.md)에 있습니다.

## 6. 테스트

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

제공된 샘플 PNG를 그대로 사용하면 테스트용 추가 라이브러리가 필요 없습니다. 샘플을 다시 생성하려면 아래 명령을 사용하세요.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe make_samples.py
```

테스트는 API 응답을 모의 처리합니다. 실제 API 연결 성공을 의미하지 않습니다. 확인된 범위와 남은 검증은 [VALIDATION.md](docs/VALIDATION.md)에 기록했습니다.

## 7. 자료와 과제 활용

공식 문서 및 GitHub 참고 링크, 구현과의 관계는 [REFERENCES.md](docs/REFERENCES.md)에 정리했습니다. GitHub 코드를 통째로 복사한 프로젝트는 아닙니다. 공개 예제는 QR 인식 함수 사용법 참고 자료이고 API 요청 형식은 Google 공식 문서를 따릅니다.
출처 및 사용한 자료들은 모두 제출했던 기말프로젝트 계획에 있습니다

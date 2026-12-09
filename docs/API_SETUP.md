# Google Safe Browsing API 설정

## 본인 계정에서 해야 할 설정

1. https://console.cloud.google.com/ 에 접속하여 프로젝트를 선택하거나 새로 만듭니다.
2. API 라이브러리에서 `Safe Browsing API` 또는 `Safe Browsing APIs`를 찾아 활성화합니다.
3. API 및 서비스의 사용자 인증 정보에서 API 키를 만듭니다.
4. 해당 키의 API 제한을 Safe Browsing API로 지정합니다. 웹사이트용 HTTP referrer 제한은 이 PC 프로그램과 맞지 않을 수 있습니다.
5. 프로그램 키 입력칸에 붙여 넣고 시연 모드를 해제합니다. 설정 반영 후 조회하세요.

공식 설정 절차: https://developers.google.com/safe-browsing/v4/get-started

키는 생성한 본인이 관리해야 하므로 프로젝트에 키를 넣어 배포하지 않았습니다. API 키 자체를 이 대화에 붙여 넣을 필요가 없습니다.

## 어떤 API를 호출하나?

- 버전: Safe Browsing Lookup API v4
- 메서드: POST
- 엔드포인트: `https://safebrowsing.googleapis.com/v4/threatMatches:find`
- 키: 공식 예제 방식의 `key` 쿼리 매개변수
- 본문: JSON, 한 개 URL과 조회할 위협 유형 전달
- 응답: 빈 객체 `{}`이면 해당 요청에서 일치 항목 없음, `matches`가 있으면 그 내용을 해석
- 통신 시간 제한: 10초

주소를 Google 서버에 전달할 뿐 검사 대상 사이트에 HTTP 요청을 보내지 않습니다. QR 읽기는 로컬 작업입니다. API 리디렉션도 따라가지 않습니다.

## 인증·요금·한도

Safe Browsing API는 공식 문서상 비상업적 용도에 한해 제공되며, 사용료 없이 할당량을 적용합니다. 현재 할당량은 본인의 Cloud 콘솔에서 확인하세요. 상업적 배포는 Web Risk 등 별도 조건을 확인해야 합니다.
https://developers.google.com/safe-browsing/v4/usage-limits

키 설정이 잘못되어도 `알려진 위협 정보 없음`으로 처리하지 않습니다.

| 안내 | 확인할 사항 |
|---|---|
| 키 없음 | 화면에 키 입력, 또는 시연 모드 사용 |
| HTTP 400 / 401 | API 키와 요청 형식 |
| HTTP 403 | API 활성화, 해당 프로젝트 키인지, API 제한 |
| HTTP 429 | 프로젝트 요청 한도 |
| 네트워크 / TLS 실패 | 인터넷 연결, 프록시·인증서 환경 |
| 응답 시간 초과 | 연결 상태 확인 후 다시 조회 |

발표용으로 실제 악성 사이트를 찾아 방문하지 마세요. 먼저 example.com의 조회 완료 여부로 연동을 확인하고, 탐지·오류 화면 설명은 가상 시연 모드를 명확히 표시하여 사용하세요. 최종 발표에서 실제 탐지 사례가 필요하면 공식 테스트 자료를 별도로 확인하고 조회 시각과 실제 응답을 기록하세요.

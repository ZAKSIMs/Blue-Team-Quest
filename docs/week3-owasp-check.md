# OWASP Top 10 점검표 (Blue Team Quest 3주차)

기준: OWASP Top 10:2025 / 판정: 취약 · 양호 · 해당없음 (수정 전 상태 기준)

M번호는 [week3-vuln-list.md](week3-vuln-list.md) 참고

| 항목 | 판정 | 근거 (파일:함수) | 확인 방법 |
|---|---|---|---|
| A01 접근 통제 실패 (SSRF 포함) | 취약 (`search()`는 두 모드 모두) | `app.py` `search()`가 게시글이 아닌 `secrets` 테이블을 검색해, 안전 모드에서도 로그인한 일반 사용자에게 비밀 값이 노출됨. 취약 모드에서는 `download()` 업로드 폴더 밖 파일 읽기, `upload()` 파일 이름을 검증 없이 저장 경로에 사용. 라우트별 로그인·관리자 검사는 붙어 있음. 외부 URL을 요청하는 코드가 없어 SSRF는 해당없음 **`search()` 문제는 M1로 수정 완료.** | grep으로 라우트와 데코레이터 대조, 코드 리뷰. 실행 확인은 ③에서 |
| A02 보안 구성 오류 | 취약 (취약 설정) | `deploy/nginx-btq.conf` 19번 줄 `autoindex on`으로 `/backup/` 목록 노출(V4). `nginx-btq-safe.conf`는 `deny all`로 차단. debug 설정 없음은 양호 | grep으로 autoindex·deny all·debug 검색. 실행 확인은 ③에서 |
| A03 소프트웨어 공급망 실패 | 양호 (개선 권장) | 설치된 패키지 9개(Flask 3.1.3, Werkzeug 3.1.9, Jinja2 3.1.6, gunicorn 23.0.0 등)에 알려진 취약점 없음(2026-12-22 기준). `requirements.txt`가 버전 범위만 지정하고 하위 패키지가 빠져 있어 정확한 버전 고정 권장 | target에서 pip freeze, 그 목록을 pip-audit으로 검사 |
| A04 암호화 실패 | 양호 | `db.py` 계정 생성 시 `generate_password_hash`로 해시 저장, `app.py` `login()`은 `check_password_hash`로 비교, `config.py`는 키·비밀번호를 환경변수에서 읽음. HTTP 평문 통신은 host-only 랩이라 비고로만 기록 | grep으로 password·hash·SECRET_KEY 검색, 코드 리뷰 |
| A05 인젝션 | 취약 (취약 모드) | `app.py` 211번 줄 `search()`가 입력값을 SQL 문자열에 직접 삽입(V2), `post.html` 6번 줄 `post.body \| safe`로 본문을 이스케이프 없이 출력(V3). 안전 모드는 파라미터 바인딩과 자동 이스케이프로 방어. 명령·템플릿 인젝션 함수는 없음 | grep으로 execute·safe·위험 함수 검색, 코드 리뷰. 실행 확인은 ③에서 |
| A06 안전하지 않은 설계 | 취약 (CSRF 방어 부재는 두 모드 모두) | 로그인·글쓰기·업로드 폼에 CSRF 토큰이 없음(OWASP 분류상 A01과도 관련). 확장자 검사 `allowed_file()`은 `app.py` 250번 줄 안전 모드에만 적용(V5). 업로드 크기 2MB 제한은 두 모드 모두 적용되어 양호 **CSRF는 M3로 수정 완료(글쓰기·업로드).** | grep으로 csrf·MAX_CONTENT_LENGTH·allowed_file 검색, 코드 리뷰 |
| A07 인증 실패 | 취약 (취약 모드) | `app.py` 123번 줄 잠금 검사가 `not config.VULN`일 때만 동작해 취약 모드는 로그인 시도 제한이 없음(V1). 안전 모드는 같은 IP+아이디 5회 실패 시 잠금. 로그인 성공·로그아웃 때 `session.clear()`로 세션을 비우는 것은 양호 | grep으로 is_locked·record_fail·session.clear 검색, 코드 리뷰. 실행 확인은 ③에서 |
| A08 소프트웨어·데이터 무결성 실패 | 양호 | 위험한 역직렬화(pickle·yaml·marshal)를 쓰지 않고, 템플릿이 외부 스크립트를 불러오지 않음. 업로드 파일 검증 문제는 A06(V5)에 기록 | grep으로 역직렬화 모듈과 외부 URL·script 태그 검색 |
| A09 보안 로깅·알림 실패 | 취약 (두 모드 모두) | 모든 요청을 JSON으로 남기고 비밀번호를 기록하지 않는 것은 양호. 그러나 설계 문서의 `detail` 필드가 `app.py` `log_request()`에 없어 업로드 파일 이름과 글 본문이 남지 않음. V3·V5 업로드 공격을 로그 내용만으로 구분하기 어려움. 알림 기능은 아직 없음 **로그 누락은 M2로 수정 완료.** | 설계 문서의 로그 항목과 `log_request()` 코드 비교 |
| A10 예외 상황 처리 미흡 | 양호 | `VULN_MODE` 값이 없으면 안전 모드로 동작하고, 키·비밀번호가 없으면 앱이 시작되지 않음(`config.py`). 없는 페이지 요청 시 내부 경로나 코드 노출 없음. 별도 오류 처리 코드는 없고 Flask 기본 처리에 의존 | grep으로 try·except·errorhandler 검색, config.py 확인, 없는 주소를 curl로 요청 |

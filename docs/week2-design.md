# 2주차 설계: 공격 대상 웹앱 (BTQ Board)

- 기간: 2026-12-14 ~ 2026-12-20
- 목표: 로그인과 게시판이 있는 웹앱을 만들고, 의도한 취약점 5개와 FLAG를 심는다. 요청과 로그인 실패를 로그로 남기고, `VULN_MODE`로 취약 모드와 안전 모드를 오간다.
- 왜 취약점을 일부러 만드나: 같은 공격을 두 모드에서 실행해 남는 로그를 비교하고, 3주차 이후 탐지 룰(SIEM)을 만들 재료로 쓰기 위해서다.

---

## 0. 강사님 요구사항과 대응

| 강사님 요구사항 (2주차 퀘스트, 공지) | 이 설계에서 | 섹션 |
|---|---|---|
| ① 로그인과 게시판이 있는 웹앱을 만든다 | `/login`, `/logout`, `/board`, `/board/write`, `/board/<id>` | 3 |
| ② 의도한 취약점과 플래그를 심는다 (산출물: 취약점 5개) | 권장 취약점 5개 그대로: 약한 로그인, SQL 인젝션, 저장형 XSS, 디렉터리 노출, 파일 업로드. 취약점마다 FLAG 1개 | 7 |
| ③ 요청과 로그인 실패를 로그로 남긴다 | 모든 요청 1줄 + `login_fail` 이벤트, JSON 한 줄 로그 | 6 |
| ④ 생성된 코드를 설명할 수 있을 때만 커밋한다 | 기능을 과제 범위로 한정하고, 취약점 하나씩 구현·커밋 | 1, 9 |
| `VULN_MODE` 같은 설정 값으로 취약 모드와 안전 모드를 오간다 | `/etc/btq.env`의 `VULN_MODE=0/1` | 5 |
| 각 취약점이 로그에 다른 흔적을 남겨 탐지 룰 연습에 좋게 | 취약점마다 탐지 포인트(남는 로그)를 따로 정함 | 7 |
| 취약점 목록(위치, 공격 방법, 남는 로그, 고치는 법)을 코드 저장소에 둔다 | `docs/vulns.md` | 7, 9 |
| AI가 막히는 과정을 문제 해결 로그로 남긴다 | `logs/` (주 2건 이상, `_TEMPLATE.md` 양식) | 9 |
| 실습은 개인 PC에서 진행 | target VM(host-only 네트워크)에서만 실행, 공개는 정리 글만 | 1, 2 |

- 공지의 할 일 칸에는 "취약점 3개", 산출물 칸에는 "취약점 5개"로 적혀 있다. 권장 취약점 목록이 5개이므로 **산출물 기준인 5개**로 한다. 일정이 부족하면 V1~V3을 먼저 끝낸다.

## 1. 지켜야 할 규칙

- 웹앱은 target VM(192.168.77.100)에서만 실행한다. host-only 네트워크라 외부에서 접근할 수 없다.
- 공격은 attacker VM(192.168.77.200)에서만 한다.
- 기본값은 안전 모드(`VULN_MODE=0`)다. 취약 모드는 실습할 때만 켠다.
- 실제 비밀번호, API 키, 원본 로그는 커밋하지 않는다. 관리자 비밀번호와 FLAG 값은 VM 안의 env 파일에만 둔다.
- 생성된 코드는 내가 한 줄씩 설명할 수 있을 때만 커밋한다.

## 2. 구성

```mermaid
flowchart LR
  A["attacker<br/>192.168.77.200<br/>curl, 브라우저, hydra"] -- "HTTP :80" --> N
  subgraph T["target 192.168.77.100"]
    N["nginx :80<br/>리버스 프록시<br/>/backup/ 정적 경로"] --> G["gunicorn 127.0.0.1:5000<br/>Flask 앱"]
    G --> D[("SQLite<br/>/opt/btq/data/btq.db")]
    G --> L["/var/log/btq/app.log<br/>(JSON 한 줄 로그)"]
    N --> NL["/var/log/nginx/access.log"]
  end
```

| 구성 요소 | 선택 | 이유 |
|---|---|---|
| 언어/프레임워크 | Python 3 + Flask | 코드가 짧아 한 줄씩 설명하기 쉽다 |
| DB | SQLite | 설치가 필요 없고 파일 하나라 재구성이 쉽다. SQL 인젝션 실습이 가능하다 |
| WAS | gunicorn | Flask 개발 서버는 운영용이 아니다 |
| 웹서버 | nginx (1주차에 설치) | 리버스 프록시와 접근 로그. 디렉터리 노출 실습(autoindex)에도 쓴다 |
| 서비스 관리 | systemd (`btq.service`) | 재부팅 후 자동 실행. `EnvironmentFile`로 모드를 읽는다 |

## 3. 페이지(라우트)

| 경로 | 메서드 | 로그인 필요 | 기능 | 관련 취약점 |
|---|---|---|---|---|
| `/` | GET | X | `/board`로 이동 | |
| `/login` | GET, POST | X | 로그인 | V1 약한 로그인 |
| `/logout` | GET | O | 로그아웃 | |
| `/board` | GET | O | 게시글 목록 | |
| `/board/write` | GET, POST | O | 글쓰기 | V3 저장형 XSS |
| `/board/<id>` | GET | O | 글 보기 | V3 저장형 XSS |
| `/search?q=` | GET | O | 제목 검색 | V2 SQL 인젝션 |
| `/upload` | GET, POST | O | 파일 업로드 | V5 파일 업로드 |
| `/files?name=` | GET | O | 업로드 파일 다운로드 | V5 파일 업로드 |
| `/admin` | GET | 관리자 | 관리자 페이지 (FLAG 1) | V1 |
| `/backup/` | GET | X | nginx가 직접 제공하는 경로 | V4 디렉터리 노출 |

## 4. DB 설계

```sql
CREATE TABLE users (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  username      TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL,          -- werkzeug generate_password_hash
  role          TEXT NOT NULL DEFAULT 'user'   -- 'user' | 'admin'
);

CREATE TABLE posts (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  author     TEXT NOT NULL,
  title      TEXT NOT NULL,
  body       TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE secrets (                  -- V2 SQL 인젝션으로만 꺼낼 수 있는 FLAG
  id   INTEGER PRIMARY KEY,
  flag TEXT NOT NULL
);
```

초기 계정 (설치할 때 자동 생성):

| 아이디 | 역할 | 비밀번호 |
|---|---|---|
| admin | admin | `/etc/btq.env`의 `ADMIN_PASSWORD` (흔한 비밀번호 목록 상위 100개 중 하나로 정함. 레포에는 값을 올리지 않음) |
| user1 | user | `/etc/btq.env`의 `USER1_PASSWORD` |

## 5. 모드 전환 설계

- 설정 파일: `/etc/btq.env` (VM 안에만 있음. 레포에는 `btq.env.example`만 올림)
  ```
  VULN_MODE=0            # 1=취약 모드, 0=안전 모드
  SECRET_KEY=...         # Flask 세션 키
  ADMIN_PASSWORD=...
  USER1_PASSWORD=...
  FLAG_LOGIN=FLAG{...}
  FLAG_SQLI=FLAG{...}
  FLAG_XSS=FLAG{...}
  FLAG_DIR=FLAG{...}
  FLAG_UPLOAD=FLAG{...}
  ```
- `btq.service`가 `EnvironmentFile=/etc/btq.env`로 값을 읽는다.
- 코드에서는 `VULN = os.getenv("VULN_MODE", "0") == "1"` 한 곳에서만 읽고, 취약점마다 `if VULN:`으로 분기한다.
- 전환 방법: `sudo sed -i 's/^VULN_MODE=.*/VULN_MODE=1/' /etc/btq.env && sudo systemctl restart btq`
- V4(디렉터리 노출)는 nginx 설정이라 Flask 분기가 아니라 nginx 설정 파일 두 개를 바꿔 끼운다 (`btq-vuln.conf` / `btq-safe.conf`).
- 모든 페이지 하단에 `MODE: VULN` 또는 `MODE: SAFE`를 표시한다.

## 6. 로그 설계

- 파일: `/var/log/btq/app.log`. 한 줄에 JSON 하나 (SIEM이 읽기 쉬움)
- 모든 요청마다 1줄 (`after_request`), 중요 행동은 `event` 값을 채운다.

| 필드 | 예시 | 설명 |
|---|---|---|
| `ts` | `2026-12-15T10:00:00+09:00` | 시각 (KST, ISO 8601) |
| `ip` | `192.168.77.200` | 클라이언트 IP (nginx의 `X-Real-IP`) |
| `method` | `POST` | |
| `path` | `/login` | |
| `query` | `q=test` | 쿼리 문자열 (최대 500자) |
| `status` | `401` | 응답 코드 |
| `user` | `admin` | 로그인 사용자, 로그인 시도면 입력한 아이디 |
| `event` | `login_fail` | 아래 표 참고, 없으면 `request` |
| `detail` | `{"filename":"a.html"}` | 이벤트별 추가 정보 |
| `ua` | `curl/8.5.0` | User-Agent |
| `mode` | `vuln` | 그 순간의 모드 (두 모드 비교용) |

| event | 언제 | detail |
|---|---|---|
| `login_ok` | 로그인 성공 | |
| `login_fail` | 로그인 실패 | `{"reason":"bad_password"}` |
| `login_locked` | 잠금 상태에서 시도 (안전 모드) | `{"fail_count":5}` |
| `post_create` | 글 작성 | `{"post_id":3,"body_len":120,"body_head":"앞 100자"}` |
| `search` | 검색 | `{"q":"..."}` |
| `upload` | 업로드 | `{"filename":"원래 이름","saved_as":"저장 이름","size":1024}` |
| `download` | 다운로드 | `{"name":"요청한 이름"}` |
| `admin_view` | 관리자 페이지 접근 | |

- 절대 남기지 않는 것: 비밀번호, 세션 쿠키 값, FLAG 값

## 7. 취약점 5개

| ID | 취약점 | 위치 | 취약 모드 | 안전 모드 | FLAG 위치 | 탐지 포인트 |
|---|---|---|---|---|---|---|
| V1 | 약한 로그인 (무차별 대입) | `/login` | 실패 횟수 제한 없음 + admin 비밀번호가 흔한 값 | 같은 IP + 같은 아이디로 5분 안에 5회 실패하면 5분 잠금 | `/admin` 페이지 | 짧은 시간에 같은 IP의 `login_fail`이 많음 |
| V2 | SQL 인젝션 | `/search?q=` | `f"... LIKE '%{q}%'"` 문자열 이어 붙이기 | `... LIKE ?` 파라미터 바인딩 | `secrets` 테이블 | `query`에 `'`, `UNION`, `--`, `SELECT` |
| V3 | 저장형 XSS | `/board/write`, `/board/<id>` | 본문을 `{{ body\|safe }}`로 출력, 로그인 시 HttpOnly 없는 `flag` 쿠키 발급 | 자동 이스케이프 + `HttpOnly` + CSP `script-src 'self'` | `flag` 쿠키 | `post_create`의 본문에 `<script`, `onerror=` |
| V4 | 디렉터리 노출 | nginx `/backup/` | `autoindex on`, `/backup/` 안에 `db_backup_old.sql`, `flag.txt` | `/backup/` 경로 `deny all` (403) | `/backup/flag.txt` | nginx 로그에 `GET /backup/` 200, 이어서 파일 다운로드 |
| V5 | 파일 업로드 (+ 다운로드 경로 조작) | `/upload`, `/files?name=` | 확장자·크기 검사 없음, 원래 파일 이름 그대로 저장, `name`에 `../` 허용 | 허용 확장자(`png, jpg, txt, pdf`) + `secure_filename` + 랜덤 이름 + 2MB 제한 + 경로가 업로드 폴더 안인지 확인 | `/opt/btq/flags/upload_flag.txt` (`../`로만 접근 가능) | `upload`의 위험한 확장자(`.html`, `.php`, `.sh`), `download`의 `name`에 `../` |

- FLAG 형식: `FLAG{btq_<취약점>_<무작위 4자리>}` 예: `FLAG{btq_sqli_7f3a}`
- 각 취약점의 상세(정확한 코드 줄, 공격 방법, 실제 로그, 고치는 법)는 구현 후 `docs/vulns.md`에 적는다.

## 8. 폴더 구조

```
Blue-Team-Quest/
├─ app/
│  ├─ app.py            # 라우트
│  ├─ config.py         # 환경변수 읽기 (VULN_MODE 등)
│  ├─ db.py             # DB 연결, 테이블 생성, 초기 계정
│  ├─ logger.py         # JSON 로그
│  ├─ requirements.txt
│  ├─ templates/        # base.html, login.html, board.html, post.html, write.html, upload.html, admin.html
│  └─ static/
├─ deploy/
│  ├─ btq.service       # systemd
│  ├─ btq.env.example   # 값 없는 예시
│  ├─ nginx-btq-safe.conf
│  └─ nginx-btq-vuln.conf
├─ provision/target.sh  # 위 파일들을 설치하도록 수정
├─ docs/
│  ├─ week2-design.md   # 이 문서
│  └─ vulns.md          # 취약점 목록 (위치, 공격 방법, 남는 로그, 고치는 법)
└─ logs/                # 문제 해결 로그 (주 2건 이상)
```

## 9. 완료 기준

- [ ] attacker VM에서 로그인, 글쓰기, 검색, 업로드가 된다
- [ ] 모든 요청이 `app.log`에 JSON으로 남고 `mode`가 찍힌다
- [ ] 로그인 실패가 `login_fail`로 남는다
- [ ] 취약 모드에서 FLAG 5개를 모두 얻을 수 있다
- [ ] 안전 모드에서 같은 공격이 막히고, 그 차이가 로그에 보인다
- [ ] `vagrant destroy -f && vagrant up`으로 웹앱까지 다시 뜬다
- [ ] `docs/vulns.md`와 문제 해결 로그 2건 이상이 있다

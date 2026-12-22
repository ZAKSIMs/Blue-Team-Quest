# Blue-Team-Quest
AI와 함께 만드는 보안관제 시스템 ( 웹앱 -> SIEM -> ML -> SOAR )

## 실습 랩 실행
필요: VMware Workstation 17 (+ Vagrant VMware Utility), Vagrant 2.4 / 예비: VirtualBox

```powershell
vagrant up            # 랩 전체 생성 (target, attacker)
vagrant ssh attacker  # 공격용 머신 접속
vagrant ssh target    # 공격 대상 서버 접속
vagrant destroy -f    # 랩 전체 삭제
```

구성도: [docs/lab-architecture.md](docs/lab-architecture.md) · 설계: [docs/week2-design.md](docs/week2-design.md)

## 공격 대상 웹앱 (2주차)
로그인·게시판 웹앱(Flask + SQLite)에 의도한 취약점 5종을 심었다.
V1·V2·V3·V5는 `VULN_MODE`로, V4는 nginx 설정 파일 교체로 취약/안전 모드를 전환해, 같은 공격을 두 모드에서 비교한다.

- target VM(192.168.77.100)에서만 실행, 외부 비공개 (host-only 네트워크)
- 모든 요청은 JSON 한 줄 로그(`/var/log/btq/app.log`)로 남는다 — SIEM(5주차) 재료
- 구성: nginx(80) -> gunicorn(127.0.0.1:5000) -> Flask, systemd 서비스(btq)

### 실행 · 모드 전환 (target VM)
```bash
systemctl status btq                                     # 상태 확인
# /etc/btq.env 의 VULN_MODE 를 바꾼 뒤 재시작 (기본값 0 = 안전)
sudo sed -i 's/^VULN_MODE=.*/VULN_MODE=1/' /etc/btq.env   # 1=취약, 0=안전
sudo systemctl restart btq
```

### 취약점 5종
| ID | 취약점 | 안전 모드 방어 |
|---|---|---|
| V1 | 약한 로그인 (무차별 대입) | IP+아이디 5회 실패 시 잠금 |
| V2 | SQL 인젝션 | 파라미터 바인딩 |
| V3 | 저장형 XSS | 자동 이스케이프 + CSP |
| V4 | 디렉터리 노출 (nginx) | 접근 차단 (403) |
| V5 | 파일 업로드 | 확장자 제한 + 안전한 파일명 |

위치·공격 방법·남는 로그·고치는 법: [docs/vulns.md](docs/vulns.md)

## 폴더 구조
| 경로 | 내용 |
|---|---|
| `Vagrantfile` | 랩 정의 (VM 2대, 네트워크) |
| `provision/` | VM 초기 설치 스크립트 |
| `app/` | 공격 대상 웹앱 (Flask) |
| `deploy/` | 배포 설정 (systemd, nginx, env 예시) |
| `docs/` | 구성도·설계·취약점 문서 |
| `logs/` | 문제 해결 로그 (AI가 틀린 지점 기록, 주 2건 이상) |

## 규칙
- 공격은 내 PC 안의 실습 랩에서만 한다.
- 취약점을 넣은 웹앱은 인터넷에 열지 않는다.
- 비밀번호, API 키, 내부 IP, 원본 로그는 커밋하지 않는다.
- 생성된 코드는 내가 설명할 수 있을 때만 커밋한다.

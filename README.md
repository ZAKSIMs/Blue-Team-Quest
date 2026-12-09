# Blue-Team-Quest
AI와 함께 만드는 보안관제 시스템 ( 웹앱 -> SIEM -> ML -> SOAR )

## 실습 랩 실행
필요: VirtualBox 7.2, Vagrant 2.4.9

```powershell
vagrant up            # 랩 전체 생성
vagrant ssh attacker  # 공격용 머신 접속
vagrant destroy -f    # 랩 전체 삭제
```

구성도: [docs/lab-architecture.md](docs/lab-architecture.md)

## 폴더 구조
| 경로 | 내용 |
|---|---|
| `Vagrantfile` | 랩 정의 (VM 2대, 네트워크) |
| `provision/` | VM 초기 설치 스크립트 |
| `docs/` | 구성도·설계 문서 |
| `logs/` | 문제 해결 로그 (AI가 틀린 지점 기록, 주 2건 이상) |

## 규칙
- 공격은 내 PC 안의 실습 랩에서만 한다.
- 취약점을 넣은 웹앱은 인터넷에 열지 않는다.
- 비밀번호, API 키, 내부 IP, 원본 로그는 커밋하지 않는다.

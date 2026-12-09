#!/usr/bin/env bash
# 공격용 머신 초기 설정 (vagrant up 때 자동 실행)
# 공격은 랩 내부(192.168.77.0/24)에서만 한다
set -euo pipefail

apt-get update -y
# nmap: 포트 스캔 / curl: HTTP 요청 / 나머지 도구는 필요한 주차에 추가
apt-get install -y nmap curl

echo "[attacker] 기본 도구 설치 완료"

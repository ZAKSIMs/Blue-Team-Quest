#!/usr/bin/env bash
# 공격 대상 서버 초기 설정 (vagrant up 때 자동 실행)
set -euo pipefail

apt-get update -y
# nginx: 웹서버 / 이번 주는 기본 페이지만 확인, 2~4주차에 웹앱을 올린다
apt-get install -y nginx
systemctl enable --now nginx

echo "[target] nginx 설치 완료: http://192.168.77.100"

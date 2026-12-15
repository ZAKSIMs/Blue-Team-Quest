# 요청 로그: 한 줄에 JSON 하나 (SIEM이 바로 읽을 수 있는 형식)
# 비밀번호, 세션 쿠키 값은 절대 남기지 않는다.
import json
import logging
import os
from datetime import datetime

LOG_PATH = os.getenv("BTQ_LOG", "/var/log/btq/app.log")

_logger = logging.getLogger("btq")
_logger.setLevel(logging.INFO)
_handler = logging.FileHandler(LOG_PATH, encoding="utf-8")
_handler.setFormatter(logging.Formatter("%(message)s"))  # 메시지(JSON)만 그대로 쓰기
_logger.addHandler(_handler)
_logger.propagate = False  # gunicorn 화면에 중복 출력하지 않기


def write(record):
    """시각(ts)을 맨 앞에 붙여 JSON 한 줄로 기록한다."""
    line = {"ts": datetime.now().astimezone().isoformat(timespec="seconds"), **record}
    # ensure_ascii=False: 한글을 \uXXXX 대신 그대로 남김
    _logger.info(json.dumps(line, ensure_ascii=False))

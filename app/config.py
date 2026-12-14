# 설정 값 읽기
# 비밀번호·세션 키는 레포에 넣지 않고, target VM의 /etc/btq.env 에서 환경변수로 받는다.
import os

# 세션 쿠키 서명용 키 (없으면 바로 에러가 나도록 os.environ[...] 사용)
SECRET_KEY = os.environ["SECRET_KEY"]

# SQLite DB 파일 위치
DB_PATH = os.getenv("BTQ_DB", "/opt/btq/data/btq.db")

# 처음 실행할 때 만들 계정의 비밀번호
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]
USER1_PASSWORD = os.environ["USER1_PASSWORD"]

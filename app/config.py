# 설정 값 읽기
# 비밀번호·세션 키는 레포에 넣지 않고, target VM의 /etc/btq.env 에서 환경변수로 받는다.
import os

# 세션 쿠키 서명용 키 (없으면 바로 에러가 나도록 os.environ[...] 사용)
SECRET_KEY = os.environ["SECRET_KEY"]

# 취약 모드 스위치: VULN_MODE=1 이면 취약 모드, 그 외(0, 값 없음)는 안전 모드
# 값이 없을 때 안전 모드가 되도록 기본값을 "0"으로 둔다.
VULN = os.getenv("VULN_MODE", "0") == "1"
MODE = "vuln" if VULN else "safe"

# SQLite DB 파일 위치
DB_PATH = os.getenv("BTQ_DB", "/opt/btq/data/btq.db")

# 처음 실행할 때 만들 계정의 비밀번호
ADMIN_PASSWORD = os.environ["ADMIN_PASSWORD"]
USER1_PASSWORD = os.environ["USER1_PASSWORD"]

# 업로드 폴더(절대 경로)와 크기 상한
UPLOAD_FOLDER = os.getenv("BTQ_UPLOAD", "/opt/btq/data/uploads")
MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2MB

# BTQ Board: 2주차 공격 대상 웹앱 (4단계: 로그인 + 게시판 + 로그 + VULN_MODE 스위치, 아직 취약점 없음)
import os
import secrets
import uuid
from functools import wraps
from urllib.parse import unquote_plus

from flask import Flask, abort, flash, g, redirect, render_template, request, send_file, session, url_for
from werkzeug.security import check_password_hash
from werkzeug.utils import secure_filename

import config
import logger
from db import close_db, get_db, init_db

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
app.teardown_appcontext(close_db)  # 요청이 끝날 때마다 DB 연결 닫기

init_db()  # 앱이 뜰 때 테이블·기본 계정 준비

os.makedirs(config.UPLOAD_FOLDER, exist_ok=True)  # 업로드 폴더 준비
app.config["MAX_CONTENT_LENGTH"] = config.MAX_CONTENT_LENGTH  # 업로드 크기 상한

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "txt", "pdf"}  # 안전 모드 허용 확장자


def allowed_file(filename):
    """확장자가 허용 목록에 있는지 확인 (안전 모드용)."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@app.context_processor
def inject_mode():
    """모든 템플릿에서 {{ mode }}로 현재 모드를 쓸 수 있게 한다 (화면 하단 표시용)."""
    return {"mode": config.MODE, "vuln": config.VULN}


def client_ip():
    """nginx가 넣어 준 진짜 클라이언트 IP.
    Flask는 nginx 뒤에 있어서 request.remote_addr은 항상 127.0.0.1이다.
    X-Real-IP는 nginx가 매번 덮어쓰므로 공격자가 헤더로 위조할 수 없다."""
    return request.headers.get("X-Real-IP", request.remote_addr)


@app.before_request
def check_csrf():
    """글쓰기·업로드 요청의 CSRF 토큰이 세션 값과 같은지 확인한다."""
    if request.method == "POST" and request.endpoint in ("write", "upload") and "username" in session:
        token = session.get("csrf_token")
        if not token or request.form.get("csrf_token") != token:
            g.log_event = "csrf_fail"
            abort(400)

@app.after_request
def log_request(response):
    """모든 요청이 끝날 때 한 줄씩 기록 (공지 ③: 요청을 로그로 남긴다)."""
    logger.write({
        "ip": client_ip(),
        "method": request.method,
        "path": request.path,
        # 디코딩한 쿼리 (%27 -> ') : 탐지 룰이 인코딩 방식에 속지 않도록
        "query": unquote_plus(request.query_string.decode("utf-8", "replace"))[:500],
        "status": response.status_code,
        # 로그인 시도면 입력한 아이디, 아니면 세션의 사용자
        "user": g.get("log_user") or session.get("username", ""),
        "event": g.get("log_event", "request"),
        "detail": g.get("log_detail", {}),
        "ua": request.headers.get("User-Agent", "")[:200],
        # 이 요청이 어느 모드에서 처리됐는지: 같은 공격을 두 모드에서 비교하는 기준
        "mode": config.MODE,
        
    })
    # V3 안전 모드: CSP로 인라인·외부 스크립트 차단 (XSS 2차 방어)
    if not config.VULN:
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'"
    return response


def login_required(view):
    """로그인하지 않았으면 로그인 페이지로 보내는 데코레이터."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper

def admin_required(view):
    """관리자(role=admin)만 통과시키는 데코레이터."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "username" not in session or session.get("role") != "admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapper

def is_locked(ip, username):
    """안전 모드: 같은 IP+아이디가 5분 안에 5회 실패했는지 SQLite로 확인."""
    row = get_db().execute(
        """
        SELECT COUNT(*) AS cnt FROM login_attempts
        WHERE ip = ? AND username = ?
          AND attempted_at > datetime('now', 'localtime', '-5 minutes')
        """,
        (ip, username),
    ).fetchone()
    return row["cnt"] >= 5


def record_fail(ip, username):
    """로그인 실패를 SQLite에 기록 (gunicorn 워커끼리 공유)."""
    db = get_db()
    db.execute("INSERT INTO login_attempts (ip, username) VALUES (?, ?)", (ip, username))
    db.commit()

@app.route("/")
def index():
    return redirect(url_for("board"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT username, password_hash, role FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        ip = client_ip()
        g.log_user = username[:50]
        # 안전 모드: 너무 많이 실패했으면 잠금
        if not config.VULN and is_locked(ip, username):
            g.log_event = "login_locked"
            flash("로그인 시도가 너무 많습니다. 5분 후에 다시 시도하세요.")
            return render_template("login.html"), 429
        if user and check_password_hash(user["password_hash"], password):
            g.log_event = "login_ok"
            session.clear()
            session["username"] = user["username"]
            session["role"] = user["role"]
            session["csrf_token"] = secrets.token_hex(32)
            resp = redirect(url_for("board"))
            if config.VULN:
                # V3: HttpOnly 없는 FLAG 쿠키 → JS(document.cookie)로 훔칠 수 있음
                resp.set_cookie("flag_xss", "FLAG{stored_xss_cookie}", httponly=False, samesite="Lax")
            return resp
        g.log_event = "login_fail"  # 공지 ③: 로그인 실패를 로그로 남긴다
        if not config.VULN:
            record_fail(ip, username)  # 안전 모드에서만 실패 기록 (잠금용)
        # 아이디가 없는지, 비밀번호가 틀렸는지 구분하지 않고 같은 메시지
        flash("아이디 또는 비밀번호가 올바르지 않습니다.")
        return render_template("login.html"), 401
    return render_template("login.html")

@app.route("/admin")
@login_required
@admin_required
def admin():
    return render_template("admin.html")

@app.route("/logout")
def logout():
    g.log_user = session.get("username", "")  # 세션을 지우기 전에 누가 로그아웃했는지 기억
    g.log_event = "logout"
    session.clear()
    return redirect(url_for("login"))


@app.route("/board")
@login_required
def board():
    posts = get_db().execute(
        "SELECT id, author, title, created_at FROM posts ORDER BY id DESC"
    ).fetchall()
    return render_template("board.html", posts=posts)


@app.route("/board/write", methods=["GET", "POST"])
@login_required
def write():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        body = request.form.get("body", "").strip()
        if not title or not body:
            flash("제목과 내용을 입력하세요.")
            return render_template("write.html"), 400
        g.log_event = "post_create"  # V3: 글 작성을 로그에 남김
        g.log_user = session.get("username", "")
        db = get_db()
        cur = db.execute(
            "INSERT INTO posts (author, title, body) VALUES (?, ?, ?)",
            (session["username"], title, body),
        )
        db.commit()
        g.log_detail = {"post_id": cur.lastrowid, "body_len": len(body), "body_head": body[:100]}
        return redirect(url_for("post", post_id=cur.lastrowid))
    return render_template("write.html")


@app.route("/board/<int:post_id>")
@login_required
def post(post_id):
    row = get_db().execute(
        "SELECT id, author, title, body, created_at FROM posts WHERE id = ?",
        (post_id,),
    ).fetchone()
    if row is None:
        abort(404)
    return render_template("post.html", post=row)

@app.route("/search")
@login_required
def search():
    q = request.args.get("q", "")
    g.log_event = "search"
    g.log_user = session.get("username", "")

    db = get_db()
    if config.VULN:
        # 취약: 사용자 입력을 쿼리 문자열에 그대로 이어붙인다.
        # ' OR 1=1 -- 같은 입력으로 전체 행을 뽑을 수 있다.
        query = f"SELECT title FROM posts WHERE title LIKE '%{q}%'"
        rows = db.execute(query).fetchall()
    else:
        # 안전: 파라미터가 값으로만 전달되어 코드 주입이 불가능하다.
        rows = db.execute(
            "SELECT title FROM posts WHERE title LIKE ?",
            (f"%{q}%",),
        ).fetchall()

    return render_template("search.html", q=q, rows=rows)


@app.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    if request.method == "POST":
        g.log_event = "upload"
        g.log_user = session.get("username", "")

        if "file" not in request.files:
            flash("파일이 없습니다.")
            return redirect(request.url)

        file = request.files["file"]
        if file.filename == "":
            flash("파일명이 비어 있습니다.")
            return redirect(request.url)

        g.log_detail = {"filename": file.filename[:200]}
        if config.VULN:
            # 취약: 확장자·경로 검증 없이 사용자가 보낸 이름 그대로 저장
            # ../../ 같은 path traversal 이 가능하다.
            filename = file.filename
            save_path = os.path.join(config.UPLOAD_FOLDER, filename)
            # 상위 디렉터리까지 만들어 준다 (취약 동작)
            os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
            file.save(save_path)
            flash(f"업로드 완료: {filename}")
        else:
            # 안전: 확장자 화이트리스트 + secure_filename + 랜덤 prefix
            if not allowed_file(file.filename):
                flash("허용되지 않는 확장자입니다.")
                return redirect(request.url)
            safe_name = secure_filename(file.filename)
            filename = f"{uuid.uuid4().hex}_{safe_name}"
            file.save(os.path.join(config.UPLOAD_FOLDER, filename))
            flash(f"업로드 완료: {filename}")

        g.log_detail["saved_as"] = filename
        return redirect(url_for("upload"))

    return render_template("upload.html")


@app.route("/download")
@login_required
def download():
    """
    파일 다운로드.
    취약 모드에서는 send_from_directory 를 쓰지 않고
    직접 경로를 열어 path traversal 이 통하게 한다.
    """
    filename = request.args.get("file", "")
    g.log_event = "download"
    g.log_user = session.get("username", "")

    if not filename:
        abort(400)

    if config.VULN:
        # 취약: 사용자 입력을 그대로 join → ../ 로 상위 디렉터리 접근 가능
        # 예: /download?file=../../backup/flag.txt
        path = os.path.join(config.UPLOAD_FOLDER, filename)
        # 실제 파일이 존재하는지만 확인하고 그대로 전송
        if not os.path.isfile(path):
            abort(404)
        return send_file(path, as_attachment=True)
    else:
        # 안전: 파일명만 허용하고 업로드 폴더 밖으로 나가지 못하게 함
        safe_name = secure_filename(filename)
        path = os.path.join(config.UPLOAD_FOLDER, safe_name)
        if not os.path.isfile(path):
            abort(404)
        # realpath 로 한 번 더 검증
        if not os.path.realpath(path).startswith(os.path.realpath(config.UPLOAD_FOLDER)):
            abort(403)
        return send_file(path, as_attachment=True)
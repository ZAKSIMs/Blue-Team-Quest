# BTQ Board: 2주차 공격 대상 웹앱 (2단계: 로그인 + 게시판 뼈대, 아직 취약점·로그·모드 없음)
from functools import wraps

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

import config
from db import close_db, get_db, init_db

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
app.teardown_appcontext(close_db)  # 요청이 끝날 때마다 DB 연결 닫기

init_db()  # 앱이 뜰 때 테이블·기본 계정 준비


def login_required(view):
    """로그인하지 않았으면 로그인 페이지로 보내는 데코레이터."""
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapper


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
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["username"] = user["username"]
            session["role"] = user["role"]
            return redirect(url_for("board"))
        # 아이디가 없는지, 비밀번호가 틀렸는지 구분하지 않고 같은 메시지
        flash("아이디 또는 비밀번호가 올바르지 않습니다.")
        return render_template("login.html"), 401
    return render_template("login.html")


@app.route("/logout")
def logout():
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
        db = get_db()
        cur = db.execute(
            "INSERT INTO posts (author, title, body) VALUES (?, ?, ?)",
            (session["username"], title, body),
        )
        db.commit()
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

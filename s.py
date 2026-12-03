from flask import Flask, request, redirect, url_for, session, send_from_directory
import sqlite3
import os
from datetime import datetime
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "f8Kx2#pQ9!vLm7@zR4$wN6&tY1^hB3*eJ5"
DB = "site.db"
ADMIN_PASSWORD = "Admin@2024"   # رمز پنل ادمین قبلی
DEV_PASSWORD = "835556"         # رمز مخفی برنامه‌نویس (جدید)
UPLOAD_FOLDER = "uploads"
ALLOWED_EXT = {"png", "jpg", "jpeg", "gif", "webp"}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


# ================= دیتابیس =================
def init_db():
    conn = sqlite3.connect(DB)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            password TEXT NOT NULL,
            photo TEXT,
            created_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            address TEXT NOT NULL,
            details TEXT NOT NULL,
            admin_reply TEXT,
            status TEXT DEFAULT 'در انتظار',
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    conn.commit()
    conn.close()


def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def allowed_file(fname):
    return "." in fname and fname.rsplit(".", 1)[1].lower() in ALLOWED_EXT


# ================= استایل مشترک =================
def base_style():
    return """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;700&display=swap');
      * { box-sizing: border-box; font-family: 'Vazirmatn', Tahoma, sans-serif; margin: 0; padding: 0; }
      body { margin: 0; padding: 0; transition: background 0.3s, color 0.3s; overflow-x: hidden; }
      body.light { background: #f6f8fa; color: #24292f; }
      body.dark  { background: #0d1117; color: #c9d1d9; }

      .hero-bg {
        position: fixed;
        top: 0; left: 0; width: 100%; height: 100%;
        z-index: -1;
        background-image: url('/static/a.jpg');
        background-size: cover;
        background-position: center;
        background-repeat: no-repeat;
        transition: opacity 0.3s;
      }
      body.dark .hero-bg { opacity: 0.5; }
      body.light .hero-bg { opacity: 0.85; }

      .top-header {
        position: fixed;
        top: 1cm; left: 1cm; right: 1cm;
        height: 60px;
        display: flex; align-items: center; justify-content: space-between;
        padding: 0 20px; border-radius: 12px;
        backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);
        z-index: 100;
      }
      body.light .top-header { background: rgba(255, 255, 255, 0.7); border: 1px solid rgba(0,0,0,0.1); box-shadow: 0 4px 15px rgba(0,0,0,0.05); }
      body.dark .top-header { background: rgba(22, 27, 34, 0.7); border: 1px solid rgba(255,255,255,0.1); box-shadow: 0 4px 15px rgba(0,0,0,0.5); }

      .nav-links { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
      .nav-links a, .btn {
        text-decoration: none; font-size: 14px; font-weight: 700;
        padding: 8px 16px; border-radius: 8px; transition: all 0.2s ease;
        cursor: pointer; border: none; display: inline-block;
      }
      body.light .nav-links a, body.light .btn { color: #24292f; background: rgba(0,0,0,0.05); }
      body.light .nav-links a:hover, body.light .btn:hover { background: rgba(0,0,0,0.1); }
      body.dark .nav-links a, body.dark .btn { color: #c9d1d9; background: rgba(255,255,255,0.05); }
      body.dark .nav-links a:hover, body.dark .btn:hover { background: rgba(255,255,255,0.1); }

      .btn-green { background: #2ea043 !important; color: #fff !important; }
      .btn-green:hover { background: #238636 !important; }
      .btn-danger { background: #da3633 !important; color: #fff !important; }
      .btn-danger:hover { background: #b62324 !important; }
      .btn-gray { background: #6e7681 !important; color: #fff !important; }
      
      /* دکمه قرمز درخشان برای برنامه‌نویس */
      .btn-red-glow { 
        background: #ff0000 !important; color: #fff !important; 
        box-shadow: 0 0 10px rgba(255,0,0,0.5); border: 1px solid #ff4444;
      }
      .btn-red-glow:hover { background: #cc0000 !important; box-shadow: 0 0 15px rgba(255,0,0,0.8); }

      .content-wrapper {
        padding: 2.5cm 1cm 1cm 1cm;
        display: flex; justify-content: center; align-items: flex-start;
        min-height: 100vh;
      }

      .glass-card {
        width: 100%; max-width: 800px;
        padding: 24px; border-radius: 16px;
        backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
        margin-bottom: 20px;
      }
      body.light .glass-card { background: rgba(255, 255, 255, 0.85); border: 1px solid rgba(0,0,0,0.1); box-shadow: 0 8px 32px rgba(0,0,0,0.1); }
      body.dark .glass-card { background: rgba(22, 27, 34, 0.85); border: 1px solid rgba(255,255,255,0.1); box-shadow: 0 8px 32px rgba(0,0,0,0.5); }

      h1 { font-size: 24px; margin-bottom: 20px; font-weight: 700; text-align: center; }
      h3 { font-size: 18px; margin-bottom: 10px; }
      
      input, textarea, select {
        width: 100%; padding: 12px; margin-bottom: 16px; border-radius: 8px;
        border: 1px solid rgba(128,128,128,0.3); font-size: 14px;
        background: transparent; color: inherit; transition: border-color 0.2s;
      }
      input:focus, textarea:focus, select:focus { outline: none; border-color: #58a6ff; }
      body.light input, body.light textarea, body.light select { background: rgba(255,255,255,0.6); }
      body.dark input, body.dark textarea, body.dark select { background: rgba(0,0,0,0.3); }
      textarea { resize: vertical; min-height: 100px; }
      
      .badge { display: inline-block; padding: 4px 12px; border-radius: 20px; font-size: 12px; font-weight: bold; margin-bottom: 10px; }
      .badge-wait { background: #d29922; color: #fff; }
      .badge-ok { background: #2ea043; color: #fff; }
      .badge-no { background: #da3633; color: #fff; }

      .request-item { border-bottom: 1px solid rgba(128,128,128,0.2); padding: 16px 0; }
      .request-item:last-child { border-bottom: none; }
      .empty { text-align: center; opacity: 0.6; padding: 20px; }
      .profile-pic { width: 40px; height: 40px; border-radius: 50%; object-fit: cover; border: 2px solid #58a6ff; }
      .user-info { display: flex; align-items: center; gap: 10px; font-size: 14px; font-weight: bold; }
      .reply-box { margin-top: 10px; padding: 12px; border-radius: 8px; background: rgba(88, 166, 255, 0.1); border-right: 3px solid #58a6ff; font-size: 14px; }
      .actions { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 12px; }
      .actions a, .actions button { padding: 6px 12px; font-size: 13px; border-radius: 6px; text-decoration: none; color: #fff; cursor: pointer; border: none; }
      .msg { padding: 12px; border-radius: 8px; margin-bottom: 16px; text-align: center; font-size: 14px; }
      .msg-err { background: rgba(218, 54, 51, 0.2); color: #ff7b72; border: 1px solid rgba(218, 54, 51, 0.4); }
      .msg-ok { background: rgba(46, 160, 67, 0.2); color: #3fb950; border: 1px solid rgba(46, 160, 67, 0.4); }
      
      label { font-size: 14px; opacity: 0.8; display: block; margin-bottom: 4px; }
    </style>
    """


def badge(status):
    if status == "انجام شد":
        return f'<span class="badge badge-ok">{status}</span>'
    if status == "رد شد":
        return f'<span class="badge badge-no">{status}</span>'
    return f'<span class="badge badge-wait">{status}</span>'


# ================= قالب اصلی =================
def page(title, body_content):
    theme = session.get("theme", "dark")
    lang = session.get("lang", "fa")
    font = session.get("font", "16")
    direction = "rtl" if lang == "fa" else "ltr"
    
    user_html = ""
    if session.get("user_id"):
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE id=?", (session["user_id"],)).fetchone()
        conn.close()
        if user:
            img = f'/uploads/{user["photo"]}' if user["photo"] else ""
            pic = f'<img src="{img}" class="profile-pic">' if img else '<div class="profile-pic" style="background:#58a6ff;display:flex;align-items:center;justify-content:center;color:#fff;">?</div>'
            user_html = f'<div class="user-info">{pic} {user["name"]}</div>'
    else:
        user_html = '<div style="font-size:12px; opacity:0.7;">مهمان</div>'

    # 👈 دکمه قرمز مخصوص برنامه‌نویس اضافه شد
    dev_btn = '<a href="/dev-login" class="btn-red-glow">💻 پاسخ به بقیه (برنامه‌نویس)</a>'

    html = f"""
    <!DOCTYPE html>
    <html lang="{lang}" dir="{direction}">
    <head>
      <meta charset="UTF-8">
      <meta name="viewport" content="width=device-width, initial-scale=1.0">
      <title>{title}</title>
      {base_style()}
      <style>body {{ font-size: {font}px; }}</style>
    </head>
    <body class="{theme}">
      <div class="hero-bg"></div>

      <header class="top-header">
        <div class="nav-links" style="flex: 1;">
          <a href="/" style="font-size: 16px;">🏠 خانه</a>
          <a href="/submit">📝 ثبت درخواست</a>
          <a href="/my-requests">📋 درخواست‌های شما</a>
          <a href="/all-requests">🌍 بقیه</a>
        </div>
        <div class="nav-links">
          {user_html}
          {dev_btn}
          <a href="/settings">⚙️ تنظیمات</a>
          {f'<a href="/logout" class="btn-danger">🚪 خروج</a>' if session.get('user_id') else '<a href="/register">👤 ثبت‌نام</a>'}
        </div>
      </header>

      <div class="content-wrapper">
        <div class="glass-card">
          {body_content}
        </div>
      </div>
    </body>
    </html>
    """
    return html


# ================= صفحه اصلی =================
@app.route("/")
def index():
    body = """
    <h1>به سایت درخواست‌ها خوش آمدید</h1>
    <p style="text-align:center; opacity:0.8; line-height: 1.8;">
      اینجا می‌توانید درخواست‌های خود را ثبت کنید و پاسخ برنامه‌نویس را دریافت کنید.
      برای شروع، از منوی بالا استفاده کنید.
    </p>
    """
    return page("صفحه اصلی", body)


# ================= ثبت‌نام =================
@app.route("/register", methods=["GET", "POST"])
def register():
    msg = ""
    if request.method == "POST":
        phone = request.form.get("phone", "").strip()
        name = request.form.get("name", "").strip()
        password = request.form.get("password", "").strip()
        photo = request.files.get("photo")

        if not (phone and name and password):
            msg = '<div class="msg msg-err">شماره، نام و رمز عبور اجباری هستند!</div>'
        else:
            filename = None
            if photo and photo.filename and allowed_file(photo.filename):
                filename = secure_filename(f"{phone}_{photo.filename}")
                photo.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
            conn = get_db()
            try:
                conn.execute(
                    "INSERT INTO users (phone, name, password, photo, created_at) VALUES (?, ?, ?, ?, ?)",
                    (phone, name, password, filename, datetime.now().strftime("%Y-%m-%d %H:%M"))
                )
                conn.commit()
                user_id = conn.execute("SELECT id FROM users WHERE phone=?", (phone,)).fetchone()["id"]
                conn.close()
                session["user_id"] = user_id
                return redirect(url_for("index"))
            except sqlite3.IntegrityError:
                conn.close()
                msg = '<div class="msg msg-err">این شماره قبلاً ثبت شده است!</div>'

    body = f"""
    <h1>👤 ثبت‌نام</h1>
    {msg}
    <form method="POST" enctype="multipart/form-data">
      <input type="text" name="phone" placeholder="شماره (اجباری)" required>
      <input type="text" name="name" placeholder="نام (اجباری)" required>
      <input type="password" name="password" placeholder="رمز عبور (اجباری)" required>
      <label>عکس (اختیاری):</label>
      <input type="file" name="photo" accept="image/*">
      <button class="btn btn-green" type="submit" style="width:100%; padding:12px;">ثبت‌نام</button>
    </form>
    """
    return page("ثبت‌نام", body)


# ================= ثبت درخواست =================
@app.route("/submit", methods=["GET", "POST"])
def submit():
    if not session.get("user_id"):
        return redirect(url_for("register"))

    msg = ""
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        address = request.form.get("address", "").strip()
        details = request.form.get("details", "").strip()
        if not (title and address and details):
            msg = '<div class="msg msg-err">همه فیلدها اجباری هستند!</div>'
        else:
            conn = get_db()
            conn.execute(
                "INSERT INTO requests (user_id, title, address, details, created_at) VALUES (?, ?, ?, ?, ?)",
                (session["user_id"], title, address, details, datetime.now().strftime("%Y-%m-%d %H:%M"))
            )
            conn.commit()
            conn.close()
            return redirect(url_for("my_requests"))

    body = f"""
    <h1>📝 ثبت درخواست</h1>
    {msg}
    <form method="POST">
      <input type="text" name="title" placeholder="عنوان درخواست" required>
      <input type="text" name="address" placeholder="آدرس" required>
      <textarea name="details" placeholder="جزئیات درخواست..." required></textarea>
      <button class="btn btn-green" type="submit" style="width:100%; padding:12px;">ارسال درخواست</button>
    </form>
    """
    return page("ثبت درخواست", body)


# ================= درخواست‌های شما =================
@app.route("/my-requests")
def my_requests():
    if not session.get("user_id"):
        return redirect(url_for("register"))

    conn = get_db()
    rows = conn.execute("SELECT * FROM requests WHERE user_id=? ORDER BY id DESC", (session["user_id"],)).fetchall()
    conn.close()

    cards = ""
    for r in rows:
        reply = f'<div class="reply-box">📩 <b>پاسخ برنامه‌نویس:</b><br>{r["admin_reply"]}</div>' if r["admin_reply"] else ""
        cards += f"""
        <div class="request-item">
          {badge(r['status'])}
          <h3>{r['title']}</h3>
          <p>📍 <b>آدرس:</b> {r['address']}</p>
          <p>📝 <b>جزئیات:</b> {r['details']}</p>
          <small style="opacity:0.6;">🕒 {r['created_at']}</small>
          {reply}
        </div>
        """
    if not rows:
        cards = '<p class="empty">هنوز درخواستی ثبت نکرده‌اید.</p>'

    body = f"""
    <h1>📋 درخواست‌های شما</h1>
    <div style="margin-top:20px;">{cards}</div>
    """
    return page("درخواست‌های شما", body)


# ================= درخواست‌های بقیه =================
@app.route("/all-requests")
def all_requests():
    conn = get_db()
    rows = conn.execute("""
        SELECT r.*, u.name AS user_name, u.photo AS user_photo
        FROM requests r JOIN users u ON r.user_id = u.id
        ORDER BY r.id DESC
    """).fetchall()
    conn.close()

    cards = ""
    for r in rows:
        pic = f'/uploads/{r["user_photo"]}' if r["user_photo"] else ""
        avatar = f'<img src="{pic}" class="profile-pic" style="width:30px;height:30px;">' if pic else ""
        reply = f'<div class="reply-box">📩 <b>پاسخ برنامه‌نویس:</b><br>{r["admin_reply"]}</div>' if r["admin_reply"] else ""
        cards += f"""
        <div class="request-item">
          {badge(r['status'])}
          <div class="user-info" style="margin-bottom:8px;">{avatar} <strong>{r['user_name']}</strong></div>
          <h3>{r['title']}</h3>
          <p>📍 <b>آدرس:</b> {r['address']}</p>
          <p>📝 <b>جزئیات:</b> {r['details']}</p>
          <small style="opacity:0.6;">🕒 {r['created_at']}</small>
          {reply}
        </div>
        """
    if not rows:
        cards = '<p class="empty">هنوز درخواستی ثبت نشده است.</p>'

    body = f"""
    <h1>🌍 درخواست‌های بقیه</h1>
    <div style="margin-top:20px;">{cards}</div>
    """
    return page("درخواست‌های بقیه", body)


# ================= تنظیمات =================
@app.route("/settings", methods=["GET", "POST"])
def settings():
    if request.method == "POST":
        session["theme"] = request.form.get("theme", "dark")
        session["lang"] = request.form.get("lang", "fa")
        session["font"] = request.form.get("font", "16")
        return redirect(url_for("index"))

    theme = session.get("theme", "dark")
    lang = session.get("lang", "fa")
    font = session.get("font", "16")

    def sel(v, cur):
        return "selected" if v == cur else ""

    body = f"""
    <h1>⚙️ تنظیمات</h1>
    <form method="POST">
      <label>تم:</label>
      <select name="theme">
        <option value="dark" {sel('dark', theme)}>سیاه 🌙 (پیش‌فرض)</option>
        <option value="light" {sel('light', theme)}>روشن ☀️</option>
      </select>

      <label>زبان:</label>
      <select name="lang">
        <option value="fa" {sel('fa', lang)}>فارسی 🇮🇷</option>
        <option value="en" {sel('en', lang)}>English 🇬🇧</option>
      </select>

      <label>اندازه فونت:</label>
      <select name="font">
        <option value="14" {sel('14', font)}>کوچک</option>
        <option value="16" {sel('16', font)}>متوسط</option>
        <option value="18" {sel('18', font)}>بزرگ</option>
        <option value="20" {sel('20', font)}>خیلی بزرگ</option>
      </select>

      <button class="btn btn-green" type="submit" style="width:100%; padding:12px;">ذخیره تنظیمات</button>
    </form>
    """
    return page("تنظیمات", body)


# ================= خروج =================
@app.route("/logout")
def logout():
    session.pop("user_id", None)
    return redirect(url_for("index"))


# ================= فایل‌های آپلود =================
@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)


# ================= ورود برنامه‌نویس (رمز 835556) =================
@app.route("/dev-login", methods=["GET", "POST"])
def dev_login():
    msg = ""
    if request.method == "POST":
        if request.form.get("password") == DEV_PASSWORD:
            session["dev_admin"] = True
            return redirect(url_for("dev_panel"))
        msg = '<div class="msg msg-err">رمز اشتباه است!</div>'

    body = f"""
    <h1 style="color: #ff4444;">🔐 ورود برنامه‌نویس</h1>
    {msg}
    <form method="POST">
      <input type="password" name="password" placeholder="رمز عبور ویژه" required style="border-color: #ff4444;">
      <button class="btn btn-red-glow" type="submit" style="width:100%; padding:12px;">ورود به پنل</button>
    </form>
    """
    return page("ورود برنامه‌نویس", body)


# ================= پنل پاسخ به بقیه (برنامه‌نویس) =================
@app.route("/dev-panel")
def dev_panel():
    if not session.get("dev_admin"):
        return redirect(url_for("dev_login"))

    conn = get_db()
    rows = conn.execute("""
        SELECT r.*, u.name AS user_name, u.phone AS user_phone
        FROM requests r JOIN users u ON r.user_id = u.id
        ORDER BY r.id DESC
    """).fetchall()
    conn.close()

    cards = ""
    for r in rows:
        reply = f'<div class="reply-box">📩 پاسخ فعلی: {r["admin_reply"]}</div>' if r["admin_reply"] else ""
        cards += f"""
        <div class="request-item" style="border-right: 4px solid #ff4444; padding-right: 10px;">
          {badge(r['status'])}
          <h3>{r['title']}</h3>
          <p>👤 {r['user_name']} — 📞 {r['user_phone']}</p>
          <p>📍 <b>آدرس:</b> {r['address']}</p>
          <p>📝 <b>جزئیات:</b> {r['details']}</p>
          <small style="opacity:0.6;">🕒 {r['created_at']}</small>
          {reply}
          <form method="POST" action="/dev-reply/{r['id']}" style="margin-top:10px;">
            <input type="text" name="reply" placeholder="پاسخ خود را اینجا بنویسید..." value="{r['admin_reply'] or ''}" style="border-color: #ff4444;">
            <div class="actions">
              <button class="btn btn-red-glow" type="submit">📤 ارسال پاسخ</button>
              <a class="btn btn-gray" href="/dev-set-status/{r['id']}/انجام شد">✅ انجام شد</a>
              <a class="btn btn-danger" href="/dev-set-status/{r['id']}/رد شد">❌ رد شد</a>
              <a class="btn btn-danger" href="/dev-delete/{r['id']}">🗑️ حذف</a>
            </div>
          </form>
        </div>
        """
    if not rows:
        cards = '<p class="empty">درخواستی وجود ندارد.</p>'

    body = f"""
    <h1 style="color: #ff4444;">💻 پنل برنامه‌نویس (پاسخ به بقیه)</h1>
    <div style="text-align:right; margin-bottom:15px;">
       <a href="/dev-logout" class="btn btn-danger" style="font-size:12px; padding:6px 12px;">خروج برنامه‌نویس</a>
    </div>
    <div>{cards}</div>
    """
    return page("پنل برنامه‌نویس", body)


@app.route("/dev-reply/<int:req_id>", methods=["POST"])
def dev_reply(req_id):
    if not session.get("dev_admin"):
        return redirect(url_for("dev_login"))
    text = request.form.get("reply", "").strip()
    conn = get_db()
    conn.execute("UPDATE requests SET admin_reply=?, status='انجام شد' WHERE id=?", (text, req_id))
    conn.commit()
    conn.close()
    return redirect(url_for("dev_panel"))


@app.route("/dev-set-status/<int:req_id>/<status>")
def dev_set_status(req_id, status):
    if not session.get("dev_admin"):
        return redirect(url_for("dev_login"))
    if status in ("انجام شد", "رد شد", "در انتظار"):
        conn = get_db()
        conn.execute("UPDATE requests SET status=? WHERE id=?", (status, req_id))
        conn.commit()
        conn.close()
    return redirect(url_for("dev_panel"))


@app.route("/dev-delete/<int:req_id>")
def dev_delete(req_id):
    if not session.get("dev_admin"):
        return redirect(url_for("dev_login"))
    conn = get_db()
    conn.execute("DELETE FROM requests WHERE id=?", (req_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("dev_panel"))


@app.route("/dev-logout")
def dev_logout():
    session.pop("dev_admin", None)
    return redirect(url_for("index"))


# ================= اجرا =================
if __name__ == "__main__":
    init_db()
    app.run(debug=True)
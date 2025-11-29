from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector
from datetime import datetime, date
from functools import wraps

app = Flask(__name__)
app.secret_key = "CHANGE_THIS_SECRET_KEY"

# ====== DB CONFIG ======
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "1004Naby+",
    "database": "joblink_db",
    "auth_plugin": "mysql_native_password"
}


def get_db():
    conn = mysql.connector.connect(**DB_CONFIG)
    return conn


# ====== AUTH HELPERS ======
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session and not session.get("is_admin"):
            flash("Please log in first.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def role_required(role):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            # admin는 무조건 통과
            if session.get("is_admin"):
                return f(*args, **kwargs)
            if session.get("user_role") != role:
                flash("You are not allowed to access this page.", "error")
                return redirect(url_for("main"))
            return f(*args, **kwargs)
        return wrapper
    return decorator


# ---------- ADMIN FIXED ACCOUNT ----------
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"


# ========== ROUTES ==========

@app.route("/")
def index():
    if "user_id" in session or session.get("is_admin"):
        return redirect(url_for("main"))
    return redirect(url_for("login"))


# ---------- SIGNUP ----------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        role = request.form.get("role")  # job_seeker or recruiter
        name = request.form.get("name")
        birth = request.form.get("birth")  # YYYY-MM-DD
        company_name = request.form.get("company_name")
        phone = request.form.get("phone") # 전화번호 추가   

        if role not in ("job_seeker", "recruiter"):
            flash("Invalid role.", "error")
            return redirect(url_for("signup"))

        conn = get_db()
        cur = conn.cursor()

        try:
            # users 테이블
            hashed = generate_password_hash(password)
            cur.execute("""
                INSERT INTO users (user_name, user_password, user_role, phone)
                VALUES (%s, %s, %s , %s)
            """, (username, hashed, role, phone))
            user_id = cur.lastrowid

            if role == "job_seeker":
                cur.execute("""
                    INSERT INTO job_seekers (user_id, jobseek_name, birth, introduction)
                    VALUES (%s, %s, %s, %s)
                """, (user_id, name, birth, ""))
            else:
                cur.execute("""
                    INSERT INTO recruiters (user_id, company_name)
                    VALUES (%s, %s)
                """, (user_id, company_name or ""))

            conn.commit()
            flash("Sign up successful. Please log in.", "success")
            return redirect(url_for("login"))
        except mysql.connector.Error as e:
            conn.rollback()
            flash(str(e), "error")
        finally:
            cur.close()
            conn.close()

    return render_template("signup.html")


# ---------- LOGIN ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        # admin 계정 하드코딩
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session.clear()
            session["is_admin"] = True
            session["admin_name"] = "Admin"
            flash("Logged in as admin.", "success")
            return redirect(url_for("main"))

        conn = get_db()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM users WHERE user_name = %s", (username,))
        user = cur.fetchone()
        cur.close()
        conn.close()

        if user and check_password_hash(user["user_password"], password):
            session.clear()
            session["user_id"] = user["user_id"]
            session["user_role"] = user["user_role"]
            flash("Logged in successfully.", "success")
            return redirect(url_for("main"))
        else:
            flash("Invalid credentials.", "error")

    return render_template("login.html")


# ---------- LOGOUT ----------
@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out.", "success")
    return redirect(url_for("login"))


# ---------- MAIN ----------
@app.route("/main")
@login_required
def main():
    if session.get("is_admin"):
        role = "admin"
    else:
        role = session.get("user_role")
    return render_template("main.html", role=role)


@app.route("/dashboard")
@login_required
def dashboard():
    if session.get("is_admin"):
        return redirect(url_for("admin_dashboard"))
    role = session.get("user_role")
    if role == "job_seeker":
        return redirect(url_for("jobseeker_dashboard"))
    elif role == "recruiter":
        return redirect(url_for("recruiter_dashboard"))
    else:
        return redirect(url_for("main"))


# ---------- RECRUITER DASHBOARD ----------
@app.route("/dashboard/recruiter")
@login_required
@role_required("recruiter")
def recruiter_dashboard():
    user_id = session["user_id"]
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    # recruiter profile
    cur.execute("""
        SELECT r.user_id, r.company_name, u.user_name, u.phone
        FROM recruiters r
        JOIN users u ON r.user_id = u.user_id
        WHERE r.user_id = %s
    """, (user_id,))
    recruiter = cur.fetchone()

    # posts written by this recruiter
    cur.execute("""
        SELECT jp.*
        FROM job_posts jp
        WHERE jp.recruiter_user_id = %s
        ORDER BY jp.posted_date DESC
    """, (user_id,))
    posts = cur.fetchall()

    cur.close()
    conn.close()
    return render_template("dashboard_recruiter.html", recruiter=recruiter, posts=posts)

# ---------- JOB SEEKER DASHBOARD ----------
@app.route("/dashboard/job_seeker")
@login_required
@role_required("job_seeker")
def jobseeker_dashboard():
    user_id = session["user_id"]
    conn = get_db()
    cur = conn.cursor(dictionary=True)

    # 기본 정보
    cur.execute("""
        SELECT js.jobseek_name, js.birth, js.introduction, u.user_name , u.phone
        FROM job_seekers js
        JOIN users u ON js.user_id = u.user_id
        WHERE js.user_id = %s
    """, (user_id,))
    profile = cur.fetchone()

    # certification list
    cur.execute("""
        SELECT uc.uc_id, uc.cert_id, c.cert_name, c.issuing_org, uc.acquired_date
        FROM user_certifications uc
        JOIN certifications c ON uc.cert_id = c.cert_id
        WHERE uc.user_id = %s
        ORDER BY uc.acquired_date DESC
""", (user_id,))
    user_certs = cur.fetchall()


    # education list
    cur.execute("""
        SELECT e.education_id, e.institution_id, 
           i.name AS institution_name, e.degree,
            e.gpa, e.major
        FROM educations e
        JOIN edu_institutions i ON e.institution_id = i.institution_id
        WHERE e.user_id = %s
""", (user_id,))
    educations = cur.fetchall()

    # career history
    cur.execute("""
    SELECT ch.career_id, ch.occupation_id, 
           o.name AS occupation_name, 
           ch.duration
    FROM career_history ch
    JOIN occupations o ON ch.occupation_id = o.occupation_id
    WHERE ch.user_id = %s
""", (user_id,))
    careers = cur.fetchall()

    # applications
    cur.execute("""
        SELECT a.app_id, a.status, a.applied_date, jp.title
        FROM applications a
        JOIN job_posts jp ON a.post_id = jp.post_id
        WHERE a.user_id = %s
        ORDER BY a.applied_date DESC
    """, (user_id,))
    apps = cur.fetchall()

    # master data for dropdowns
    cur.execute("SELECT * FROM certifications ORDER BY cert_name")
    certs = cur.fetchall()
    cur.execute("SELECT * FROM edu_institutions ORDER BY name")
    institutions = cur.fetchall()
    cur.execute("SELECT * FROM occupations ORDER BY name")
    occupations = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "dashboard_jobseeker.html",
        profile=profile,
        user_certs=user_certs,
        educations=educations,
        careers=careers,
        applications=apps,
        certs=certs,
        institutions=institutions,
        occupations=occupations
    )
#---------------------upate recruiter profile
@app.route("/recruiter/profile/update", methods=["POST"])
@login_required
@role_required("recruiter")
def update_recruiter_profile():
    user_id = session["user_id"]

    company_name = request.form.get("company_name")
    phone = request.form.get("phone")

    conn = get_db()
    cur = conn.cursor()

    try:
        # 1) users 테이블: phone 업데이트
        cur.execute("""
            UPDATE users
            SET phone = %s
            WHERE user_id = %s
        """, (phone, user_id))

        # 2) recruiters 테이블 업데이트
        cur.execute("""
            UPDATE recruiters
            SET company_name = %s
            WHERE user_id = %s
        """, (company_name, user_id))

        conn.commit()
        flash("Profile updated.", "success")

    except mysql.connector.Error as e:
        conn.rollback()
        flash(str(e), "error")

    finally:
        cur.close()
        conn.close()

    return redirect(url_for("recruiter_dashboard"))



# ---------- UPDATE JOB SEEKER PROFILE ----------
@app.route("/job_seeker/profile", methods=["POST"])
@login_required
@role_required("job_seeker")
def update_jobseeker_profile():
    user_id = session["user_id"]

    name = request.form.get("jobseek_name")
    phone = request.form.get("phone")
    birth = request.form.get("birth")
    intro = request.form.get("introduction")

    cert_ids = request.form.getlist("cert_id[]")
    cert_dates = request.form.getlist("cert_date[]")

    edu_insts = request.form.getlist("edu_inst[]")
    edu_gpas = request.form.getlist("edu_gpa[]")
    degree = request.form.getlist("edu_degree[]")
    major = request.form.getlist("edu_major[]")


    occ_ids = request.form.getlist("career_occ[]")
    durations = request.form.getlist("career_dur[]")

    conn = get_db()
    cur = conn.cursor()

    try:
        # 1) 프로필 업데이트
        cur.execute("""
            UPDATE job_seekers
            SET jobseek_name=%s, birth=%s, introduction=%s
            WHERE user_id=%s
        """, (name, birth, intro, user_id))

        cur.execute("""
            UPDATE users
            SET phone=%s
            WHERE user_id=%s
        """, (phone, user_id))

        # 2) 자격증 전체 삭제 후 재등록
        cur.execute("DELETE FROM user_certifications WHERE user_id=%s", (user_id,))
        for cid, date in zip(cert_ids, cert_dates):
            if cid:
                cur.execute("""
                    INSERT INTO user_certifications (user_id, cert_id, acquired_date)
                    VALUES (%s, %s, %s)
                """, (user_id, cid, date or None))

        # 3) 학력 전체 삭제 후 재등록
        cur.execute("DELETE FROM educations WHERE user_id=%s", (user_id,))
        for iid, degree, major ,gpa in zip (edu_insts, degree , major ,edu_gpas):
            if iid:
                cur.execute("""
                    INSERT INTO educations (user_id, institution_id,degree,gpa,major)
                    VALUES (%s, %s, %s, %s,%s)
                """, (user_id, iid,degree ,gpa or None, major))

        # 4) 경력 전체 삭제 후 재등록
        cur.execute("DELETE FROM career_history WHERE user_id=%s", (user_id,))
        for occ, dur in zip(occ_ids, durations):
            if occ:
                cur.execute("""
                    INSERT INTO career_history (user_id, occupation_id, duration)
                    VALUES (%s, %s, %s)
                """, (user_id, occ, dur or 0))

        conn.commit()
        flash("프로필이 저장되었습니다.", "success")

    except mysql.connector.Error as e:
        conn.rollback()
        flash(str(e), "error")

    finally:
        cur.close()
        conn.close()

    return redirect(url_for("jobseeker_dashboard"))



# ---------- ADD / DELETE CERTIFICATION ----------
@app.route("/job_seeker/certifications/add", methods=["POST"])
@login_required
@role_required("job_seeker")
def add_user_certification():
    user_id = session["user_id"]
    cert_id = request.form.get("cert_id")
    acquired_date = request.form.get("acquired_date") or None

    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO user_certifications (user_id, cert_id, acquired_date)
            VALUES (%s, %s, %s)
        """, (user_id, cert_id, acquired_date))
        conn.commit()
        flash("Certification added.", "success")
    except mysql.connector.Error as e:
        conn.rollback()
        flash(str(e), "error")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("jobseeker_dashboard"))


@app.route("/job_seeker/certifications/<int:uc_id>/delete", methods=["POST"])
@login_required
@role_required("job_seeker")
def delete_user_certification(uc_id):
    user_id = session["user_id"]
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("""
            DELETE FROM user_certifications
            WHERE uc_id = %s AND user_id = %s
        """, (uc_id, user_id))
        conn.commit()
        flash("Certification removed.", "success")
    except mysql.connector.Error as e:
        conn.rollback()
        flash(str(e), "error")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("jobseeker_dashboard"))


# ---------- ADD / DELETE EDUCATION ----------
@app.route("/job_seeker/educations/add", methods=["POST"])
@login_required
@role_required("job_seeker")
def add_education():
    user_id = session["user_id"]
    institution_id = request.form.get("institution_id")
    
    gpa = request.form.get("gpa") or None
    major = request.form.get("major")

    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO educations (user_id, institution_id, gpa, major)
            VALUES (%s, %s, %s, %s, %s)
        """, (user_id, institution_id, gpa, major))
        conn.commit()
        flash("Education added.", "success")
    except mysql.connector.Error as e:
        conn.rollback()
        flash(str(e), "error")
    finally:
        cur.close()
        conn.close()

    return redirect(url_for("jobseeker_dashboard"))


@app.route("/job_seeker/educations/<int:education_id>/delete", methods=["POST"])
@login_required
@role_required("job_seeker")
def delete_education(education_id):
    user_id = session["user_id"]
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("""
            DELETE FROM educations
            WHERE education_id = %s AND user_id = %s
        """, (education_id, user_id))
        conn.commit()
        flash("Education removed.", "success")
    except mysql.connector.Error as e:
        conn.rollback()
        flash(str(e), "error")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("jobseeker_dashboard"))


# ---------- ADD / DELETE CAREER ----------
@app.route("/job_seeker/careers/add", methods=["POST"])
@login_required
@role_required("job_seeker")
def add_career():
    user_id = session["user_id"]
    occupation_id = request.form.get("occupation_id")
    duration = request.form.get("duration") or None

    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO career_history (user_id, occupation_id, duration)
            VALUES (%s, %s, %s)
        """, (user_id, occupation_id, duration))
        conn.commit()
        flash("Career added.", "success")
    except mysql.connector.Error as e:
        conn.rollback()
        flash(str(e), "error")
    finally:
        cur.close()
        conn.close()

    return redirect(url_for("jobseeker_dashboard"))


@app.route("/job_seeker/careers/<int:career_id>/delete", methods=["POST"])
@login_required
@role_required("job_seeker")
def delete_career(career_id):
    user_id = session["user_id"]
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("""
            DELETE FROM career_history
            WHERE career_id = %s AND user_id = %s
        """, (career_id, user_id))
        conn.commit()
        flash("Career removed.", "success")
    except mysql.connector.Error as e:
        conn.rollback()
        flash(str(e), "error")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("jobseeker_dashboard"))


#-------어드민 통계자료-------------
@app.route('/admin_panel')
@login_required
def admin_panel():
    conn = get_db()
    cur = conn.cursor(dictionary=True)

    # 총 회원 수
    cur.execute("SELECT COUNT(*) AS total_users FROM users")
    total_users = cur.fetchone()['total_users']

    # recruiter 수
    cur.execute("SELECT COUNT(*) AS total_recruiters FROM users WHERE user_role='recruiter'")
    total_recruiters = cur.fetchone()['total_recruiters']

    # job_seeker 수
    cur.execute("SELECT COUNT(*) AS total_jobseekers FROM users WHERE user_role='job_seeker'")
    total_jobseekers = cur.fetchone()['total_jobseekers']

    # 총 공고 수
    cur.execute("SELECT COUNT(*) AS total_posts FROM job_posts")
    total_posts = cur.fetchone()['total_posts']

    # 인기 자격증 순위 (공고 조건에서 등장한 횟수)
    cur.execute("""
        SELECT c.cert_name, COUNT(*) AS count
        FROM post_required_certifications prc
        JOIN certifications c ON prc.cert_id = c.cert_id
        GROUP BY prc.cert_id
        ORDER BY count DESC
        LIMIT 10
    """)
    cert_ranking = cur.fetchall()

    # jobseeker들의 평균 지원 횟수
    cur.execute("""
        SELECT AVG(cnt) AS avg_apply
        FROM (
            SELECT COUNT(*) AS cnt
            FROM applications
            GROUP BY user_id
        ) t
    """)
    avg_apply = cur.fetchone()['avg_apply'] or 0

    # 공고당 평균 지원자 수
    cur.execute("SELECT COUNT(*) AS apps FROM applications")
    total_apps = cur.fetchone()['apps']
    avg_apps_per_post = (total_apps / total_posts) if total_posts > 0 else 0

    conn.close()

    return render_template(
        "admin_panel.html",
        total_users=total_users,
        total_recruiters=total_recruiters,
        total_jobseekers=total_jobseekers,
        total_posts=total_posts,
        cert_ranking=cert_ranking,
        avg_apply=avg_apply,
        avg_apps_per_post=avg_apps_per_post
    )


# ---------- ADMIN DASHBOARD ----------
@app.route("/dashboard/admin")
@login_required
def admin_dashboard():
    if not session.get("is_admin"):
        flash("Admin only.", "error")
        return redirect(url_for("main"))

    conn = get_db()
    cur = conn.cursor(dictionary=True)

    cur.execute("SELECT * FROM occupations ORDER BY name")
    occupations = cur.fetchall()

    cur.execute("SELECT * FROM certifications ORDER BY cert_name")
    certs = cur.fetchall()

    cur.execute("SELECT * FROM edu_institutions ORDER BY name")
    institutions = cur.fetchall()

    cur.execute("SELECT * FROM announcements ORDER BY created_at DESC")
    announcements = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "dashboard_admin.html",
        occupations=occupations,
        certs=certs,
        institutions=institutions,
        announcements=announcements
    )


# ---------- ADMIN: ADD MASTER DATA ----------
@app.route("/admin/occupations/add", methods=["POST"])
@login_required
def add_occupation():
    if not session.get("is_admin"):
        flash("Admin only.", "error")
        return redirect(url_for("main"))
    name = request.form.get("name")
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO occupations (name) VALUES (%s)", (name,))
        conn.commit()
        flash("Occupation added.", "success")
    except mysql.connector.Error as e:
        conn.rollback()
        flash(str(e), "error")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/certifications/add", methods=["POST"])
@login_required
def add_certification():
    if not session.get("is_admin"):
        flash("Admin only.", "error")
        return redirect(url_for("main"))
    cert_name = request.form.get("cert_name")
    issuing_org = request.form.get("issuing_org")
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO certifications (cert_name, issuing_org)
            VALUES (%s, %s)
        """, (cert_name, issuing_org))
        conn.commit()
        flash("Certification added.", "success")
    except mysql.connector.Error as e:
        conn.rollback()
        flash(str(e), "error")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/institutions/add", methods=["POST"])
@login_required
def add_institution():
    if not session.get("is_admin"):
        flash("Admin only.", "error")
        return redirect(url_for("main"))
    name = request.form.get("name")
    nation = request.form.get("nation")
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO edu_institutions (name, nation)
            VALUES (%s, %s)
        """, (name, nation))
        conn.commit()
        flash("Institution added.", "success")
    except mysql.connector.Error as e:
        conn.rollback()
        flash(str(e), "error")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("admin_dashboard"))


# ---------- ADMIN: ANNOUNCEMENTS ----------
@app.route("/announcements")
@login_required
def announcements():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM announcements ORDER BY created_at DESC")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return render_template("announcements.html", announcements=rows)


@app.route("/announcements/new", methods=["GET", "POST"])
@login_required
def new_announcement():
    if not session.get("is_admin"):
        flash("Admin only.", "error")
        return redirect(url_for("main"))

    if request.method == "POST":
        title = request.form.get("title")
        content = request.form.get("content")

        conn = get_db()
        cur = conn.cursor()
        try:
            cur.execute("""
                INSERT INTO announcements (title, content)
                VALUES (%s, %s)
            """, (title, content))
            conn.commit()
            flash("Announcement created.", "success")
            return redirect(url_for("admin_dashboard"))
        except mysql.connector.Error as e:
            conn.rollback()
            flash(str(e), "error")
        finally:
            cur.close()
            conn.close()

    return render_template("announcement_new.html")




# ---------- JOB POSTS: LIST + SEARCH ----------
@app.route("/posts")
@login_required
def posts():
    pay_min = request.args.get("pay_min")
    pay_max = request.args.get("pay_max")
    location = request.args.get("location")
    occupation_id = request.args.get("occupation_id")
    min_duration = request.args.get("min_duration")
    cert_id = request.args.get("cert_id")

    conn = get_db()
    cur = conn.cursor(dictionary=True)

    query = """
        SELECT DISTINCT jp.*
        FROM job_posts jp
        LEFT JOIN post_required_occupations pro ON jp.post_id = pro.post_id
        LEFT JOIN post_required_certifications prc ON jp.post_id = prc.post_id
        WHERE 1=1
    """
    params = []

    if pay_min:
        query += " AND jp.pay_per_month >= %s"
        params.append(pay_min)
    if pay_max:
        query += " AND jp.pay_per_month <= %s"
        params.append(pay_max)
    if location:
        query += " AND jp.location LIKE %s"
        params.append(f"%{location}%")
    if occupation_id:
        query += " AND pro.occupation_id = %s"
        params.append(occupation_id)
    if min_duration:
        query += " AND (pro.min_duration IS NULL OR pro.min_duration <= %s)"
        params.append(min_duration)
    if cert_id:
        query += " AND prc.cert_id = %s"
        params.append(cert_id)

    cur.execute(query, tuple(params))
    posts_list = cur.fetchall()

    # search용 마스터 데이터
    cur.execute("SELECT * FROM occupations ORDER BY name")
    occupations = cur.fetchall()
    cur.execute("SELECT * FROM certifications ORDER BY cert_name")
    certifications = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "posts.html",
        posts=posts_list,
        occupations=occupations,
        certifications=certifications
    )


@app.route("/posts/<int:post_id>")
@login_required
def post_detail(post_id):
    conn = get_db()
    cur = conn.cursor(dictionary=True)

    # 공고 + 작성자 이름 + 회사명 JOIN
    cur.execute("""
        SELECT jp.*, 
               u.user_name,
               r.company_name
        FROM job_posts jp
        JOIN users u ON jp.recruiter_user_id = u.user_id
        JOIN recruiters r ON r.user_id = u.user_id
        WHERE jp.post_id = %s
    """, (post_id,))
    post = cur.fetchone()

    if not post:
        cur.close()
        conn.close()
        flash("Post not found.", "error")
        return redirect(url_for("posts"))

    # 이름 마스킹 처리
    raw_name = post["user_name"]
    if len(raw_name) >= 3:
        masked = raw_name[0] + "*" + raw_name[-1]
    else:
        masked = raw_name[0] + "*"

    post["masked_name"] = masked

    # 필요한 자격증 목록
    cur.execute("""
        SELECT c.cert_name
        FROM post_required_certifications prc
        JOIN certifications c ON prc.cert_id = c.cert_id
        WHERE prc.post_id = %s
    """, (post_id,))
    required_certs = cur.fetchall()

    # 필요한 직무 목록
    cur.execute("""
        SELECT 
            o.name AS occupation_name, pro.min_duration
        FROM post_required_occupations pro
        JOIN occupations o ON pro.occupation_id = o.occupation_id
        WHERE pro.post_id = %s
    """, (post_id,))
    required_occupations = cur.fetchall()

    cur.close()
    conn.close()

    # Recruiter가 자기 공고 관리할 수 있게
    role = session.get("user_role")
    is_recruiter_owner = False
    if role == "recruiter" and session["user_id"] == post["recruiter_user_id"]:
        is_recruiter_owner = True

    return render_template(
        "post_detail.html",
        post=post,
        required_certs=required_certs,
        required_occupations=required_occupations,
        role=role,
        is_recruiter_owner=is_recruiter_owner
    )



# ---------- CREATE JOB POST (RECRUITER) ----------
@app.route("/posts/create", methods=["GET", "POST"])
@login_required
@role_required("recruiter")
def create_post():
    conn = get_db()
    cur = conn.cursor(dictionary=True)

    # Master data
    cur.execute("SELECT * FROM occupations ORDER BY name")
    occupations = cur.fetchall()

    cur.execute("SELECT * FROM certifications ORDER BY cert_name")
    certs = cur.fetchall()

    if request.method == "POST":
        user_id = session["user_id"]
        title = request.form.get("title")
        deadline = request.form.get("deadline") or None
        pay_per_month = request.form.get("pay_per_month") or None
        description = request.form.get("description")
        location = request.form.get("location")

        # Multi-row requirements from dynamic form
        occ_ids = request.form.getlist("occupation_id")
        durations = request.form.getlist("min_duration")
        req_cert_ids = request.form.getlist("cert_id")

        cur2 = conn.cursor()
        try:
            # Insert job post
            cur2.execute(
                """
                INSERT INTO job_posts (recruiter_user_id, title, deadline,
                                       pay_per_month, description, location)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (user_id, title, deadline, pay_per_month, description, location),
            )
            post_id = cur2.lastrowid

            # Required occupations (multiple rows)
            for oid, dur in zip(occ_ids, durations):
                if oid:
                    cur2.execute(
                        """
                        INSERT INTO post_required_occupations (post_id, occupation_id, min_duration)
                        VALUES (%s, %s, %s)
                        """,
                        (post_id, oid, dur or 0),
                    )

            # Required certifications (multiple rows)
            for cid in req_cert_ids:
                if cid:
                    cur2.execute(
                        """
                        INSERT INTO post_required_certifications (post_id, cert_id)
                        VALUES (%s, %s)
                        """,
                        (post_id, cid),
                    )

            conn.commit()
            flash("Job post created.", "success")
            return redirect(url_for("recruiter_dashboard"))

        except mysql.connector.Error as e:
            conn.rollback()
            flash(str(e), "error")
        finally:
            cur2.close()

    cur.close()
    conn.close()
    return render_template(
        "post_manage.html",
        occupations=occupations,
        certs=certs,
        mode="create",
        post=None,
        req_occupations=[],
        req_certs=[],
        applicants=[],
    )

#-----recruiter가 지원자 상세보기---
@app.route("/job_seeker/<int:user_id>")
@login_required
@role_required("recruiter")
def jobseeker_detail(user_id):
    conn = get_db()
    cur = conn.cursor(dictionary=True)

    # 기본 정보
    cur.execute("""
        SELECT js.jobseek_name, js.birth, js.introduction, u.user_name,u.phone
        FROM job_seekers js
        JOIN users u ON js.user_id = u.user_id
        WHERE js.user_id = %s
    """, (user_id,))
    profile = cur.fetchone()

    # 자격증
    cur.execute("""
        SELECT c.cert_name, uc.acquired_date
        FROM user_certifications uc
        JOIN certifications c ON uc.cert_id = c.cert_id
        WHERE uc.user_id = %s
    """, (user_id,))
    certs = cur.fetchall()

    # 학력
    cur.execute("""
        SELECT i.name AS institution_name, e.gpa, e.major ,e.degree
        FROM educations e
        JOIN edu_institutions i ON e.institution_id = i.institution_id
        WHERE e.user_id = %s
    """, (user_id,))
    educations = cur.fetchall()

    # 경력
    cur.execute("""
        SELECT o.name AS occupation_name, ch.duration
        FROM career_history ch
        JOIN occupations o ON ch.occupation_id = o.occupation_id
        WHERE ch.user_id = %s
    """, (user_id,))
    careers = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "jobseeker_detail.html",
        profile=profile,
        certs=certs,
        educations=educations,
        careers=careers
    )




# ---------- EDIT / MANAGE A POST (RECRUITER) ----------
@app.route("/posts/<int:post_id>/manage", methods=["GET", "POST"])
@login_required
@role_required("recruiter")
def manage_post(post_id):
    user_id = session["user_id"]
    conn = get_db()
    cur = conn.cursor(dictionary=True)

    # Ensure this post belongs to the logged-in recruiter
    cur.execute(
        "SELECT * FROM job_posts WHERE post_id = %s AND recruiter_user_id = %s",
        (post_id, user_id),
    )
    post = cur.fetchone()
    if not post:
        cur.close()
        conn.close()
        flash("You do not own this post.", "error")
        return redirect(url_for("recruiter_dashboard"))

    # Master data
    cur.execute("SELECT * FROM occupations ORDER BY name")
    occupations = cur.fetchall()

    cur.execute("SELECT * FROM certifications ORDER BY cert_name")
    certs = cur.fetchall()

    # Existing requirements
    cur.execute(
        """
        SELECT pro.pro_id, pro.occupation_id, pro.min_duration, o.name
        FROM post_required_occupations pro
        JOIN occupations o ON pro.occupation_id = o.occupation_id
        WHERE pro.post_id = %s
        """,
        (post_id,),
    )
    req_occupations = cur.fetchall()

    cur.execute(
        """
        SELECT prc.prc_id, prc.cert_id, c.cert_name
        FROM post_required_certifications prc
        JOIN certifications c ON prc.cert_id = c.cert_id
        WHERE prc.post_id = %s
        """,
        (post_id,),
    )
    req_certs = cur.fetchall()

    # Applicants for this post
    cur.execute(
    """
    SELECT 
        a.app_id,
        a.status,
        a.applied_date,
        u.user_name,
        u.user_id,
        js.jobseek_name
    FROM applications a
    JOIN users u ON a.user_id = u.user_id
    JOIN job_seekers js ON a.user_id = js.user_id
    WHERE a.post_id = %s
    ORDER BY a.applied_date DESC
    """,
    (post_id,)
)
    applicants = cur.fetchall()

    if request.method == "POST":
        title = request.form.get("title")
        deadline = request.form.get("deadline") or None
        pay_per_month = request.form.get("pay_per_month") or None
        description = request.form.get("description")
        location = request.form.get("location")

        occ_ids = request.form.getlist("occupation_id")
        durations = request.form.getlist("min_duration")
        req_cert_ids = request.form.getlist("cert_id")

        cur2 = conn.cursor()
        try:
            # Update main post fields
            cur2.execute(
                """
                UPDATE job_posts
                SET title = %s,
                    deadline = %s,
                    pay_per_month = %s,
                    description = %s,
                    location = %s
                WHERE post_id = %s
                """,
                (title, deadline, pay_per_month, description, location, post_id),
            )

            # Reset and re-insert requirements
            cur2.execute(
                "DELETE FROM post_required_occupations WHERE post_id = %s",
                (post_id,),
            )
            cur2.execute(
                "DELETE FROM post_required_certifications WHERE post_id = %s",
                (post_id,),
            )

            for oid, dur in zip(occ_ids, durations):
                if oid:
                    cur2.execute(
                        """
                        INSERT INTO post_required_occupations (post_id, occupation_id, min_duration)
                        VALUES (%s, %s, %s)
                        """,
                        (post_id, oid, dur or 0),
                    )

            for cid in req_cert_ids:
                if cid:
                    cur2.execute(
                        """
                        INSERT INTO post_required_certifications (post_id, cert_id)
                        VALUES (%s, %s)
                        """,
                        (post_id, cid),
                    )

            conn.commit()
            flash("Post updated.", "success")
            return redirect(url_for("manage_post", post_id=post_id))
        except mysql.connector.Error as e:
            conn.rollback()
            flash(str(e), "error")
        finally:
            cur2.close()

    cur.close()
    conn.close()

    return render_template(
        "post_manage.html",
        mode="edit",
        post=post,
        occupations=occupations,
        certs=certs,
        req_occupations=req_occupations,
        req_certs=req_certs,
        applicants=applicants,
    )


# --- Update application status ---
@app.route("/applications/<int:app_id>/status", methods=["POST"])
@login_required
@role_required("recruiter")
def update_application_status(app_id):
    new_status = request.form.get("status")

    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute("""
            UPDATE applications
            SET status = %s
            WHERE app_id = %s
        """, (new_status, app_id))
        conn.commit()
        flash("Application status updated.", "success")
    except mysql.connector.Error as e:
        conn.rollback()
        flash(str(e), "error")
    finally:
        cur.close()
        conn.close()
    return redirect(request.referrer or url_for("recruiter_dashboard"))


# ---------- APPLY TO POST ----------
@app.route("/posts/<int:post_id>/apply", methods=["POST"])
@login_required
@role_required("job_seeker")
def apply_to_post(post_id):
    user_id = session["user_id"]
    conn = get_db()
    cur = conn.cursor()

    try:
        cur.execute("""
            INSERT INTO applications (user_id, post_id, status)
            VALUES (%s, %s, %s)
        """, (user_id, post_id, "pending"))
        conn.commit()
        flash("Applied to post.", "success")
    except mysql.connector.Error as e:
        conn.rollback()
        flash(str(e), "error")
    finally:
        cur.close()
        conn.close()
    return redirect(url_for("post_detail", post_id=post_id))


# ---------- JOB SEEKER SEARCH (RECRUITER) ----------
# ---------- JOB SEEKER SEARCH ----------
@app.route("/job_seekers/search")
@login_required
@role_required("recruiter")
def jobseeker_search():
    cert_id = request.args.get("cert_id")
    
    institution_id = request.args.get("institution_id")
    degree = request.args.get("degree")
    major = request.args.get("major")

    conn = get_db()
    cur = conn.cursor(dictionary=True)

    query = """
        SELECT DISTINCT js.js_id, js.jobseek_name, js.birth,
                        u.user_id, u.user_name,
                        e.degree, e.major
        FROM job_seekers js
        JOIN users u ON js.user_id = u.user_id
        LEFT JOIN user_certifications uc ON js.user_id = uc.user_id
        LEFT JOIN educations e ON js.user_id = e.user_id
        WHERE 1=1
    """
    params = []

    # 자격증 검색
    if cert_id:
        query += " AND uc.cert_id = %s"
        params.append(cert_id)

    # 교육 기관 검색
    if institution_id:
        query += " AND e.institution_id = %s"
        params.append(institution_id)

    # 학력(degree) 검색
    if degree:
        query += " AND e.degree = %s"
        params.append(degree)

    # 전공 검색
    if major:
        query += " AND e.major LIKE %s"
        params.append("%" + major + "%")

    cur.execute(query, tuple(params))
    job_seekers = cur.fetchall()

    # dropdown 목록
    cur.execute("SELECT * FROM certifications ORDER BY cert_name")
    certs = cur.fetchall()
    cur.execute("SELECT * FROM edu_institutions ORDER BY name")
    institutions = cur.fetchall()

    cur.close()
    conn.close()

    return render_template(
        "jobseeker_search.html",
        job_seekers=job_seekers,
        certs=certs,
        institutions=institutions
    )



if __name__ == "__main__":
    app.run(debug=True)

"""AIM-02 Acoustic Anomaly Detection: Flask web application (entry point).

Built on the Activity 10 foundation (templates, registration/login with hashed passwords, role-based
access, profile upload, student CRUD) and extended with a protected dashboard, research views and
protected downloads of the exported graphs, animations and tables produced by the analysis pipeline.

Run:  python main.py   (once, to generate data + outputs)   then   python app.py -> http://127.0.0.1:5000/
"""
import os
import uuid
from functools import wraps

from urllib.parse import urlparse, urljoin

from flask import (Flask, render_template, redirect, url_for, request, flash, abort, jsonify,
                   send_from_directory, Response)
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

from analysis import dashboard as dash
from analysis import visualization as viz
from analysis.config import (ANIM_OUT, ANIMATION_INFO, FEATURES, FEATURE_LABELS, FIGURE_INFO, OUTPUT_DIR,
                             STATIC_OUT, TABLE_INFO, TABLE_OUT)
from forms import RegisterForm, LoginForm, ProfileForm
from models import db, User, Student

STUDENT_NAME = "Gabilan"
STUDENT_ID = "TUPM-26-2636"

app = Flask(__name__, instance_relative_config=True)
os.makedirs(app.instance_path, exist_ok=True)

# --- configuration -----------------------------------------------------------
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me")   # set SECRET_KEY in production
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(app.instance_path, "app.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024          # 2 MB upload limit
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_HTTPONLY"] = True

UPLOAD_DIR = os.path.join(app.static_folder, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
ALLOWED_MIME = {"image/jpeg", "image/png"}

db.init_app(app)
csrf = CSRFProtect(app)                                     # CSRF for every POST (plain forms use csrf_token())
login_manager = LoginManager(app)
login_manager.login_view = "login"                          # redirect here when @login_required fails

with app.app_context():
    db.create_all()


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def is_safe_next(target):
    """Only allow redirects back to this same site (prevents open-redirect after login)."""
    if not target:
        return False
    host = urlparse(request.host_url)
    test = urlparse(urljoin(request.host_url, target))
    return test.scheme in ("http", "https") and host.netloc == test.netloc


def admin_required(view):
    """Only logged-in admins may continue (Appendix E-1)."""
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not current_user.is_admin:
            flash("Permission denied: admin access only.")
            return redirect(url_for("students"))
        return view(*args, **kwargs)
    return wrapped


# --- public pages ------------------------------------------------------------
@app.route("/")
def home():
    return render_template("home.html", name=STUDENT_NAME, student_id=STUDENT_ID)


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/contact")
def contact():
    return render_template("contact.html")


# --- authentication ----------------------------------------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data.lower()).first():
            flash("Email already registered.")
            return redirect(url_for("register"))
        role = "admin" if User.query.count() == 0 else "viewer"   # first account becomes admin
        user = User(email=form.email.data.lower(),
                    password=generate_password_hash(form.password.data), role=role)
        db.session.add(user)
        db.session.commit()
        flash(f"Registration successful! You are registered as '{role}'.")
        return redirect(url_for("login"))
    return render_template("register.html", form=form)


@app.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            flash("Logged in successfully.")
            nxt = request.args.get("next")
            return redirect(nxt if is_safe_next(nxt) else url_for("dashboard"))
        flash("Invalid email or password.")
    return render_template("login.html", form=form)


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.")
    return redirect(url_for("home"))


# --- students (view: any user, add/delete: admin only) ------------------------
@app.route("/students")
@login_required
def students():
    student_list = Student.query.order_by(Student.full_name).all()
    return render_template("students.html", students=student_list)


@app.route("/add-student", methods=["POST"])
@admin_required
def add_student():
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    if not name or not email:
        flash("Name and email are required.")
    elif Student.query.filter_by(email=email).first():
        flash("A student with that email already exists.")
    else:
        db.session.add(Student(full_name=name, email=email))
        db.session.commit()
        flash(f"Added {name}.")
    return redirect(url_for("students"))


@app.route("/delete-student/<int:id>", methods=["POST"])   # POST (not GET) so links can't delete data
@admin_required
def delete_student(id):
    student = db.get_or_404(Student, id)
    db.session.delete(student)
    db.session.commit()
    flash(f"Deleted {student.full_name}.")
    return redirect(url_for("students"))


# --- profile with image upload (Appendix E-2) ---------------------------------
@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        current_user.display_name = form.display_name.data.strip()   # only the logged-in user's own row
        f = form.picture.data
        if f and f.filename:
            if f.mimetype not in ALLOWED_MIME:
                flash("Invalid image type.")
                return redirect(url_for("profile"))
            ext = secure_filename(f.filename).rsplit(".", 1)[-1].lower()
            filename = f"{current_user.id}_{uuid.uuid4().hex}.{ext}"
            f.save(os.path.join(UPLOAD_DIR, filename))
            current_user.image_filename = filename
        db.session.commit()
        flash("Profile updated successfully.")
        return redirect(url_for("profile"))
    return render_template("profile.html", form=form, user=current_user)


# --- acoustic anomaly detection: dashboard and research views (login required) ------------
OUTPUT_KINDS = {"static": {"png"}, "animations": {"gif", "mp4"}, "tables": {"csv"}}


@app.route("/dashboard")
@login_required
def dashboard():
    df = dash.get_clean_data()
    if df is None:
        return render_template("dashboard.html", ready=False)
    machine_types = sorted(df["machine_type"].unique())
    machine_type = request.args.get("machine_type", "all")
    condition = request.args.get("condition", "all")
    feature = request.args.get("feature", "spectral_centroid")
    if machine_type != "all" and machine_type not in machine_types:
        machine_type = "all"
    if condition not in ("all", "normal", "abnormal"):
        condition = "all"
    if feature not in FEATURES:
        feature = "spectral_centroid"
    view = dash.filter_data(df, machine_type, condition)
    sep = dash.read_table("feature_separability.csv")
    metrics = dash.read_table("anomaly_detection_metrics.csv")
    if sep is not None and machine_type != "all":
        sep = sep[sep["machine_type"] == machine_type]
    if metrics is not None and machine_type != "all":
        metrics = metrics[metrics["machine_type"] == machine_type]
    top_sep = None if sep is None else sep.sort_values("auroc_sep", ascending=False).head(8)

    def html(table, **kw):
        """pandas escapes cell text by default, so the result is safe to mark |safe in the template."""
        return table.to_html(index=False, border=0, classes="data-table", float_format=lambda v: f"{v:.3f}", **kw)

    summary = dash.feature_summary(view, feature)
    return render_template(
        "dashboard.html", ready=True, kpis=dash.kpis(view), machine_types=machine_types,
        machine_type=machine_type, condition=condition, feature=feature, features=FEATURES,
        feature_labels=FEATURE_LABELS,
        summary_html=None if summary.empty else html(summary),
        sep_html=None if top_sep is None else html(top_sep[["machine_type", "feature", "cohens_d", "auroc_sep", "q_value_bh"]]),
        metrics_html=None if metrics is None else html(metrics),
        synthetic="synthetic_demo" in dash.kpis(df)["data_sources"])


@app.route("/plot/distribution.png")
@login_required
def plot_distribution():
    """Feature histogram for the dashboard filters, rendered on demand."""
    df = dash.get_clean_data()
    if df is None:
        abort(404)
    feature = request.args.get("feature", "spectral_centroid")
    machine_type = request.args.get("machine_type", "all")
    if feature not in FEATURES or (machine_type != "all" and machine_type not in set(df["machine_type"])):
        abort(400)
    png = viz.fig_to_png_bytes(viz.plot_distribution(df, feature, machine_type))
    return Response(png, mimetype="image/png", headers={"Cache-Control": "private, max-age=300"})


@app.route("/api/window-features")
@login_required
def api_window_features():
    """Window-level features of the example clips (drives the dashboard canvas animation)."""
    t = dash.read_table("window_features.csv")
    if t is None:
        return jsonify({})
    machine_type = request.args.get("machine_type", "pump")
    t = t[t["machine_type"] == machine_type]
    return jsonify({c: g[["time_s", "rms", "spectral_centroid", "zero_crossing_rate"]].to_dict("list")
                    for c, g in t.groupby("condition")})


@app.route("/research/graphs")
@login_required
def research_graphs():
    files = sorted(p.name for p in STATIC_OUT.glob("*.png"))
    graphs = [(f, *FIGURE_INFO.get(f, (f, ""))) for f in files]
    return render_template("research_graphs.html", graphs=graphs)


@app.route("/research/animations")
@login_required
def research_animations():
    items = []
    for key, (title, text) in ANIMATION_INFO.items():
        mp4, gif = ANIM_OUT / f"{key}.mp4", ANIM_OUT / f"{key}.gif"
        if mp4.exists() or gif.exists():
            items.append({"title": title, "text": text, "mp4": mp4.name if mp4.exists() else None,
                          "gif": gif.name if gif.exists() else None})
    return render_template("research_animations.html", items=items)


@app.route("/research/tables")
@login_required
def research_tables():
    tables = []
    for name, text in TABLE_INFO.items():
        t = dash.read_table(name)
        if t is not None:
            shown = t.head(40)
            html = shown.to_html(index=False, border=0, classes="data-table", float_format=lambda v: f"{v:.4g}")
            tables.append({"name": name, "text": text, "rows": len(t), "html": html, "truncated": len(t) > 40})
    return render_template("research_tables.html", tables=tables)


@app.route("/outputs/<kind>/<path:filename>")
@login_required
def serve_output(kind, filename):
    """Exported graphs / animations / tables are served only to logged-in users, never as public static files."""
    allowed = OUTPUT_KINDS.get(kind)
    if allowed is None or filename.rsplit(".", 1)[-1].lower() not in allowed:
        abort(404)
    return send_from_directory(OUTPUT_DIR / kind, filename)   # send_from_directory blocks path traversal


# --- error handlers -----------------------------------------------------------
@app.errorhandler(404)
def page_not_found(e):
    return render_template("404.html"), 404


@app.errorhandler(413)
def file_too_large(e):
    flash("File too large (maximum 2 MB).")
    return redirect(url_for("profile"))


if __name__ == "__main__":
    app.run(debug=True)

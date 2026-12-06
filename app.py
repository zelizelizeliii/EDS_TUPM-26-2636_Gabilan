"""Activity 10: Building Web Applications with Flask.

Features: pages with Jinja2 template inheritance, registration/login (hashed passwords),
protected student CRUD, role-based access (Appendix E-1) and profile image upload (Appendix E-2).
Run:  python app.py   ->  http://127.0.0.1:5000/
"""
import os
import uuid
from functools import wraps

from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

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
            return redirect(url_for("students"))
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

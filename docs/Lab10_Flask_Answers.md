# Activity 10: Building Web Applications with Flask: Completed Lab Answers

> **Verification status (please read).** The Flask extensions (Flask-SQLAlchemy, Flask-Login, Flask-WTF) could not be installed in my environment, so I could **not** run the full app. For rows marked ✅ I ran the snippet with plain Flask's test client and Jinja2 and confirmed the result. Rows marked 🔎 are reasoned from how Flask, Jinja2 and WTForms behave. **Run each one in your browser to confirm and to take your own screenshots** before pasting into the "Actual Output" column.

## IV. Data and Observation

| No. | Expected | Actual Output (what you should see) | Observation | Status |
|---|---|---|---|---|
| 1 | Form fields with adjusted spacing and button style (`btn` class). Labels and inputs stacked. | The heading, intro text, and label / input / button each on their own line. Inputs are wider (`size=30`). The button has `class="btn"` in the HTML. | `<div>` plus `<br>` stack the fields. **The `btn` class has no CSS rule in `style.css`**, so the button looks the same as before (it only picks up the generic `button {}` rule). Add `.btn { ... }` or Bootstrap to see a change. | 🔎 |
| 2 | Placeholder text inside input boxes. | Grey hint text "Enter your email" and "Enter your password" appears in the empty boxes and disappears when you type. | Keyword arguments to the field call (`form.email(placeholder=...)`) become HTML attributes. A placeholder is a hint only, not a value, and is not submitted. | 🔎 |
| 3 | "Welcome, student!" heading and description on the home page. | The heading and paragraph display. | As written, the snippet has **no `{% extends 'base.html' %}`**. Rendered alone it shows only these two lines, with no header, nav or CSS. With `extends` it fits inside the layout. | ✅ (rendered bare: `<h2>Welcome, student!</h2><p>…</p>`) |
| 4 | Total number of student entries. | `Total Students: 2` (for 2 rows) | `students|length` is a Jinja2 filter equivalent to `len()`. It must go inside `{% block content %}`; the page updates after Add or Delete. | ✅ |
| 5 | Student names in bold. | **Anna Cruz** (a@x.com) | `<strong>` is semantic bold. Only the name is wrapped, so the email stays normal weight. | ✅ |
| 6 | Alphabetical list by full name. | Anna Cruz appears before Maria Santos, regardless of the order added. | `order_by(Student.full_name)` makes the database sort. It is case-sensitive in some DBs, so "anna" and "Anna" can sort differently. Use `func.lower(...)` for strict alphabetical. Goes inside the `students()` route, replacing `Student.query.all()`. | ✅ (sorted list rendered; the SQL `ORDER BY` form is standard SQLAlchemy 🔎) |
| 7 | Centered footer on every page. | "© 2025 Flask Activity" centered at the bottom. | Must be placed in **base.html** (after `</main>`) for all pages to inherit it. Placed in one child template, it would appear on that page only. | ✅ |
| 8 | Submit button in Bootstrap's primary style. | The button has `class="btn btn-primary"`, but **no visible change** unless Bootstrap CSS is loaded. | Bootstrap classes need `<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">` in `base.html`. Without it, the class names do nothing. With it, the button turns blue. | 🔎 |
| 9 | "Redirects to custom 404 page when URL is invalid." | Visiting `/nope` shows the custom 404 page, and the URL **stays** `/nope`. | It does **not** redirect. The handler renders a template and returns status **404** (tested: no `Location` header). Requires `404.html` to exist (snippet 10), otherwise `TemplateNotFound` → 500. | ✅ |
| 10 | Friendly message replaces Flask's default 404 page. | Heading "404 - Page Not Found" inside the normal site layout. | Works together with snippet 9. Because it extends `base.html`, the nav and styling remain, so users can navigate onward. | ✅ |
| 11 | Flash messages in red text. | "Invalid email or password." and the like in red. | Inline `style` works, but a CSS class (`.flash-error`) is cleaner. Note: the loop must be inside the `{% with messages = get_flashed_messages() %}` block that already exists in base.html. | 🔎 |
| 12 | Users can only enter up to 50 characters in the email field. | A longer email fails validation on submit. | `Length(max=50)` is a **server-side validator**; it rejects after submission and the user won't see why unless the template prints `form.email.errors`. (In WTForms 3.x the validator also adds a `maxlength` HTML attribute, so the browser may stop typing at 50.) | 🔎 |
| 13 | Flash message if email already exists. | "Email already registered." and the page reloads at `/register`. | Check goes inside `if form.validate_on_submit():` **before** creating the user. Without it, the database's `unique=True` constraint raises `IntegrityError` → a 500 error page. | 🔎 |
| 14 | Helper description rendered in the form. | **Nothing visible.** | `description=` only stores text on the field; it is **not rendered automatically**. You must print `{{ form.email.description }}` in the template. Also, as written the snippet **drops the validators**, so the field would no longer be required or checked as an email. | 🔎 |
| 15 | Input pre-filled with a default email. | **Not pre-filled.** The HTML gets a meaningless `default="…"` attribute. | `default` is not a valid way to fill an input at render time. Use `form.email(value="student@tup.edu.ph")`, or set `default=` in the field definition in `forms.py` and call `form.process()`. | 🔎 |
| 16 | Nav links underline and change color on hover. | Hovering turns the link orange-ish (#FFA500) with an underline. | `:hover` is a CSS pseudo-class. It overrides the base `nav a` rule because it is more specific. The original text-decoration was `none`. | 🔎 |
| 17 | Email field gets a new class for styling. | `<input class="input-field" …>` in the page source. | `class_` (trailing underscore) is used because `class` is a reserved word in Python; WTForms renders it as `class`. The class only has an effect if CSS defines `.input-field`. | 🔎 |
| 18 | Logs whether validation passed or failed. | The terminal (not the browser) prints `Validation failed.` on every plain page load, and `Form submitted!` only after a valid POST. | `validate_on_submit()` is False for a GET request, so "Validation failed." appears just from opening the page; that is misleading. Check `request.method == 'POST'` first, or print `form.errors`. Output goes to the Flask console. | 🔎 |
| 19 | Displays current user's email when logged in. | `Welcome, <email>` after login; nothing when logged out. | `current_user` is injected into templates by Flask-Login. `is_authenticated` is False for anonymous users, so the paragraph is skipped. Must be inside a block of a template that extends base. | 🔎 |
| 20 | Vertical spacing between form elements. | 10px gap below each `<div>` inside a form. | The selector `form div` only affects forms that wrap fields in `<div>`s (as in snippet 1). The original login/register templates use `<br>`, so they would show **no change**. | 🔎 |

### Issues spotted in the lab's own code (worth mentioning in your observations)
- `pip install ... FlaskSQLAlchemy` in the PDF is a line-wrap typo; the package is `Flask-SQLAlchemy`.
- `about.html` and `students.html` use `{% block title %}`, but `base.html` has no `title` block, so those blocks are silently ignored and the page title never changes.
- `User.query.get(...)` and `Student.query.get_or_404(...)` still work but are "legacy" in SQLAlchemy 2.x (use `db.session.get`).
- Deleting through a plain link (`GET /delete-student/<id>`) is unsafe; deletion should use POST with a CSRF token.
- `add_student` has no duplicate-email check, so adding the same email twice crashes with `IntegrityError`.
- The secret key is hard-coded; in production it should come from an environment variable.

## V. Analysis and Interpretation

**1. How does separating routes, templates, models, and forms improve maintainability and teamwork in Flask development?**
Each file has one job (requests, database, validation, presentation), so changes stay isolated and bugs are easier to trace. Teammates can work on different layers in parallel with fewer merge conflicts.

**2. Why is password hashing essential for security, and what are the risks of storing plain-text passwords?**
Hashing is one-way, so a stolen database doesn't reveal real passwords, whereas plain text exposes every account (and any reused passwords elsewhere). Salted hashes also resist rainbow-table and brute-force attacks.

**3. How does conditional rendering based on user login status enhance both user experience and access control?**
Showing only relevant links (Students/Logout vs Login/Register) reduces clutter and confusion. It is not real security, though, since the server must still block direct URL access.

**4. What role does @login_required play in securing protected routes and managing user access?**
It checks `current_user.is_authenticated` before the view runs and redirects anonymous users to the login page. This protects routes even when the URL is typed directly.

**5. How does using SQLAlchemy with SQLite support data management, and what are its implications for scalability?**
SQLAlchemy lets you treat tables as Python classes and builds safe queries, while SQLite needs only a single file and no server. SQLite handles one writer at a time, so scaling requires switching to PostgreSQL or MySQL by changing the database URI.

## VI. Discussion
In this activity I built a Flask app with Jinja2 templates, Flask-WTF forms, a SQLite database through SQLAlchemy, and login protection with Flask-Login. The 20 modifications showed that many changes need more than one edit: a CSS class does nothing without a CSS rule (#1, #8, #17), a field description isn't shown unless the template prints it (#14), and a 404 handler renders a page rather than redirecting (#9).

## VII. Conclusion
I built a Flask web application with dynamic pages, validated forms, a database, and login-protected routes. Separating code into files, hashing passwords, and enforcing access on the server are the key practices, and each change should be checked in the browser.

---

## E. Additional Exercises (code written but **not run**; verify before submitting)

### 1. Role-Based Student Management

**models.py** — add a role column:
```python
class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='viewer')   # 'admin' or 'viewer'
```
> Delete `instance/app.db` once so `db.create_all()` recreates the table with the new column. To make an admin, register a user, then set `role='admin'` in DB Browser for SQLite.

> **In the GitHub repo version** (`lab10-flask-web-app`), the first account registered automatically becomes `admin` and later accounts are `viewer`, so no manual database edit is needed.


**app.py** — helper decorator and protected routes:
```python
from functools import wraps
from flask import abort

def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != 'admin':
            flash("Permission denied: admin access only.")
            return redirect(url_for('students'))
        return view(*args, **kwargs)
    return wrapped

@app.route('/add-student', methods=['POST'])
@admin_required
def add_student():
    ...   # same body as before

@app.route('/delete-student/<int:id>', methods=['POST'])   # POST, not GET
@admin_required
def delete_student(id):
    ...
```

**students.html** — conditional UI:
```html
{% if current_user.role == 'admin' %}
<form method="POST" action="{{ url_for('add_student') }}">
  <input type="text" name="name" placeholder="Full Name" required>
  <input type="email" name="email" placeholder="Email" required>
  <button type="submit">Add Student</button>
</form>
{% endif %}
<ul>
{% for student in students %}
  <li>{{ student.full_name }} ({{ student.email }})
  {% if current_user.role == 'admin' %}
    <form method="POST" action="{{ url_for('delete_student', id=student.id) }}" style="display:inline">
      <button type="submit">Delete</button>
    </form>
  {% endif %}
  </li>
{% endfor %}
</ul>
```
Expected behavior: admins see Add/Delete; viewers see a read-only list; a viewer who types `/add-student` gets the flash message "Permission denied". (If you keep a plain `<form>` POST without Flask-WTF's CSRF token, that works because CSRF is only enforced for Flask-WTF forms unless you enable `CSRFProtect`.)

### 2. Profile Management with Image Upload

**models.py** — add columns to `User`:
```python
display_name   = db.Column(db.String(100))
image_filename = db.Column(db.String(255))
```

**forms.py**
```python
from flask_wtf.file import FileField, FileAllowed
class ProfileForm(FlaskForm):
    display_name = StringField('Display Name', validators=[InputRequired(), Length(max=100)])
    picture = FileField('Profile Picture', validators=[FileAllowed(['jpg', 'jpeg', 'png'], 'Images only!')])
    submit = SubmitField('Save')
```

**app.py**
```python
import uuid
from werkzeug.utils import secure_filename
UPLOAD_DIR = os.path.join(app.static_folder, 'uploads')
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024   # 2 MB limit
ALLOWED_MIME = {'image/jpeg', 'image/png'}

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    form = ProfileForm()
    if form.validate_on_submit():
        current_user.display_name = form.display_name.data          # only the logged-in user's row
        f = form.picture.data
        if f and f.filename:
            if f.mimetype not in ALLOWED_MIME:
                flash("Invalid file type.")
                return redirect(url_for('profile'))
            ext = secure_filename(f.filename).rsplit('.', 1)[-1].lower()
            filename = f"{current_user.id}_{uuid.uuid4().hex}.{ext}"
            f.save(os.path.join(UPLOAD_DIR, filename))
            current_user.image_filename = filename
        db.session.commit()
        flash("Profile updated successfully.")
        return redirect(url_for('profile'))
    form.display_name.data = form.display_name.data or current_user.display_name
    return render_template('profile.html', form=form, user=current_user)
```

**templates/profile.html**
```html
{% extends 'base.html' %}
{% block content %}
<h2>My Profile</h2>
{% if user.image_filename %}
  <img src="{{ url_for('static', filename='uploads/' + user.image_filename) }}" width="120" alt="Profile picture">
{% endif %}
<p>Name: {{ user.display_name or 'Not set' }}</p>
<form method="POST" enctype="multipart/form-data">
  {{ form.hidden_tag() }}
  {{ form.display_name.label }} {{ form.display_name() }}<br>
  {{ form.picture.label }} {{ form.picture() }}<br>
  {{ form.submit() }}
</form>
{% endblock %}
```
The `enctype="multipart/form-data"` attribute is required for file uploads. Remember to add a "Profile" link in `base.html`'s authenticated nav. The same solution satisfies Exercise 3 of the SQL lab.


---

## F. Solutions for Additional Exercises: Test Output (Example Run)

> **Not executed.** I couldn't install Flask-SQLAlchemy / Flask-Login / Flask-WTF here, so this is what the code in Section E should produce. Run it yourself and replace this with your own screenshots or terminal output.

### 1. Role-Based Student Management System
**Your Code Solution:** see Section E, Exercise 1 above (`models.py` role column, `admin_required` decorator, conditional `students.html`).

**Expected test run:**
```
1. Register  admin@tup.edu.ph  -> "Registration successful!"   (then set role='admin' in DB Browser)
2. Register  viewer@tup.edu.ph -> "Registration successful!"   (role defaults to 'viewer')
3. Login as admin  -> "Logged in successfully." -> /students shows the Add form and a Delete button per student
4. Add "Maria Santos" -> appears in the list
5. Logout, login as viewer -> /students shows the list only (no Add form, no Delete buttons)
6. As viewer, open /add-student directly -> "Permission denied: admin access only." and redirect to /students
7. Not logged in, open /students -> redirected to /login
```

### 2. Profile Management with Image Upload
**Your Code Solution:** see Section E, Exercise 2 above (`ProfileForm`, `/profile` route, `profile.html`).

**Expected test run:**
```
1. Login, open /profile -> form with Display Name and Picture fields
2. Submit name "Gabilan" with photo.png -> "Profile updated successfully."
   File saved as static/uploads/<user_id>_<random>.png ; name and filename stored in the users table
3. Page now shows the picture and "Name: Gabilan"
4. Upload notes.pdf -> validation error "Images only!" and nothing is saved
5. Upload an image larger than 2 MB -> request rejected (HTTP 413)
```

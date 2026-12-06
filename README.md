# Activity 10: Building Web Applications with Flask (ComProg 1, Python Lab)

**Name:** Gabilan  **ID:** TUPM-26-2636
**Course:** Computer Programming 1, Electronics Engineering Department, Technological University of the Philippines, Manila
**Instructor:** Engr. Gilfred Allen M. Madrigal

A Flask web app with Jinja2 template inheritance, CSS styling, Flask-WTF forms, Flask-SQLAlchemy (SQLite), Flask-Login authentication with hashed passwords, plus the two Appendix E exercises (role-based student management and profile image upload).

## Project structure
```
lab10-flask-web-app/
├── app.py              # routes, config, login, role check, uploads, error handlers
├── models.py           # User (with role, display_name, image_filename) and Student
├── forms.py            # RegisterForm, LoginForm, ProfileForm
├── templates/          # base, home, about, contact, login, register, students, profile, 404
├── static/
│   ├── css/style.css
│   ├── images/TUP.png  # placeholder logo, replace with the real TUP logo (same filename)
│   └── uploads/        # profile pictures (not committed)
├── instance/           # app.db is created here on first run (not committed)
├── docs/Lab10_Flask_Answers.md   # Sections IV-VII answers and exercise notes
├── requirements.txt
└── README.md
```

## Setup and run (Windows PowerShell)
```powershell
py -m venv venv
venv\Scripts\activate            # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open <http://127.0.0.1:5000/>. The database (`instance/app.db`) is created automatically.
Optional: `set SECRET_KEY=your-own-secret` (PowerShell: `$env:SECRET_KEY="..."`) before running.

## Using the app
1. **Register** the first account: it automatically becomes `admin`. Later accounts are `viewer`.
2. **Login** to reach `/students`. Admins can add and delete students; viewers see a read-only list. A viewer who posts to an admin route gets "Permission denied".
3. **Profile** (`/profile`): set a display name and upload a `.jpg`/`.jpeg`/`.png` (max 2 MB). Files are saved to `static/uploads/` with a secure random name.

## Changes compared with the handout
- Delete uses **POST** with a CSRF token (the handout used a plain GET link). `CSRFProtect` covers every form.
- Duplicate emails are checked on register and when adding students, so no `IntegrityError` page.
- `base.html` defines a `title` block (the handout's child templates used one that didn't exist), shows the footer, and flash messages use a CSS class.
- Form errors are displayed in the templates; the secret key can come from the `SECRET_KEY` environment variable.
- SQLAlchemy 2.x style lookups (`db.session.get`, `db.get_or_404`) replace the legacy `Model.query.get`.
- `db.create_all()` runs at start-up, so `flask --app app run` works as well as `python app.py`.

## Testing status
Python files compile and all templates parse. The Flask extensions could not be installed in the environment where this was prepared, so **the full app was not run end to end**. Please run it once locally and fix anything that differs on your machine before submitting.

## Common errors
See Appendix A in the lab handout (`TemplateNotFound`, `BuildError`, `OperationalError`, 400 CSRF, ...). If you change the models after a first run, delete `instance/app.db` so the tables are recreated.

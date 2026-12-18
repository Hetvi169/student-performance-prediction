# Student Performance Prediction System
Python · Flask · Scikit-learn · MySQL · Bootstrap 5 · Chart.js · ReportLab

A role-based web application (Admin / Teacher / Student) that stores academic records, predicts the
**final examination marks (0-100)** with a machine-learning model, classifies the estimate into a
performance category, gives rule-based study recommendations, draws charts and produces PDF / CSV / print reports.

> **Important:** predictions are *ML-based estimates*, not guaranteed results. The bundled dataset is
> **synthetic (fake)** and exists only for demonstration. Replace it with genuine, authorised data
> (see "Using real data").

---------------------------------------------------------------------------------------------------
## 1. What you need installed (Windows)
| Software | Version | Check in Command Prompt |
|---|---|---|
| Python | **3.14, 64-bit** (tick "Add Python to PATH" while installing; use the normal installer, not the free-threaded one) | `python --version` |
| MySQL Server + MySQL Workbench | 8.x | open Workbench, connect to local server |
| Visual Studio Code | any | |
| Internet connection | needed once for `pip install`, and when opening the app (Bootstrap/Chart.js load from CDN) | |

## 2. Step-by-step setup
Open **VS Code → File → Open Folder →** the `student_performance_prediction` folder, then open the terminal
(**Terminal → New Terminal**, choose *Command Prompt*).

**Step 0 – confirm Python 3.14 64-bit**
```
python --version
python -c "import struct; print(struct.calcsize('P')*8, 'bit')"
```
It must show `Python 3.14.x` and `64 bit`. If several Pythons are installed, use the launcher in the next step: `py -3.14`.

**Step 1 – create and activate a virtual environment**
```
py -3.14 -m venv venv
venv\Scripts\activate
```
(If `py -3.14` is not found, use `python -m venv venv`. After activation, `python --version` inside the venv must say 3.14.)
(You should now see `(venv)` at the start of the line. If PowerShell blocks it, use Command Prompt.)

**Step 2 – install packages**
```
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m scripts.check_env
```
`check_env` prints Python version, 64-bit status and every package version; it must end with "Environment is READY".

**Step 3 – create your `.env` file**
```
copy .env.example .env
```
Open `.env` and set:
* `SECRET_KEY` – any long random text. Generate one with:
  `python -c "import secrets; print(secrets.token_hex(32))"`
* `DATABASE_URL` – `mysql+pymysql://root:YOUR_MYSQL_PASSWORD@localhost:3306/student_performance_db`
  (if your password contains characters such as `@` or `#`, URL-encode them, e.g. `@` → `%40`)

**Step 4 – (optional) regenerate the synthetic dataset**
```
python -m ml.generate_dataset
```
`datasets/student_performance.csv` (600 rows) is already included.

**Step 5 – train the machine-learning model**
```
python -m ml.train_model
```
This compares Linear Regression, Decision Tree and Random Forest, prints MAE / MSE / RMSE / R² and saves the
best model to `ml/saved_models/best_model.joblib`. **Do this before predicting.**

**Step 6 – create the database, tables and the admin user**
Make sure MySQL is running, then:
```
python -m scripts.init_db --demo
```
* Creates database `student_performance_db` (if missing) and all 10 tables.
* Creates the admin account – **the password is printed once** (or taken from `ADMIN_DEFAULT_PASSWORD` in `.env`).
* `--demo` adds demo classes, subjects, a demo teacher and 24 *synthetic* students with records and predictions.
  Leave out `--demo` for an empty system.

**Step 7 – run the application**
```
python run.py
```
Open **http://127.0.0.1:5000** in your browser.

## 3. Public website and logins
Open http://127.0.0.1:5000 to see the public **Home page** with About Us, Contact Us and three login portals:
`/login/admin`, `/login/teacher`, `/login/student` (an account only works on its own portal; `/login` accepts all roles).
Visitors can send messages from **Contact Us**; the admin reads them under **Contact Messages**.
Put your own name, college, email, phone and address in `.env` (`DEVELOPER_NAME`, `COLLEGE_NAME`, `CONTACT_EMAIL`, `CONTACT_PHONE`, `CONTACT_ADDRESS`) to show them on the site (restart the app after editing).
*Database note:* the Contact form adds an 11th table, `contact_messages`; `run.py` creates it automatically on the next start.

### Logins
| Role | Username | Password |
|---|---|---|
| Admin | `admin` | printed by Step 6 |
| Teacher (demo) | `teacher1` | `Demo@12345` (sees only class A) |
| Student (demo) | `DEMO001` … `DEMO024` | `Demo@12345` |

Delete or change the demo accounts before any real use. New teachers can self-register at `/register`;
the admin must approve them (Admin → Teachers → Approve).

## 4. Run the automated tests
```
pytest -q
```
Tests use an in-memory SQLite database – your MySQL data is not touched. (First run trains a temporary model, ~10-30 s.)

## 5. Typical workflow
1. **Admin**: Classes → Subjects → Teachers (assign classes/subjects) → Students (add or import CSV).
2. **Teacher**: Academic Records → add a student's marks → *Predict Performance* → read result, chart, recommendations.
3. **Student**: logs in to see own attendance, internal marks, latest prediction, charts, recommendations, history.
4. **Admin**: Datasets & Model → upload CSV → validate → trial training → compare metrics → *Activate*.
5. Reports → PDF / CSV / Print.

## 6. Using real data (instead of synthetic)
1. Get written permission from your institution and remove names/IDs/emails – the model uses **only** the 8 numeric columns.
2. Prepare a CSV with columns:
   `student_id, attendance_percentage, previous_semester_percentage, internal_marks, assignment_marks, practical_marks, study_hours_per_day, assignments_completed, previous_exam_marks, final_exam_marks`
3. Upload it from **Admin → Datasets & Model**, run *trial training*, check the metrics, then *Activate*.
   (A new model is activated only if R² ≥ the minimum in Settings; the old model is backed up automatically.)
Or replace `datasets/student_performance.csv` and run `python -m ml.train_model`.

## 7. Project structure
```
student_performance_prediction/
├── app/
│   ├── __init__.py        # application factory, error handlers
│   ├── extensions.py      # db, login manager, CSRF
│   ├── models.py          # 10 SQLAlchemy models
│   ├── services.py        # validation, categories, recommendation rules, settings (no DB)
│   ├── queries.py         # access control + dashboard/chart data
│   ├── decorators.py      # role_required
│   ├── main/ auth/ admin/ teacher/ student/ students/ prediction/ reports/   # blueprints (routes.py); main = public pages
│   ├── reports/builders.py, renderers.py                               # report data, PDF/CSV
│   ├── templates/         # base, partials (navbar/sidebar/footer), pages per module
│   └── static/            # css, js (Chart.js helpers)
├── ml/  preprocessing.py  train_model.py  evaluate_model.py  predict.py  generate_dataset.py  saved_models/
├── datasets/student_performance.csv      # SYNTHETIC
├── scripts/  init_db.py  create_database.sql
├── tests/    (pytest)
├── docs/     (database design, architecture/diagrams, manuals, demo + viva, project report)
├── config.py  run.py  requirements.txt  .env.example  .gitignore
└── settings.json   # created when admin saves Settings (category thresholds etc.)
```

## 8. Troubleshooting
| Problem | Fix |
|---|---|
| `SECRET_KEY is not set` / `DATABASE_URL is not set` | You skipped Step 3 – create `.env` in the project root. |
| `Can't connect to MySQL server` | Start the MySQL service (Windows *Services* → MySQL80); check user/password/port in `DATABASE_URL`. |
| `Access denied for user 'root'` | Wrong password in `.env`. |
| `cryptography` / `caching_sha2_password` error | `pip install cryptography` (already in requirements). |
| `Table 'student_performance_db.users' doesn't exist` | Tables were not created. Stop the app, run `python -m scripts.init_db --demo`, then `python run.py` again (run.py now also creates missing tables). |
| `Trained model not found` on prediction | Run `python -m ml.train_model`. |
| Pages look unstyled / charts empty | No internet (Bootstrap and Chart.js load from CDN). |
| Teacher sees no students | Admin must assign a class to the teacher (Teachers → Edit) and students must belong to that class. |
| `pip install` fails for a package (no matching distribution / tries to compile) | Run `python -m pip install --upgrade pip`, make sure Python is **64-bit 3.14** (not 32-bit, not the free-threaded build), then `pip install --only-binary=:all: -r requirements.txt`. If one package still has no 3.14 wheel, install the newest version of that package alone and tell your guide/me which one. |

## 9. Security features
Password hashing (Werkzeug), CSRF tokens on all forms, SQLAlchemy ORM (no raw SQL), role-based access control,
per-record authorisation (teacher → own classes, student → self), secure cookies, secrets only in `.env`,
CSV upload checks (extension, 5 MB limit, column and value validation, random stored file names),
server-side validation of all numeric input.

## 10. Limitations
* Synthetic data → the reported metrics only describe the synthetic data, not real students.
* Uses 8 academic indicators; real exam results depend on many other factors.
* Predictions are estimates and must not be the only basis for decisions about students.
* Charts need internet for the CDN libraries (download them into `static/` for offline use).

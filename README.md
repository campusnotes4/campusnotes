# CampusNotes

A web app where Yıldız Technical University (YTÜ) students share and find course notes, past exam questions and solutions.

Course files are usually shared in WhatsApp groups, where they get lost between messages. CampusNotes keeps them in one place, organized by course.

> Status: first release is finished. Live at https://campusnotes.pythonanywhere.com

## Features

- Sign up, log in, log out
- Browse courses, filter materials by type, sort by date or votes
- Upload PDF, JPG and PNG files up to 10 MB
- Search by title, course name or course code, also with Turkish letters
- Upvote a material (one vote per student) and delete your own uploads
- Report a material with a reason; an admin deletes it or dismisses the report
- An admin adds courses

Not in this release: "My uploads" page, password reset, comments, mobile app.

## Team (Group4)

| Member | Role |
| --- | --- |
| Gökay Mızrak | Project lead, backend |
| İbrahim Muhsin Yıldırım | Frontend |
| Yasin Buğra Tolu | Database and testing (left the course in December 2026) |

Course: YZM2021 Principles of Software Engineering.

## Built with

Python, Flask, Jinja2 + Bootstrap, SQLite (Flask-SQLAlchemy), Flask-Login, Flask-WTF, pytest, Locust.

## Run the app

You need Python 3.11 or newer.

```bash
git clone https://github.com/campusnotes4/campusnotes.git
cd campusnotes
python -m venv venv
venv\Scripts\activate                       # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python create_admin.py admin                # first time only: asks for an admin password
python run.py                               # open http://127.0.0.1:5000
```

Log in as the admin and click "Add a course" on the home page to add courses.
The database is `instance/campusnotes.db`; uploaded files go to `uploads/`.

## Project structure

```
app/
  __init__.py      create_app(), settings, error pages
  models.py        User, Course, Material, Vote, Report (D3 class diagram 1)
  storage.py       FileStorage: file type, size, save, delete (D3 class diagram 3)
  services.py      the rules: sign up, search, voting, reports, delete
  auth.py          auth Blueprint: /auth/signup, /auth/login, /auth/logout
  materials.py     materials Blueprint: courses, upload, search, vote, report
  admin.py         admin Blueprint: reports, delete, dismiss, add course
  templates/       HTML pages
tests/
  conftest.py      fixtures: new app + in-memory database for every test
  unit/            50 unit tests for 6 components
  integration/     52 API tests for 15 endpoints + CSRF protection
perf/
  seed_data.py     500 materials for the load test
  locustfile.py    Locust load test (50 users)
  plot_results.py  response time vs users chart
  results/         Locust CSV and HTML reports of run 1 and run 2
test_logs/         saved pytest output (before and after the bug fixes)
deploy/            WSGI file template for PythonAnywhere
```

## Run the tests

```bash
pytest                      # all 102 tests
pytest tests/unit           # only unit tests
pytest tests/integration    # only API tests
pytest --cov=app            # with code coverage
```

## Run the load test

Terminal 1 (app with the test data):

```bash
python perf/seed_data.py
# macOS / Linux:
DATABASE_URL=sqlite:///perf.db UPLOAD_FOLDER=perf_uploads flask --app run:app run --port 5000
# Windows PowerShell:
$env:DATABASE_URL="sqlite:///perf.db"; $env:UPLOAD_FOLDER="perf_uploads"; flask --app run:app run --port 5000
```

Terminal 2:

```bash
locust -f perf/locustfile.py --host http://127.0.0.1:5000 --users 50 --spawn-rate 1 --run-time 2m --headless --csv perf/results/campusnotes --html perf/results/report.html
```

Or run `locust -f perf/locustfile.py --host http://127.0.0.1:5000` without `--headless`
and open http://localhost:8089 to watch the charts live.

## Put it online (PythonAnywhere, free)

1. Push this code to GitHub. Make a free "Beginner" account on pythonanywhere.com.
2. Dashboard -> Consoles -> Bash. Run:
   ```bash
   git clone https://github.com/campusnotes4/campusnotes.git
   mkvirtualenv --python=/usr/bin/python3.13 campusnotes-env   # use the newest version the Web tab offers
   cd campusnotes
   pip install -r requirements-deploy.txt
   python create_admin.py admin        # type a strong password when asked
   ```
3. Web tab -> Add a new web app -> Next -> Manual configuration -> the same Python version.
4. In the Web tab, Virtualenv: `/home/YOURUSERNAME/.virtualenvs/campusnotes-env`.
5. Open the "WSGI configuration file" link, delete everything, paste `deploy/pythonanywhere_wsgi.py`,
   put in your username, Save. (The secret key is made automatically in `instance/`.)
6. Web tab -> turn on "Force HTTPS" -> Reload. The site is at https://YOURUSERNAME.pythonanywhere.com
7. Free web apps stop after 1 month: log in and click the button that extends it in the Web tab ("Run until ... from today").

Updating later: Bash console -> `cd ~/campusnotes && git pull` -> Web tab -> Reload.
The database (`instance/campusnotes.db`) and `uploads/` stay on the server; they are not in GitHub.

## Contributing

One branch per issue (`feature/<issue-number>-short-name`), a pull request that links the issue,
and one review by the other team member before merging.

## License

MIT, see [LICENSE](LICENSE).

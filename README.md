# WIL Application Tracker

A small web application for keeping track of Work Integrated Learning (WIL)
applications: which companies you have approached, what role, the current
status, and when to follow up. Built with Python, Flask, SQLite, HTML, CSS and
JavaScript.

I built it for my own WIL search (starting July 2027) while studying Electrical
Engineering (Computer Systems) at the Vaal University of Technology.

## Features

- Add, edit and delete applications (company, role, location, status, dates, notes)
- Five statuses: Planned, Applied, Interview, Offer, Rejected
- Summary counts per status, which double as one-click filters
- Live search across company, role and location (JavaScript, no page reload)
- Follow-up dates with an **Overdue** flag for applications still waiting on a reply
- Responsive layout: the table turns into stacked cards on phones
- Works without JavaScript; JS only adds search, delete confirmation and a date helper

## What it demonstrates

| Skill | Where |
| --- | --- |
| Flask routing, templates (Jinja2), application factory | `app.py`, `templates/` |
| Form handling and server-side validation | `validate()` in `app.py` |
| Database use (SQLite, parameterised queries) | `app.py` |
| Security basics: CSRF tokens, auto-escaped output, parameterised SQL | `csrf_protect()`, templates |
| HTML and responsive CSS | `templates/`, `static/style.css` |
| JavaScript (DOM, events) | `static/app.js` |
| Automated testing | `tests/test_app.py` (12 tests) |

## Run it locally

Requires Python 3.10 or newer.

```bash
# 1. Get the code
git clone https://github.com/<your-username>/wil-application-tracker.git
cd wil-application-tracker

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # Linux / macOS

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the app
flask --app app run --debug
```

Open <http://127.0.0.1:5000> in your browser. The database file is created
automatically in the `instance/` folder.

## Run the tests

```bash
python -m unittest discover -s tests -v
```

## Project structure

```
wil-application-tracker/
├── app.py                 routes, database helpers, validation, CSRF protection
├── templates/
│   ├── base.html          shared page layout
│   ├── index.html         list, stats, search
│   └── form.html          add / edit form
├── static/
│   ├── style.css
│   └── app.js
├── tests/test_app.py
├── requirements.txt
├── LICENSE
└── .gitignore
```

## Design decisions

- **SQLite** needs no separate server, which keeps setup to one command.
- **Server-side validation** is the real check; browser checks can be bypassed.
- **CSRF tokens** on every POST form stop other websites from submitting forms
  on a user's behalf.
- **Parameterised SQL** (`?` placeholders) prevents SQL injection.
- **Application factory** (`create_app`) lets the tests use a separate database.

## Limitations and ideas for improvement

- Single-user with no login. Next step: user accounts (Flask-Login) so each
  person sees only their own applications.
- Set a real `SECRET_KEY` environment variable before deploying anywhere public,
  and run with a production server (e.g. gunicorn) instead of `--debug`.
- Ideas: CSV export, email reminders for follow-ups, sorting by column, and
  pagination for large lists.

## Author

Rivaldo Nkosinathi Chiburre, Electrical Engineering (Computer Systems), Vaal
University of Technology.
[LinkedIn](https://www.linkedin.com/in/nkosinathi-rivaldo-60841a286)

## License

MIT, see [LICENSE](LICENSE).

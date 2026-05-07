# Support Ticket System

A full Flask web application for managing IT support tickets.  
Create, assign, filter, update, and close tickets — with comments and a live dashboard.  
SQLite backend. WTForms validation. Bootstrap 5 dark UI.

---

## Project Structure

```
support-ticket-system/
├── app.py              # Flask app — all routes
├── models.py           # SQLite queries — all database logic
├── forms.py            # WTForms definitions — all validation
├── tickets.db          # SQLite database (auto-created)
├── requirements.txt
├── app/
│   ├── templates/
│   │   ├── base.html           # master layout: sidebar, topbar, flash messages
│   │   ├── dashboard.html      # stat cards + recent tickets + category chart
│   │   ├── ticket_list.html    # filterable ticket table
│   │   ├── ticket_form.html    # create + edit form (same template, two modes)
│   │   └── ticket_detail.html  # full ticket view + comments + status controls
│   └── static/
│       └── css/                # (empty — all styles are inline in base.html)
└── README.md
```

---

## Setup

```cmd
python -m venv venv
venv\Scripts\activate.bat
pip install -r requirements.txt
python app.py
```

Then open: **http://localhost:5000**

---

## Routes

| Method | URL | What it does |
|---|---|---|
| GET | `/` | Dashboard with stats |
| GET | `/tickets` | List all tickets (filterable) |
| GET/POST | `/tickets/new` | Create a ticket |
| GET | `/tickets/<id>` | View ticket detail + comments |
| GET/POST | `/tickets/<id>/edit` | Edit a ticket |
| POST | `/tickets/<id>/comment` | Add a comment |
| POST | `/tickets/<id>/status` | Quick status update |
| POST | `/tickets/<id>/delete` | Delete ticket + comments |

---

## Database Schema

```sql
CREATE TABLE tickets (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    description TEXT NOT NULL,
    priority    TEXT NOT NULL DEFAULT 'Medium',   -- Low / Medium / High
    status      TEXT NOT NULL DEFAULT 'Open',      -- Open / In Progress / Closed
    category    TEXT NOT NULL DEFAULT 'General',
    assignee    TEXT DEFAULT '',
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE comments (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id  INTEGER NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
    author     TEXT NOT NULL DEFAULT 'Agent',
    body       TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
```

---

## Features

- **Dashboard** — total, open, in-progress, high-priority stat cards + category breakdown bars + 5 recent tickets
- **Ticket list** — search by keyword, filter by status / priority / category, all via GET params (bookmarkable URLs)
- **Create / Edit** — shared WTForms template, server-side validation with inline error messages, CSRF protection
- **Ticket detail** — full info, comment history, one-click status buttons, edit + delete actions
- **Comments** — threaded per ticket with author name and timestamp, cascade-deleted with the ticket
- **Context processor** — open count and high-priority count injected into every page for nav badges

---

## What to say in an interview

> "It follows the POST/Redirect/GET pattern — after a successful form submission, I redirect to the detail page instead of rendering directly, so refreshing the browser doesn't re-submit the form. WTForms handles CSRF automatically via flask-wtf. The models layer is pure sqlite3 with parameterised queries — I deliberately avoided an ORM so I could write readable SQL and understand what queries are actually running. The filter form uses GET instead of POST so the URL stays shareable and bookmarkable."

---

## Possible extensions (Project 07 capstone)

- Add user auth with Flask-Login (register, login, logout)
- Replace SQLite with PostgreSQL for Railway deploy
- Add email notifications with smtplib when a ticket is assigned (links to project 03)
- Add a Kanban board view (drag-and-drop columns for Open / In Progress / Closed)
- Add file attachment support with Flask's file upload handling

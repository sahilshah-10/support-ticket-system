"""
models.py
---------
All database logic lives here. Raw sqlite3 -- no ORM.
Clean parameterised queries so we're safe from SQL injection.

every function takes a connection, does one thing, and goes home.
that's called separation of concerns bestie.
"""

import sqlite3
from datetime import datetime

DB_FILE = "tickets.db"


def get_connection() -> sqlite3.Connection:
    """Open (or create) the SQLite database. Row factory lets us use column names."""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row   # row["title"] instead of row[1] -- we have standards
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """
    Create all tables. Safe to call every startup -- IF NOT EXISTS protects your data.
    run this once and forget about it. it just works.
    """
    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS tickets (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                title        TEXT    NOT NULL,
                description  TEXT    NOT NULL,
                priority     TEXT    NOT NULL DEFAULT 'Medium',
                status       TEXT    NOT NULL DEFAULT 'Open',
                category     TEXT    NOT NULL DEFAULT 'General',
                assignee     TEXT             DEFAULT '',
                created_at   TEXT    NOT NULL DEFAULT (datetime('now')),
                updated_at   TEXT    NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS comments (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id  INTEGER NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
                author     TEXT    NOT NULL DEFAULT 'Agent',
                body       TEXT    NOT NULL,
                created_at TEXT    NOT NULL DEFAULT (datetime('now'))
            );
        """)
        conn.commit()


# ── Ticket queries ────────────────────────────────────────────────────────────

def get_all_tickets(status=None, priority=None, category=None, search=None):
    """
    Fetch tickets with optional filters. Every filter is optional and composable.
    basically: give me everything or give me exactly what I asked for. no in-between.
    """
    query  = "SELECT * FROM tickets WHERE 1=1"
    params = []

    if status:
        query += " AND status = ?"
        params.append(status)
    if priority:
        query += " AND priority = ?"
        params.append(priority)
    if category:
        query += " AND category = ?"
        params.append(category)
    if search:
        query += " AND (title LIKE ? OR description LIKE ? OR assignee LIKE ?)"
        like = f"%{search}%"
        params.extend([like, like, like])

    query += " ORDER BY created_at DESC"

    with get_connection() as conn:
        return conn.execute(query, params).fetchall()


def get_ticket(ticket_id: int):
    """Fetch a single ticket by ID. Returns None if not found."""
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM tickets WHERE id = ?", (ticket_id,)
        ).fetchone()


def create_ticket(title, description, priority, category, assignee):
    """Insert a new ticket. Returns the new ticket's ID."""
    with get_connection() as conn:
        cur = conn.execute(
            """INSERT INTO tickets (title, description, priority, category, assignee)
               VALUES (?, ?, ?, ?, ?)""",
            (title, description, priority, category, assignee),
        )
        conn.commit()
        return cur.lastrowid  # the receipts


def update_ticket(ticket_id, title, description, priority, status, category, assignee):
    """Update all fields on an existing ticket. Also bumps updated_at."""
    with get_connection() as conn:
        conn.execute(
            """UPDATE tickets
               SET title=?, description=?, priority=?, status=?, category=?,
                   assignee=?, updated_at=datetime('now')
               WHERE id=?""",
            (title, description, priority, status, category, assignee, ticket_id),
        )
        conn.commit()


def delete_ticket(ticket_id: int):
    """Delete a ticket and all its comments (CASCADE handles the comments)."""
    with get_connection() as conn:
        conn.execute("DELETE FROM tickets WHERE id = ?", (ticket_id,))
        conn.commit()


def update_status(ticket_id: int, new_status: str):
    """Quick status-only update -- used by the kanban-style status buttons."""
    with get_connection() as conn:
        conn.execute(
            "UPDATE tickets SET status=?, updated_at=datetime('now') WHERE id=?",
            (new_status, ticket_id),
        )
        conn.commit()


# ── Comment queries ───────────────────────────────────────────────────────────

def get_comments(ticket_id: int):
    """Get all comments for a ticket, oldest first."""
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM comments WHERE ticket_id = ? ORDER BY created_at ASC",
            (ticket_id,),
        ).fetchall()


def add_comment(ticket_id: int, author: str, body: str):
    """Add a comment to a ticket. Also bumps the ticket's updated_at."""
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO comments (ticket_id, author, body) VALUES (?, ?, ?)",
            (ticket_id, author, body),
        )
        conn.execute(
            "UPDATE tickets SET updated_at=datetime('now') WHERE id=?",
            (ticket_id,),
        )
        conn.commit()


# ── Dashboard stats ───────────────────────────────────────────────────────────

def get_stats():
    """
    Returns counts for the dashboard summary cards.
    the number that tells you how much trouble you're actually in.
    """
    with get_connection() as conn:
        total    = conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
        open_ct  = conn.execute("SELECT COUNT(*) FROM tickets WHERE status='Open'").fetchone()[0]
        prog_ct  = conn.execute("SELECT COUNT(*) FROM tickets WHERE status='In Progress'").fetchone()[0]
        closed_ct= conn.execute("SELECT COUNT(*) FROM tickets WHERE status='Closed'").fetchone()[0]
        high_ct  = conn.execute("SELECT COUNT(*) FROM tickets WHERE priority='High' AND status != 'Closed'").fetchone()[0]

        by_category = conn.execute(
            "SELECT category, COUNT(*) as cnt FROM tickets GROUP BY category ORDER BY cnt DESC"
        ).fetchall()

        recent = conn.execute(
            "SELECT * FROM tickets ORDER BY created_at DESC LIMIT 5"
        ).fetchall()

    return {
        "total":       total,
        "open":        open_ct,
        "in_progress": prog_ct,
        "closed":      closed_ct,
        "high_priority": high_ct,
        "by_category": by_category,
        "recent":      recent,
    }

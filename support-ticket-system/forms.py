"""
forms.py
--------
WTForms definitions for all user-facing forms.
Server-side validation + CSRF protection out of the box.

WTForms said "i got the validation" and honestly we trust it.
"""

from flask_wtf import FlaskForm
from wtforms import SelectField, StringField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional

# ── Choices ───────────────────────────────────────────────────────────────────
# defined once, used everywhere -- single source of truth

PRIORITY_CHOICES = [
    ("Low",    "Low"),
    ("Medium", "Medium"),
    ("High",   "High"),
]

STATUS_CHOICES = [
    ("Open",        "Open"),
    ("In Progress", "In Progress"),
    ("Closed",      "Closed"),
]

CATEGORY_CHOICES = [
    ("General",     "General"),
    ("Hardware",    "Hardware"),
    ("Software",    "Software"),
    ("Network",     "Network"),
    ("Access",      "Access / Permissions"),
    ("Email",       "Email"),
    ("Other",       "Other"),
]


# ── Ticket form ───────────────────────────────────────────────────────────────

class TicketForm(FlaskForm):
    """
    Used for both creating and editing tickets.
    Same form, two routes -- DRY principle doing its thing.
    """
    title = StringField(
        "Title",
        validators=[
            DataRequired(message="Title is required."),
            Length(min=5, max=120, message="Title must be between 5 and 120 characters."),
        ],
        render_kw={"placeholder": "Brief summary of the issue"},
    )

    description = TextAreaField(
        "Description",
        validators=[
            DataRequired(message="Description is required."),
            Length(min=10, message="Please provide at least 10 characters of detail."),
        ],
        render_kw={"placeholder": "Describe the issue in detail...", "rows": 5},
    )

    priority = SelectField(
        "Priority",
        choices=PRIORITY_CHOICES,
        default="Medium",
        validators=[DataRequired()],
    )

    category = SelectField(
        "Category",
        choices=CATEGORY_CHOICES,
        default="General",
        validators=[DataRequired()],
    )

    assignee = StringField(
        "Assignee",
        validators=[Optional(), Length(max=80)],
        render_kw={"placeholder": "Name or email (optional)"},
    )

    # status only shown on the edit form -- new tickets always start as Open
    status = SelectField(
        "Status",
        choices=STATUS_CHOICES,
        default="Open",
        validators=[DataRequired()],
    )


# ── Comment form ──────────────────────────────────────────────────────────────

class CommentForm(FlaskForm):
    """Quick comment form shown at the bottom of the ticket detail page."""
    author = StringField(
        "Your name",
        validators=[
            DataRequired(message="Name is required."),
            Length(max=80),
        ],
        render_kw={"placeholder": "Your name"},
    )

    body = TextAreaField(
        "Comment",
        validators=[
            DataRequired(message="Comment cannot be empty."),
            Length(min=2, max=2000),
        ],
        render_kw={"placeholder": "Add a note or update...", "rows": 3},
    )


# ── Filter form ───────────────────────────────────────────────────────────────

class FilterForm(FlaskForm):
    """
    GET-only filter form on the ticket list page.
    No CSRF needed for GET forms -- we disable it here.
    """
    class Meta:
        csrf = False   # GET form, no state change, no CSRF needed

    status   = SelectField("Status",   choices=[("", "All Statuses")]   + STATUS_CHOICES,   default="")
    priority = SelectField("Priority", choices=[("", "All Priorities")] + PRIORITY_CHOICES, default="")
    category = SelectField("Category", choices=[("", "All Categories")] + CATEGORY_CHOICES, default="")
    search   = StringField("Search",   render_kw={"placeholder": "Search tickets..."})

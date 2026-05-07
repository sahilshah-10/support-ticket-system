"""
app.py
------
Flask application -- all routes live here.
Thin controllers: validate form, call model function, redirect or render.

routes are like airport gates. they don't do the flying, they just get you there.
"""

import os
from flask import Flask, flash, redirect, render_template, request, url_for
from forms import CommentForm, FilterForm, TicketForm
import models

app = Flask(__name__, template_folder="app/templates", static_folder="app/static")

# secret key for CSRF tokens and session signing
# in production you'd load this from an env variable -- never hardcode in real life
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-in-prod")
app.config["WTF_CSRF_ENABLED"] = True


# ── Context processors ────────────────────────────────────────────────────────

@app.context_processor
def inject_globals():
    """
    Inject variables into every template automatically.
    This is how nav badges stay up-to-date without passing stats to every route.
    """
    stats = models.get_stats()
    return dict(
        nav_open=stats["open"],
        nav_high=stats["high_priority"],
    )


# ── Dashboard ─────────────────────────────────────────────────────────────────

@app.route("/")
def dashboard():
    """
    Home page. Shows summary stats and the 5 most recent tickets.
    the bird's eye view. the roman empire of this app.
    """
    stats = models.get_stats()
    return render_template("dashboard.html", stats=stats)


# ── Ticket list ───────────────────────────────────────────────────────────────

@app.route("/tickets")
def ticket_list():
    """
    List all tickets with optional filters.
    All filters come from GET params so the URL is bookmarkable and shareable.
    """
    form = FilterForm(request.args)  # populate from query string

    tickets = models.get_all_tickets(
        status   = form.status.data   or None,
        priority = form.priority.data or None,
        category = form.category.data or None,
        search   = form.search.data   or None,
    )
    return render_template("ticket_list.html", tickets=tickets, form=form)


# ── Create ticket ─────────────────────────────────────────────────────────────

@app.route("/tickets/new", methods=["GET", "POST"])
def new_ticket():
    """
    GET  -- show the blank ticket creation form
    POST -- validate and save, then redirect to the new ticket's detail page
    POST/REDIRECT/GET pattern so refreshing doesn't double-submit. classic.
    """
    form = TicketForm()

    if form.validate_on_submit():
        ticket_id = models.create_ticket(
            title       = form.title.data,
            description = form.description.data,
            priority    = form.priority.data,
            category    = form.category.data,
            assignee    = form.assignee.data,
        )
        flash(f"Ticket #{ticket_id} created successfully.", "success")
        return redirect(url_for("ticket_detail", ticket_id=ticket_id))

    return render_template("ticket_form.html", form=form, mode="create")


# ── Ticket detail ─────────────────────────────────────────────────────────────

@app.route("/tickets/<int:ticket_id>")
def ticket_detail(ticket_id):
    """
    Show full ticket info + comment history + comment form.
    if the ticket doesn't exist we return a 404 like professionals.
    """
    ticket = models.get_ticket(ticket_id)
    if not ticket:
        flash(f"Ticket #{ticket_id} not found.", "danger")
        return redirect(url_for("ticket_list"))

    comments     = models.get_comments(ticket_id)
    comment_form = CommentForm()
    return render_template(
        "ticket_detail.html",
        ticket=ticket,
        comments=comments,
        comment_form=comment_form,
    )


# ── Add comment ───────────────────────────────────────────────────────────────

@app.route("/tickets/<int:ticket_id>/comment", methods=["POST"])
def add_comment(ticket_id):
    """POST only. Validates comment form and adds comment to the ticket."""
    ticket = models.get_ticket(ticket_id)
    if not ticket:
        flash("Ticket not found.", "danger")
        return redirect(url_for("ticket_list"))

    form = CommentForm()
    if form.validate_on_submit():
        models.add_comment(
            ticket_id = ticket_id,
            author    = form.author.data,
            body      = form.body.data,
        )
        flash("Comment added.", "success")
    else:
        for field, errors in form.errors.items():
            for error in errors:
                flash(f"{error}", "danger")

    return redirect(url_for("ticket_detail", ticket_id=ticket_id))


# ── Edit ticket ───────────────────────────────────────────────────────────────

@app.route("/tickets/<int:ticket_id>/edit", methods=["GET", "POST"])
def edit_ticket(ticket_id):
    """
    GET  -- show the form pre-filled with current values
    POST -- validate and save changes
    same TicketForm as create, just pre-populated. one form to rule them all.
    """
    ticket = models.get_ticket(ticket_id)
    if not ticket:
        flash(f"Ticket #{ticket_id} not found.", "danger")
        return redirect(url_for("ticket_list"))

    form = TicketForm()

    if form.validate_on_submit():
        models.update_ticket(
            ticket_id   = ticket_id,
            title       = form.title.data,
            description = form.description.data,
            priority    = form.priority.data,
            status      = form.status.data,
            category    = form.category.data,
            assignee    = form.assignee.data,
        )
        flash(f"Ticket #{ticket_id} updated.", "success")
        return redirect(url_for("ticket_detail", ticket_id=ticket_id))

    # on GET, pre-populate the form with existing ticket data
    if request.method == "GET":
        form.title.data       = ticket["title"]
        form.description.data = ticket["description"]
        form.priority.data    = ticket["priority"]
        form.status.data      = ticket["status"]
        form.category.data    = ticket["category"]
        form.assignee.data    = ticket["assignee"]

    return render_template("ticket_form.html", form=form, ticket=ticket, mode="edit")


# ── Quick status update ───────────────────────────────────────────────────────

@app.route("/tickets/<int:ticket_id>/status", methods=["POST"])
def update_status(ticket_id):
    """
    One-click status change from the detail page or list.
    No full form needed -- just a POST with a status field.
    """
    new_status = request.form.get("status")
    valid = ["Open", "In Progress", "Closed"]
    if new_status not in valid:
        flash("Invalid status.", "danger")
        return redirect(url_for("ticket_detail", ticket_id=ticket_id))

    models.update_status(ticket_id, new_status)
    flash(f"Status updated to '{new_status}'.", "success")
    return redirect(url_for("ticket_detail", ticket_id=ticket_id))


# ── Delete ticket ─────────────────────────────────────────────────────────────

@app.route("/tickets/<int:ticket_id>/delete", methods=["POST"])
def delete_ticket(ticket_id):
    """
    POST only -- delete a ticket and its comments.
    GET requests can't delete things. that's not paranoia, that's just good HTTP.
    """
    ticket = models.get_ticket(ticket_id)
    if not ticket:
        flash("Ticket not found.", "danger")
        return redirect(url_for("ticket_list"))

    models.delete_ticket(ticket_id)
    flash(f"Ticket #{ticket_id} deleted.", "success")
    return redirect(url_for("ticket_list"))


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    models.init_db()  # make sure tables exist before the first request hits
    app.run(debug=True, port=5000)

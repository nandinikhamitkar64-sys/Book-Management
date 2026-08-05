"""
Book Manager - MVP
Flask + Jinja + SQLite, single-file backend.

Data model
----------
books
    id            INTEGER PK AUTOINCREMENT
    title         TEXT NOT NULL
    author        TEXT NOT NULL
    price         REAL NOT NULL DEFAULT 0
    category      TEXT
    status        TEXT NOT NULL DEFAULT 'Unread'   -- 'Unread' | 'Completed'
    created_at    TEXT NOT NULL                     -- ISO datetime, set at insert time

Indexes
    idx_books_category  -> speeds up the dashboard's GROUP BY category queries
    idx_books_author    -> speeds up future author search/filtering

Design notes
------------
- "Mark done" does NOT create a new row -- it flips `status` on the existing
  book between 'Unread' and 'Completed'. Clicking it repeatedly just toggles
  back and forth, so there's no way to create duplicate "done" records.
- Deleting a book is a hard delete of that single row. There's no related
  child table in this MVP, so there's nothing to cascade.
- Duplicate titles are allowed on purpose (a user may own more than one copy
  of the same book) -- see edge cases in the docstring below.
"""

import sqlite3
from pathlib import Path
from datetime import datetime

from flask import Flask, render_template, request, redirect, url_for, abort, g

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "storage" / "db.sqlite"

app = Flask(__name__)


# ----------------------------------------------------------------------------
# Database helpers
# ----------------------------------------------------------------------------

def get_db():
    """Return a request-scoped SQLite connection (created once per request)."""
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create the storage folder + table/indexes if they don't exist yet."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS books (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            title         TEXT NOT NULL,
            author        TEXT NOT NULL,
            price         REAL NOT NULL DEFAULT 0,
            category      TEXT,
            status        TEXT NOT NULL DEFAULT 'Unread',
            created_at    TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_books_category ON books (category);
        CREATE INDEX IF NOT EXISTS idx_books_author ON books (author);
        """
    )
    conn.commit()
    conn.close()


def parse_price(raw_price):
    """
    Parse a price form value into a float.
    Returns (price, error_message). error_message is None on success.
    """
    raw_price = (raw_price or "").strip()
    if raw_price == "":
        return 0.0, None
    try:
        price = float(raw_price)
    except ValueError:
        return None, "Price must be a number."
    if price < 0:
        return None, "Price cannot be negative."
    return price, None


def validate_book_form(title, author, price):
    """Shared validation for add + edit forms. Returns a list of errors."""
    errors = []
    if not title:
        errors.append("Book name is required.")
    if not author:
        errors.append("Author is required.")
    if price is None:
        errors.append("Price must be a non-negative number.")
    return errors


# ----------------------------------------------------------------------------
# Routes
# ----------------------------------------------------------------------------

@app.route("/")
def home():
    """List every book with mark-done / details / edit / delete actions."""
    db = get_db()
    books = db.execute("SELECT * FROM books ORDER BY created_at DESC, id DESC").fetchall()
    return render_template("home.html", books=books)


@app.route("/books/add/", methods=["GET", "POST"])
def add_book():
    """Create a new book."""
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        category = request.form.get("category", "").strip()
        price, price_error = parse_price(request.form.get("price", ""))

        errors = validate_book_form(title, author, price)
        if price_error and price_error not in errors:
            errors.append(price_error)

        if errors:
            form_book = {
                "id": None, "title": title, "author": author,
                "category": category, "price": request.form.get("price", ""),
            }
            return render_template("add_books.html", errors=errors, book=form_book)

        db = get_db()
        db.execute(
            """INSERT INTO books (title, author, price, category, status, created_at)
               VALUES (?, ?, ?, ?, 'Unread', ?)""",
            (title, author, price, category or None, datetime.now().isoformat(timespec="seconds")),
        )
        db.commit()
        return redirect(url_for("home"))

    return render_template(
        "add_books.html",
        errors=None,
        book={"id": None, "title": "", "author": "", "category": "", "price": ""},
    )


@app.route("/books/edit/<int:book_id>/", methods=["GET", "POST"])
def edit_book(book_id):
    """Update an existing book's details."""
    db = get_db()
    book = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    if book is None:
        abort(404)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        category = request.form.get("category", "").strip()
        price, price_error = parse_price(request.form.get("price", ""))

        errors = validate_book_form(title, author, price)
        if price_error and price_error not in errors:
            errors.append(price_error)

        if errors:
            form_book = {
                "id": book_id, "title": title, "author": author,
                "category": category, "price": request.form.get("price", ""),
            }
            return render_template("edit_book.html", errors=errors, book=form_book)

        db.execute(
            "UPDATE books SET title = ?, author = ?, price = ?, category = ? WHERE id = ?",
            (title, author, price, category or None, book_id),
        )
        db.commit()
        return redirect(url_for("book_details", book_id=book_id))

    return render_template("edit_book.html", errors=None, book=book)


@app.route("/books/delete/<int:book_id>", methods=["POST"])
def delete_book(book_id):
    """Delete a single book."""
    db = get_db()
    book = db.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
    if book is None:
        abort(404)
    db.execute("DELETE FROM books WHERE id = ?", (book_id,))
    db.commit()
    return redirect(url_for("home"))


@app.route("/books/details/<int:book_id>")
def book_details(book_id):
    """Show full details for one book."""
    db = get_db()
    book = db.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    if book is None:
        abort(404)
    return render_template("details.html", book=book)


@app.route("/books/status/<int:book_id>", methods=["POST"])
def toggle_status(book_id):
    """Toggle a book's status between Unread and Completed (no new rows)."""
    db = get_db()
    book = db.execute("SELECT id, status FROM books WHERE id = ?", (book_id,)).fetchone()
    if book is None:
        abort(404)

    new_status = "Unread" if book["status"] == "Completed" else "Completed"
    db.execute("UPDATE books SET status = ? WHERE id = ?", (new_status, book_id))
    db.commit()

    next_url = request.form.get("next") or url_for("home")
    return redirect(next_url)


@app.route("/books/dashboard/")
def dashboard():
    """Analytics: totals, category breakdown, price-by-category."""
    db = get_db()

    total_books = db.execute("SELECT COUNT(*) AS c FROM books").fetchone()["c"]
    completed_books = db.execute(
        "SELECT COUNT(*) AS c FROM books WHERE status = 'Completed'"
    ).fetchone()["c"]
    pending_books = total_books - completed_books

    category_rows = db.execute(
        """SELECT COALESCE(category, 'Uncategorized') AS category, COUNT(*) AS count
           FROM books GROUP BY category ORDER BY count DESC"""
    ).fetchall()
    category_labels = [r["category"] for r in category_rows]
    category_counts = [r["count"] for r in category_rows]

    price_rows = db.execute(
        """SELECT COALESCE(category, 'Uncategorized') AS category, SUM(price) AS total_price
           FROM books GROUP BY category ORDER BY total_price DESC"""
    ).fetchall()
    price_labels = [r["category"] for r in price_rows]
    price_totals = [round(r["total_price"] or 0, 2) for r in price_rows]

    return render_template(
        "dashboard.html",
        total_books=total_books,
        completed_books=completed_books,
        pending_books=pending_books,
        category_labels=category_labels,
        category_counts=category_counts,
        price_labels=price_labels,
        price_totals=price_totals,
    )


# ----------------------------------------------------------------------------
# Startup
# ----------------------------------------------------------------------------

init_db()

if __name__ == "__main__":
    app.run(debug=True)
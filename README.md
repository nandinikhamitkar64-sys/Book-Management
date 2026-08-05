# Book Manager

A minimal personal book-tracking web app built with Flask, Jinja templates, and SQLite. Add books, mark them as read, edit or delete them, and view simple analytics on a dashboard.

## Tech stack

- **Backend:** Flask
- **Templates:** Jinja2
- **Database:** SQLite (`storage/db.sqlite`)
- **Styling:** Bootstrap 5 (via CDN)
- **Charts:** Chart.js (via CDN)
- **Background animation:** Three.js (via CDN, decorative only — dashboard page)

No JS framework, no build step, no `static/` folder. Everything runs off a single Flask app and five templates.

## Project structure

```
book-manager/
├── app.py                     # Flask app: routes, DB setup, validation, analytics
├── templates/
│   ├── home.html               # list all books, mark done / edit / delete, add + dashboard links
│   ├── add_books.html          # form to create a new book
│   ├── edit_book.html          # form to update an existing book
│   ├── details.html            # full details for one book + mark done / edit / delete
│   └── dashboard.html          # totals + Chart.js graphs + Three.js background
└── storage/
    └── db.sqlite                # created automatically on first run
```

## Setup

Requires Python 3 and Flask.

```bash
pip install flask
```

Run the app from inside the `book-manager/` folder:

```bash
python app.py
```

The app creates `storage/db.sqlite` and the `books` table automatically the first time it runs — no manual DB setup needed. By default it's available at `http://127.0.0.1:5000`.

## Data model

**`books` table**

| Column       | Type    | Notes                                      |
|--------------|---------|---------------------------------------------|
| `id`         | INTEGER | Primary key, autoincrement                  |
| `title`      | TEXT    | Required                                    |
| `author`     | TEXT    | Required                                    |
| `price`      | REAL    | Defaults to 0, must be ≥ 0                  |
| `category`   | TEXT    | Optional                                    |
| `status`     | TEXT    | `'Unread'` or `'Completed'`, defaults to `'Unread'` |
| `created_at` | TEXT    | ISO datetime, set automatically on insert   |

**Indexes:** `idx_books_category` and `idx_books_author`, for faster dashboard grouping and future author search.

## Routes

| Method   | Path                     | Purpose                              | Template          |
|----------|--------------------------|---------------------------------------|-------------------|
| GET      | `/`                      | List all books                        | `home.html`       |
| GET/POST | `/books/add/`            | Show / submit new-book form           | `add_books.html`  |
| GET/POST | `/books/edit/<id>/`      | Show / submit edit form               | `edit_book.html`  |
| POST     | `/books/delete/<id>`     | Delete a book                         | redirect → `/`    |
| GET      | `/books/details/<id>`    | Show one book's full details          | `details.html`    |
| POST     | `/books/status/<id>`     | Toggle Unread ⇄ Completed             | redirect back     |
| GET      | `/books/dashboard/`      | Analytics + charts                    | `dashboard.html`  |

## Features

- Full CRUD on books (create, read, update, delete)
- "Mark done" toggles a book's existing status rather than creating a new record — clicking it repeatedly just flips it back and forth, so there's no risk of duplicate entries
- Validation: title and author can't be empty; price must be a non-negative number
- Deleting a book is a straightforward single-row delete (no related history to clean up)
- Duplicate titles are allowed on purpose — a user may own more than one copy of the same book
- Dashboard shows total / completed / pending counts, a category breakdown (pie chart), reading status (doughnut chart), and total price per category (bar chart)
- Dashboard also has a decorative floating-particle background via Three.js — purely visual, and if the CDN fails to load the rest of the page still works fine

## Known limitations (by design, for the MVP)

- No pagination, search, or filtering on the book list — fine for a personal collection, would need adding for a large one
- No authentication — single-user, local use only
- No image/cover upload for books

## Notes for iterating later

- Styling is plain Bootstrap; swap in custom CSS or a different theme whenever you're ready
- Search/filter/pagination on `home.html` would be the most natural next addition
- A `notes` or `rating` column could be added to `books` without touching the rest of the schema

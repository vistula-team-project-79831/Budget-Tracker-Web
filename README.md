# Budget Tracker Web

Web application for tracking income and expenses. Semester project for Team Project IT.

**Live application:** https://budgettracker79836.pythonanywhere.com/
(example data is in December 2026)

It is based on our earlier console program in C++:
https://github.com/Vladyslav-Honcharenko79836/Personal-Budget-Tracker

## Authors

- Vladyslav Honcharenko (79836) - backend, database, web page, tests
- Mikhail Shcherbin (79831) - date range filter for transactions (API, web page, test), [Pull Request #1](https://github.com/vistula-team-project-79836/Budget-Tracker-Web/pull/1)

## What it can do

- add, edit and delete transactions
- add and delete categories
- filter transactions by month, category and date range
- show income, expenses and balance for a month
- set a monthly limit for a category and show a warning when it is exceeded

## Technologies

Python, Flask, SQLite, HTML, CSS, JavaScript.

## How to run

You need Python 3.10 or newer.

```
pip install -r requirements.txt
python app.py
```

Then open http://localhost:5000

The database file `budget.db` is created at the first start. Data stays there after restart.

Tests:

```
python -m pytest
```

## Deployment

The application runs on PythonAnywhere (free account). The project is cloned from GitHub
and the WSGI file imports `app` from `app.py`. The database is the same SQLite file on the server.

## Architecture

```
Browser (index.html, app.js)  -->  Flask REST API (app.py)  -->  SQLite (budget.db)
```

The page sends requests to the API with `fetch`. The API checks the data, runs SQL queries
and returns JSON.

There are two tables (see `schema.sql`): `categories` and `transactions`. One category can have
many transactions, `transactions.category_id` is a foreign key.

## API

| Method | URL | Description |
|---|---|---|
| GET | /api/transactions | all transactions, optional filters `?month=2026-12&category_id=2&from=2026-12-01&to=2026-12-15` |
| GET | /api/transactions/1 | one transaction |
| POST | /api/transactions | add |
| PUT | /api/transactions/1 | edit |
| DELETE | /api/transactions/1 | delete |
| GET | /api/categories | all categories |
| POST | /api/categories | add |
| PUT | /api/categories/1 | change monthly limit |
| DELETE | /api/categories/1 | delete, only if the category has no transactions |
| GET | /api/summary?month=2026-12 | income, expenses and balance |

Example of POST /api/transactions:

```json
{"amount": 25.50, "date": "2026-12-20", "category_id": 2, "description": "Lunch"}
```

Response (201):

```json
{"id": 1, "amount": 25.5, "date": "2026-12-20", "description": "Lunch", "category_id": 2, "category": "Food", "type": "expense"}
```

If the data is wrong, the API returns 400 and a message:

```json
{"error": "Date must be YYYY-MM-DD"}
```

## Screenshots

![Main page](doc/01-main-page.png)

![Filter by category](doc/02-filter.png)

![Error message](doc/03-error-message.png)

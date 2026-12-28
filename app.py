import os
import sqlite3
from datetime import datetime

from flask import Flask, jsonify, request

app = Flask(__name__)
DATABASE = "budget.db"


def get_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def create_database():
    # only the first time, when there is no file yet
    if not os.path.exists(DATABASE):
        db = get_db()
        with open("schema.sql") as file:
            db.executescript(file.read())
        db.close()


def select(sql, params=()):
    db = get_db()
    rows = db.execute(sql, params).fetchall()
    db.close()
    return [dict(row) for row in rows]


def execute(sql, params=()):
    db = get_db()
    try:
        cursor = db.execute(sql, params)
        db.commit()
        return cursor.lastrowid
    finally:
        db.close()


def check_amount(value):
    try:
        amount = round(float(value), 2)
    except (TypeError, ValueError):
        return None
    if amount > 0 and amount <= 1000000:
        return amount
    return None


def check_date(value, date_format):
    try:
        datetime.strptime(value, date_format)
        return True
    except (TypeError, ValueError):
        return False


@app.route("/")
def index():
    return app.send_static_file("index.html")


# categories

@app.route("/api/categories", methods=["GET"])
def get_categories():
    return jsonify(select("SELECT * FROM categories ORDER BY name"))


@app.route("/api/categories", methods=["POST"])
def add_category():
    data = request.get_json()
    name = str(data.get("name", "")).strip()
    if name == "":
        return jsonify({"error": "Name is required"}), 400
    if data.get("type") not in ["income", "expense"]:
        return jsonify({"error": "Type must be income or expense"}), 400

    limit = None
    if data.get("monthly_limit"):
        limit = check_amount(data["monthly_limit"])
        if limit is None:
            return jsonify({"error": "Wrong limit"}), 400

    try:
        new_id = execute("INSERT INTO categories (name, type, monthly_limit) VALUES (?, ?, ?)",
                         (name, data["type"], limit))
    except sqlite3.IntegrityError:
        return jsonify({"error": "This category already exists"}), 409
    return jsonify(select("SELECT * FROM categories WHERE id = ?", (new_id,))[0]), 201


@app.route("/api/categories/<int:id>", methods=["PUT"])
def change_limit(id):
    if not select("SELECT * FROM categories WHERE id = ?", (id,)):
        return jsonify({"error": "Category not found"}), 404

    data = request.get_json()
    limit = None
    if data.get("monthly_limit"):
        limit = check_amount(data["monthly_limit"])
        if limit is None:
            return jsonify({"error": "Wrong limit"}), 400

    execute("UPDATE categories SET monthly_limit = ? WHERE id = ?", (limit, id))
    return jsonify(select("SELECT * FROM categories WHERE id = ?", (id,))[0])


@app.route("/api/categories/<int:id>", methods=["DELETE"])
def delete_category(id):
    if not select("SELECT * FROM categories WHERE id = ?", (id,)):
        return jsonify({"error": "Category not found"}), 404
    try:
        execute("DELETE FROM categories WHERE id = ?", (id,))
    except sqlite3.IntegrityError:
        # foreign key: some transactions use this category
        return jsonify({"error": "This category has transactions"}), 409
    return "", 204


# transactions

SELECT_TRANSACTIONS = """
    SELECT transactions.*, categories.name AS category, categories.type
    FROM transactions
    JOIN categories ON categories.id = transactions.category_id
"""


def check_transaction(data):
    if check_amount(data.get("amount")) is None:
        return "Amount must be a number from 0.01 to 1000000"
    if not check_date(data.get("date"), "%Y-%m-%d"):
        return "Date must be YYYY-MM-DD"
    if not select("SELECT * FROM categories WHERE id = ?", (str(data.get("category_id")),)):
        return "Category not found"
    return None


@app.route("/api/transactions", methods=["GET"])
def get_transactions():
    month = request.args.get("month", "")
    category_id = request.args.get("category_id", "")
    date_from = request.args.get("from", "")
    date_to = request.args.get("to", "")

    for date in [date_from, date_to]:
        # dates are compared as text, so 2026-1-5 is not allowed here
        if date != "" and (len(date) != 10 or not check_date(date, "%Y-%m-%d")):
            return jsonify({"error": "Date must be YYYY-MM-DD"}), 400
    if date_from != "" and date_to != "" and date_from > date_to:
        # same as in the C++ version
        date_from, date_to = date_to, date_from

    sql = SELECT_TRANSACTIONS + " WHERE date LIKE ?"
    params = [month + "%"]
    if category_id != "":
        sql += " AND category_id = ?"
        params.append(category_id)
    if date_from != "":
        sql += " AND date >= ?"
        params.append(date_from)
    if date_to != "":
        sql += " AND date <= ?"
        params.append(date_to)
    sql += " ORDER BY date DESC, transactions.id DESC"
    return jsonify(select(sql, params))


@app.route("/api/transactions/<int:id>", methods=["GET"])
def get_transaction(id):
    rows = select(SELECT_TRANSACTIONS + " WHERE transactions.id = ?", (id,))
    if not rows:
        return jsonify({"error": "Transaction not found"}), 404
    return jsonify(rows[0])


@app.route("/api/transactions", methods=["POST"])
def add_transaction():
    data = request.get_json()
    error = check_transaction(data)
    if error:
        return jsonify({"error": error}), 400

    new_id = execute(
        "INSERT INTO transactions (amount, date, description, category_id) VALUES (?, ?, ?, ?)",
        (check_amount(data["amount"]), data["date"], str(data.get("description", "")),
         data["category_id"]))
    return get_transaction(new_id), 201


@app.route("/api/transactions/<int:id>", methods=["PUT"])
def edit_transaction(id):
    if not select("SELECT * FROM transactions WHERE id = ?", (id,)):
        return jsonify({"error": "Transaction not found"}), 404

    data = request.get_json()
    error = check_transaction(data)
    if error:
        return jsonify({"error": error}), 400

    execute(
        "UPDATE transactions SET amount = ?, date = ?, description = ?, category_id = ? WHERE id = ?",
        (check_amount(data["amount"]), data["date"], str(data.get("description", "")),
         data["category_id"], id))
    return get_transaction(id)


@app.route("/api/transactions/<int:id>", methods=["DELETE"])
def delete_transaction(id):
    if not select("SELECT * FROM transactions WHERE id = ?", (id,)):
        return jsonify({"error": "Transaction not found"}), 404
    execute("DELETE FROM transactions WHERE id = ?", (id,))
    return "", 204


# income, expenses and balance for one month

@app.route("/api/summary", methods=["GET"])
def get_summary():
    month = request.args.get("month")
    if not check_date(month, "%Y-%m"):
        return jsonify({"error": "Month must be YYYY-MM"}), 400

    categories = select("SELECT * FROM categories ORDER BY name")
    income = 0
    expenses = 0
    for category in categories:
        rows = select("SELECT SUM(amount) AS total FROM transactions "
                      "WHERE category_id = ? AND date LIKE ?", (category["id"], month + "%"))
        total = round(rows[0]["total"] or 0, 2)
        limit = category["monthly_limit"]
        category["total"] = total
        category["over_limit"] = limit is not None and total > limit
        if category["type"] == "income":
            income += total
        else:
            expenses += total

    return jsonify({
        "month": month,
        "income": round(income, 2),
        "expenses": round(expenses, 2),
        "balance": round(income - expenses, 2),
        "categories": categories
    })


if __name__ == "__main__":
    create_database()
    app.run(port=5000)

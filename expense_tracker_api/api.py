from datetime import date
from decimal import Decimal, InvalidOperation
from flask import Blueprint, g, jsonify, request
from .auth import error_response
from .extensions import db
from .models import Expense, User
from .security import admin_required, token_required

api_bp = Blueprint("api", __name__)

@api_bp.get("/health")
def health():
    return jsonify({"status": "ok"}), 200

@api_bp.get("/admin/ping")
@token_required
def admin_ping():
    if g.role != "admin":
        return jsonify({
            "code": "forbidden",
            "message": "Admin privileges required",
            "fields": {},
        }), 403

    return jsonify({
        "status": "ok",
        "message": "Welcome, admin",
        "user_id": g.user_id,
        "role": g.role,
    }), 200

@api_bp.get("/admin/stats")
@admin_required
def admin_stats():
    total_users = User.query.count()
    return jsonify({
        "status": "ok",
        "total_users": total_users,
    }), 200

@api_bp.route("/expenses", methods=["POST"])
@token_required
def create_expense():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response(400, "validation_error", "Invalid input", {"body": "Request body must be JSON"})

    fields = {}

    raw_title = data.get("title")
    title = ""
    if not isinstance(raw_title, str) or not raw_title.strip():
        fields["title"] = "Title is required"
    else:
        title = raw_title.strip()
        if len(title) > 255:
            fields["title"] = "Title must be at most 255 characters long"

    raw_amount = data.get("amount")
    amount = None
    if raw_amount is None or isinstance(raw_amount, bool):
        fields["amount"] = "Amount is required"
    else:
        try:
            amount = Decimal(str(raw_amount))
            if not amount.is_finite() or amount <= 0:
                fields["amount"] = "Amount must be greater than 0"
        except (InvalidOperation, ValueError):
            fields["amount"] = "Amount must be a valid number"

    raw_category = data.get("category")
    category = ""
    if not isinstance(raw_category, str) or not raw_category.strip():
        fields["category"] = "Category is required"
    else:
        category = raw_category.strip()
        if len(category) > 100:
            fields["category"] = "Category must be at most 100 characters long"

    raw_spent_on = data.get("spent_on")
    spent_on = None
    if not isinstance(raw_spent_on, str) or not raw_spent_on.strip():
        fields["spent_on"] = "Spent on date is required"
    else:
        try:
            spent_on = date.fromisoformat(raw_spent_on.strip())
        except ValueError:
            fields["spent_on"] = "Spent on must be a valid YYYY-MM-DD date"

    raw_notes = data.get("notes")
    notes = None
    if raw_notes is not None:
        if not isinstance(raw_notes, str):
            fields["notes"] = "Notes must be a string"
        else:
            notes = raw_notes.strip() or None

    if fields:
        return error_response(400, "validation_error", "Invalid input", fields)

    expense = Expense(
        user_id=g.user_id,
        title=title,
        amount=amount,
        category=category,
        spent_on=spent_on,
        notes=notes,
    )
    db.session.add(expense)
    db.session.commit()

    return jsonify(expense.to_dict()), 201

@api_bp.route("/expenses", methods=["GET"])
@token_required
def list_expenses():
    expenses = Expense.query.filter_by(user_id=g.user_id).all()
    return jsonify([expense.to_dict() for expense in expenses]), 200

@api_bp.route("/expenses/<int:expense_id>", methods=["GET"])
@token_required
def get_expense(expense_id: int):
    expense = Expense.query.filter_by(id=expense_id, user_id=g.user_id).first()
    if not expense:
        return error_response(404, "not_found", "Expense not found")
    return jsonify(expense.to_dict()), 200

@api_bp.route("/expenses/<int:expense_id>", methods=["PATCH"])
@token_required
def update_expense(expense_id: int):
    expense = Expense.query.filter_by(id=expense_id, user_id=g.user_id).first()
    if not expense:
        return error_response(404, "not_found", "Expense not found")

    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return error_response(400, "validation_error", "Invalid input", {"body": "Request body must be JSON"})

    allowed_fields = {"title", "amount", "category", "spent_on", "notes"}
    disallowed = set(data.keys()) - allowed_fields
    if disallowed:
        fields = {key: "Field cannot be modified" for key in sorted(disallowed)}
        return error_response(400, "validation_error", "Invalid input", fields)

    fields = {}

    if "title" in data:
        raw_title = data["title"]
        if not isinstance(raw_title, str) or not raw_title.strip():
            fields["title"] = "Title is required"
        else:
            title = raw_title.strip()
            if len(title) > 255:
                fields["title"] = "Title must be at most 255 characters long"
            else:
                expense.title = title

    if "amount" in data:
        raw_amount = data["amount"]
        if raw_amount is None or isinstance(raw_amount, bool):
            fields["amount"] = "Amount is required"
        else:
            try:
                amount = Decimal(str(raw_amount))
                if not amount.is_finite() or amount <= 0:
                    fields["amount"] = "Amount must be greater than 0"
                else:
                    expense.amount = amount
            except (InvalidOperation, ValueError):
                fields["amount"] = "Amount must be a valid number"

    if "category" in data:
        raw_category = data["category"]
        if not isinstance(raw_category, str) or not raw_category.strip():
            fields["category"] = "Category is required"
        else:
            category = raw_category.strip()
            if len(category) > 100:
                fields["category"] = "Category must be at most 100 characters long"
            else:
                expense.category = category

    if "spent_on" in data:
        raw_spent_on = data["spent_on"]
        if not isinstance(raw_spent_on, str) or not raw_spent_on.strip():
            fields["spent_on"] = "Spent on date is required"
        else:
            try:
                expense.spent_on = date.fromisoformat(raw_spent_on.strip())
            except ValueError:
                fields["spent_on"] = "Spent on must be a valid YYYY-MM-DD date"

    if "notes" in data:
        raw_notes = data["notes"]
        if raw_notes is None:
            expense.notes = None
        elif not isinstance(raw_notes, str):
            fields["notes"] = "Notes must be a string"
        else:
            expense.notes = raw_notes.strip() or None

    if fields:
        db.session.rollback()
        return error_response(400, "validation_error", "Invalid input", fields)

    db.session.commit()
    return jsonify(expense.to_dict()), 200

@api_bp.route("/expenses/<int:expense_id>", methods=["DELETE"])
@token_required
def delete_expense(expense_id: int):
    expense = Expense.query.filter_by(id=expense_id, user_id=g.user_id).first()
    if not expense:
        return error_response(404, "not_found", "Expense not found")

    db.session.delete(expense)
    db.session.commit()
    return "", 204

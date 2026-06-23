from flask import Flask, render_template, request, redirect, session
import sqlite3
from datetime import datetime
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from flask import send_file

app = Flask(__name__)
app.secret_key = "C1_TOWER SAIGOUD"


def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn


@app.route("/")
def home():
    return render_template("home.html")

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()

        user = conn.execute(
            """
            SELECT *
            FROM users
            WHERE username=?
            AND password=?
            AND role='admin'
            """,
            (username, password)
        ).fetchone()

        conn.close()

        if user:
            session["username"] = user["username"]
            session["role"] = user["role"]
            return redirect("/dashboard")

        return render_template(
            "login.html",
            error="Invalid Username or Password"
        )

    return render_template("login.html")


@app.route("/dashboard")
def dashboard():

    if "username" not in session:
        return redirect("/login")

    conn = get_db()

    total_flats = conn.execute(
        "SELECT COUNT(*) FROM flats"
    ).fetchone()[0]

    current_month = datetime.now().month
    current_year = datetime.now().year

    paid_flats = conn.execute(
        """
        SELECT COUNT(DISTINCT flat_no)
        FROM payments
        WHERE month=?
        AND year=?
        """,
        (current_month, current_year)
    ).fetchone()[0]

    pending_flats = total_flats - paid_flats

    total_expenses = conn.execute(
        """
        SELECT COALESCE(SUM(amount),0)
        FROM expenses
        """
    ).fetchone()[0]

    collection = paid_flats * 1170
    due_amount = pending_flats * 1170

    conn.close()

    return render_template(
        "admin_dashboard.html",
        username=session["username"],
        total_flats=total_flats,
        paid_flats=paid_flats,
        pending_flats=pending_flats,
        total_expenses=total_expenses,
        collection=collection,
        due_amount=due_amount
    )

@app.route("/maintenance")
def maintenance():

    if "username" not in session:
        return redirect("/login")

    conn = get_db()

    flats = conn.execute(
        """
        SELECT *
        FROM flats
        ORDER BY flat_no
        """
    ).fetchall()

    month = datetime.now().month
    year = datetime.now().year

    maintenance_data = []

    for flat in flats:

        payment = conn.execute(
            """
            SELECT *
            FROM payments
            WHERE flat_no=?
            AND month=?
            AND year=?
            """,
            (flat["flat_no"], month, year)
        ).fetchone()

        status = "Paid" if payment else "Pending"

        past_due = flat["past_due"] if flat["past_due"] else 0

        current_due = 0 if payment else 1170

        total_due = past_due + current_due

        maintenance_data.append({
            "flat_no": flat["flat_no"],
            "floor_no": flat["floor_no"],
            "owner_name": flat["owner_name"],
            "phone": flat["phone"],
            "status": status,
            "past_due": past_due,
            "current_due": current_due,
            "total_due": total_due
        })

    conn.close()

    return render_template(
        "maintenance.html",
        flats=maintenance_data
    )

@app.route("/edit_flat/<flat_no>", methods=["GET", "POST"])
def edit_flat(flat_no):

    if "username" not in session:
        return redirect("/login")

    conn = get_db()

    if request.method == "POST":

        owner_name = request.form["owner_name"]
        phone = request.form["phone"]
        past_due = request.form["past_due"]

        conn.execute(
            """
            UPDATE flats
            SET owner_name=?,
                phone=?,
                past_due=?
            WHERE flat_no=?
            """,
            (
                owner_name,
                phone,
                past_due,
                flat_no
            )
        )

        conn.commit()
        conn.close()

        return redirect("/maintenance")

    flat = conn.execute(
        """
        SELECT *
        FROM flats
        WHERE flat_no=?
        """,
        (flat_no,)
    ).fetchone()

    conn.close()

    return render_template(
        "edit_flat.html",
        flat=flat
    )

@app.route("/mark_paid/<flat_no>")
def mark_paid(flat_no):

    if "username" not in session:
        return redirect("/login")

    conn = get_db()

    month = datetime.now().month
    year = datetime.now().year

    payment_date = datetime.now().strftime("%Y-%m-%d")

    existing = conn.execute(
        """
        SELECT *
        FROM payments
        WHERE flat_no=?
        AND month=?
        AND year=?
        """,
        (flat_no, month, year)
    ).fetchone()

    if not existing:

        conn.execute(
            """
            INSERT INTO payments
            (flat_no, month, year, amount, status, payment_date)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                flat_no,
                month,
                year,
                1170,
                "Paid",
                payment_date
            )
        )

        conn.commit()

    conn.close()

    return redirect("/maintenance")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/expenses", methods=["GET", "POST"])
def expenses():

    if "username" not in session:
        return redirect("/login")

    conn = get_db()

    if request.method == "POST":

        expense_name = request.form["expense_name"]
        amount = request.form["amount"]
        remarks = request.form["remarks"]

        conn.execute(
            """
            INSERT INTO expenses
            (expense_name, amount, expense_date, remarks)
            VALUES (?, ?, date('now'), ?)
            """,
            (expense_name, amount, remarks)
        )

        conn.commit()

    expenses = conn.execute(
        """
        SELECT *
        FROM expenses
        ORDER BY id DESC
        """
    ).fetchall()

    conn.close()

    return render_template(
        "expenses.html",
        expenses=expenses
    )


@app.route("/notices", methods=["GET", "POST"])
def notices():

    if "username" not in session:
        return redirect("/login")

    conn = get_db()

    if request.method == "POST":

        title = request.form["title"]
        description = request.form["description"]
        notice_type = request.form["notice_type"]

        conn.execute(
            """
            INSERT INTO notices
            (title, description, notice_type, created_date)
            VALUES (?, ?, ?, date('now'))
            """,
            (title, description, notice_type)
        )

        conn.commit()

    notices = conn.execute(
        """
        SELECT *
        FROM notices
        ORDER BY id DESC
        """
    ).fetchall()

    conn.close()

    return render_template(
        "notices.html",
        notices=notices
    )


@app.route("/resident_login", methods=["GET", "POST"])
def resident_login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = get_db()

        user = conn.execute(
            """
            SELECT *
            FROM users
            WHERE username=?
            AND password=?
            AND role='resident'
            """,
            (username, password)
        ).fetchone()

        conn.close()

        if user:

            session.clear()

            session["resident"] = user["username"]
            session["flat_no"] = user["flat_no"]

            return redirect("/resident_dashboard")

        return render_template(
            "resident_login.html",
            error="Invalid Login"
        )

    return render_template("resident_login.html")
@app.route("/resident_dashboard")
def resident_dashboard():

    if "resident" not in session:
        return redirect("/resident_login")

    conn = get_db()

    flat_no = session["flat_no"]

    flat = conn.execute(
        """
        SELECT *
        FROM flats
        WHERE flat_no=?
        """,
        (flat_no,)
    ).fetchone()

    month = datetime.now().month
    year = datetime.now().year

    payment = conn.execute(
        """
        SELECT *
        FROM payments
        WHERE flat_no=?
        AND month=?
        AND year=?
        """,
        (flat_no, month, year)
    ).fetchone()

    payment_status = "Paid" if payment else "Pending"

    past_due = flat["past_due"] if flat["past_due"] else 0

    current_due = 0 if payment else 1170

    total_due = past_due + current_due

    notices = conn.execute(
        """
        SELECT *
        FROM notices
        ORDER BY id DESC
        """
    ).fetchall()

    expenses = conn.execute(
        """
        SELECT *
        FROM expenses
        ORDER BY id DESC
        """
    ).fetchall()

    payment_history = conn.execute(
        """
        SELECT *
        FROM payments
        WHERE flat_no=?
        ORDER BY year DESC, month DESC
        """,
        (flat_no,)
    ).fetchall()

    month_names = {
        1: "January",
        2: "February",
        3: "March",
        4: "April",
        5: "May",
        6: "June",
        7: "July",
        8: "August",
        9: "September",
        10: "October",
        11: "November",
        12: "December"
    }

    conn.close()

    return render_template(
        "resident_dashboard.html",
        flat=flat,
        payment_status=payment_status,
        notices=notices,
        expenses=expenses,
        payment_history=payment_history,
        past_due=past_due,
        current_due=current_due,
        total_due=total_due,
        month_names=month_names
    )
@app.route("/download_collection_report")
def download_collection_report():

    if "username" not in session:
        return redirect("/login")

    pdf_file = "collection_report.pdf"

    doc = SimpleDocTemplate(pdf_file)

    styles = getSampleStyleSheet()

    content = []

    content.append(
        Paragraph(
            "Sadbhavana Township - C1 Tower",
            styles["Title"]
        )
    )

    content.append(
        Paragraph(
            "Monthly Collection Report",
            styles["Heading2"]
        )
    )

    content.append(Spacer(1,12))

    conn = get_db()

    payments = conn.execute(
        """
        SELECT *
        FROM payments
        ORDER BY payment_date DESC
        """
    ).fetchall()

    total_collection = 0

    for payment in payments:

        total_collection += payment["amount"]

        content.append(
            Paragraph(
                f"Flat {payment['flat_no']} - ₹{payment['amount']} - {payment['payment_date']}",
                styles["BodyText"]
            )
        )

    content.append(Spacer(1,12))

    content.append(
        Paragraph(
            f"Total Collection : ₹{total_collection}",
            styles["Heading2"]
        )
    )

    conn.close()

    doc.build(content)

    return send_file(
        pdf_file,
        as_attachment=True
    )
@app.route("/download_expense_report")
def download_expense_report():

    if "username" not in session:
        return redirect("/login")

    pdf_file = "expense_report.pdf"

    doc = SimpleDocTemplate(pdf_file)

    styles = getSampleStyleSheet()

    content = []

    content.append(
        Paragraph(
            "Sadbhavana Township - C1 Tower",
            styles["Title"]
        )
    )

    content.append(
        Paragraph(
            "Expense Report",
            styles["Heading2"]
        )
    )

    content.append(Spacer(1,12))

    conn = get_db()

    expenses = conn.execute(
        """
        SELECT *
        FROM expenses
        ORDER BY expense_date DESC
        """
    ).fetchall()

    total_expense = 0

    for expense in expenses:

        total_expense += expense["amount"]

        content.append(
            Paragraph(
                f"{expense['expense_name']} - ₹{expense['amount']}",
                styles["BodyText"]
            )
        )

    content.append(Spacer(1,12))

    content.append(
        Paragraph(
            f"Total Expenses : ₹{total_expense}",
            styles["Heading2"]
        )
    )

    conn.close()

    doc.build(content)

    return send_file(
        pdf_file,
        as_attachment=True
    )
@app.route("/delete_notice/<int:notice_id>")
def delete_notice(notice_id):

    if "username" not in session:
        return redirect("/login")

    conn = get_db()

    conn.execute(
        """
        DELETE FROM notices
        WHERE id=?
        """,
        (notice_id,)
    )

    conn.commit()
    conn.close()

    return redirect("/notices")

if __name__ == "__main__":
    app.run(debug=True)

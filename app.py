from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from pathlib import Path

app = Flask(__name__)
app.secret_key = "replace-with-a-secret-key"
DB = Path(__file__).with_name("students.db")

def db_connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db_connect() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
            course TEXT NOT NULL, phone TEXT DEFAULT ""
        )""")

@app.route("/")
def index():
    q = request.args.get("search", "").strip()
    with db_connect() as con:
        if q:
            p = f"%{q}%"
            rows = con.execute("""SELECT * FROM students
                WHERE name LIKE ? OR email LIKE ? OR course LIKE ?
                ORDER BY id DESC""", (p,p,p)).fetchall()
        else:
            rows = con.execute("SELECT * FROM students ORDER BY id DESC").fetchall()
        stats = con.execute("SELECT COUNT(*) total, COUNT(DISTINCT course) courses FROM students").fetchone()
    return render_template("index.html", students=rows, stats=stats, search=q)

@app.route("/add", methods=["GET","POST"])
def add():
    if request.method == "POST":
        values = [request.form.get(k,"").strip() for k in ("name","email","course","phone")]
        if not all(values[:3]):
            flash("Please fill in all required fields.", "error")
        else:
            try:
                with db_connect() as con:
                    con.execute("INSERT INTO students(name,email,course,phone) VALUES(?,?,?,?)", values)
                flash("Student added successfully.", "success")
                return redirect(url_for("index"))
            except sqlite3.IntegrityError:
                flash("That email address is already registered.", "error")
        return render_template("form.html", student=None)
    return render_template("form.html", student=None)

@app.route("/edit/<int:sid>", methods=["GET","POST"])
def edit(sid):
    with db_connect() as con:
        student = con.execute("SELECT * FROM students WHERE id=?", (sid,)).fetchone()
        if student is None:
            flash("Student not found.", "error")
            return redirect(url_for("index"))
        if request.method == "POST":
            values = [request.form.get(k,"").strip() for k in ("name","email","course","phone")]
            if not all(values[:3]):
                flash("Please fill in all required fields.", "error")
            else:
                try:
                    con.execute("UPDATE students SET name=?,email=?,course=?,phone=? WHERE id=?",
                                (*values, sid))
                    flash("Student details updated.", "success")
                    return redirect(url_for("index"))
                except sqlite3.IntegrityError:
                    flash("That email address is already used by another student.", "error")
    return render_template("form.html", student=student)

@app.post("/delete/<int:sid>")
def delete(sid):
    with db_connect() as con:
        con.execute("DELETE FROM students WHERE id=?", (sid,))
    flash("Student record deleted.", "success")
    return redirect(url_for("index"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)

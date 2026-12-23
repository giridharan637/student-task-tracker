
import os
from flask import Flask, render_template, request, redirect, url_for, flash
from database import get_connection, create_table

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "local-development-key")

create_table()


@app.route("/")
def home():

    search = request.args.get("search", "").strip()

    connection = get_connection()

    if search:
        tasks = connection.execute(
            "SELECT * FROM tasks WHERE title LIKE ? ORDER BY id DESC",
            (f"%{search}%",)
        ).fetchall()
    else:
        tasks = connection.execute(
            "SELECT * FROM tasks ORDER BY id DESC"
        ).fetchall()

    total = connection.execute(
        "SELECT COUNT(*) FROM tasks"
    ).fetchone()[0]

    completed = connection.execute(
        "SELECT COUNT(*) FROM tasks WHERE completed = 1"
    ).fetchone()[0]

    pending = total - completed

    progress = round((completed / total) * 100) if total else 0

    connection.close()

    return render_template(
        "index.html",
        tasks=tasks,
        total=total,
        completed=completed,
        pending=pending,
        progress=progress,
        search=search
    )


@app.route("/add", methods=["POST"])
def add_task():

    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    priority = request.form.get("priority", "Medium")
    due_date = request.form.get("due_date", "")

    if not title:
        flash("Task title is required.", "error")
        return redirect(url_for("home"))

    if priority not in ["High", "Medium", "Low"]:
        priority = "Medium"

    connection = get_connection()

    connection.execute(
        """INSERT INTO tasks
        (title, description, priority, due_date)
        VALUES (?, ?, ?, ?)""",
        (title, description, priority, due_date)
    )

    connection.commit()
    connection.close()

    flash("Task added successfully!", "success")

    return redirect(url_for("home"))


@app.route("/complete/<int:task_id>", methods=["POST"])
def complete_task(task_id):

    connection = get_connection()

    connection.execute(
        """UPDATE tasks
        SET completed = CASE
            WHEN completed = 0 THEN 1
            ELSE 0
        END
        WHERE id = ?""",
        (task_id,)
    )

    connection.commit()
    connection.close()

    return redirect(url_for("home"))


@app.route("/delete/<int:task_id>", methods=["POST"])
def delete_task(task_id):

    connection = get_connection()

    connection.execute(
        "DELETE FROM tasks WHERE id = ?",
        (task_id,)
    )

    connection.commit()
    connection.close()

    flash("Task deleted successfully!", "success")

    return redirect(url_for("home"))


@app.route("/edit/<int:task_id>", methods=["GET", "POST"])
def edit_task(task_id):

    connection = get_connection()

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        priority = request.form.get("priority", "Medium")
        due_date = request.form.get("due_date", "")

        if not title:
            connection.close()
            flash("Task title is required.", "error")
            return redirect(url_for("edit_task", task_id=task_id))

        if priority not in ["High", "Medium", "Low"]:
            priority = "Medium"

        connection.execute(
            """UPDATE tasks
            SET title = ?, description = ?,
                priority = ?, due_date = ?
            WHERE id = ?""",
            (title, description, priority, due_date, task_id)
        )

        connection.commit()
        connection.close()

        flash("Task updated successfully!", "success")

        return redirect(url_for("home"))

    task = connection.execute(
        "SELECT * FROM tasks WHERE id = ?",
        (task_id,)
    ).fetchone()

    connection.close()

    if task is None:
        return redirect(url_for("home"))

    return render_template("edit_task.html", task=task)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)

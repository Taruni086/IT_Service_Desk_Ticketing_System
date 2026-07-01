from flask import Flask, render_template, request, redirect, session, url_for
from flask_mysqldb import MySQL
from flask_bcrypt import Bcrypt

app = Flask(__name__)
app.secret_key = "service_desk_secret_key"

# MySQL connection
app.config["MYSQL_HOST"] = "localhost"
app.config["MYSQL_USER"] = "root"
app.config["MYSQL_PASSWORD"] = "Mysql@1234"
app.config["MYSQL_DB"] = "service_desk"

mysql = MySQL(app)
bcrypt = Bcrypt(app)


@app.route("/")
def home():
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        role = request.form["role"]

        hashed_password = bcrypt.generate_password_hash(password).decode("utf-8")

        cur = mysql.connection.cursor()
        cur.execute(
            "INSERT INTO users(name, email, password, role) VALUES(%s, %s, %s, %s)",
            (name, email, hashed_password, role)
        )
        mysql.connection.commit()
        cur.close()

        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cur.fetchone()
        cur.close()

        if user and bcrypt.check_password_hash(user[3], password):
            session["user_id"] = user[0]
            session["name"] = user[1]
            session["role"] = user[4]
            return redirect(url_for("dashboard"))
        else:
            return "Invalid email or password"

    return render_template("login.html")


@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect(url_for("login"))

    cur = mysql.connection.cursor()

    cur.execute("SELECT COUNT(*) FROM tickets")
    total_tickets = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM tickets WHERE status='Open'")
    open_tickets = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM tickets WHERE status='In Progress'")
    progress_tickets = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM tickets WHERE status='Closed'")
    closed_tickets = cur.fetchone()[0]

    cur.close()

    return render_template(
        "dashboard.html",
        total_tickets=total_tickets,
        open_tickets=open_tickets,
        progress_tickets=progress_tickets,
        closed_tickets=closed_tickets
    )


@app.route("/create_ticket", methods=["GET", "POST"])
def create_ticket():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        title = request.form["title"]
        description = request.form["description"]
        priority = request.form["priority"]

        cur = mysql.connection.cursor()
        cur.execute(
            "INSERT INTO tickets(title, description, priority, created_by) VALUES(%s, %s, %s, %s)",
            (title, description, priority, session["user_id"])
        )
        mysql.connection.commit()
        cur.close()

        return redirect(url_for("view_tickets"))

    return render_template("create_ticket.html")


@app.route("/view_tickets")
def view_tickets():
    if "user_id" not in session:
        return redirect(url_for("login"))

    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT tickets.id, tickets.title, tickets.description, tickets.priority,
               tickets.status, users.name, tickets.created_at
        FROM tickets
        JOIN users ON tickets.created_by = users.id
        ORDER BY tickets.created_at DESC
    """)
    tickets = cur.fetchall()
    cur.close()

    return render_template("view_tickets.html", tickets=tickets)


@app.route("/update_ticket/<int:ticket_id>", methods=["GET", "POST"])
def update_ticket(ticket_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        status = request.form["status"]

        cur = mysql.connection.cursor()
        cur.execute(
            "UPDATE tickets SET status=%s WHERE id=%s",
            (status, ticket_id)
        )
        mysql.connection.commit()
        cur.close()

        return redirect(url_for("view_tickets"))

    return render_template("update_ticket.html", ticket_id=ticket_id)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)
from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
from datetime import datetime
import qrcode
import os


app = Flask(__name__)


# ==========================================
# SECRET KEY
# ==========================================

app.secret_key = "class-attendance-secret-key"


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_db_connection():

    connection = sqlite3.connect(
        "attendance.db"
    )

    connection.row_factory = sqlite3.Row

    return connection


# ==========================================
# CREATE DATABASE TABLES
# ==========================================

def create_table():

    # Connect to database
    connection = get_db_connection()


    # ==========================================
    # CREATE ATTENDANCE TABLE
    # ==========================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS attendance (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            name TEXT NOT NULL,

            index_number TEXT NOT NULL,

            course TEXT NOT NULL,

            session_code TEXT,

            date_time TEXT NOT NULL

        )
    """)


    # ==========================================
    # CREATE SESSIONS TABLE
    # ==========================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS sessions (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            course TEXT NOT NULL,

            session_code TEXT NOT NULL UNIQUE,

            date_time TEXT NOT NULL,

            status TEXT NOT NULL DEFAULT 'Active'

        )
    """)


    # ==========================================
    # CREATE CLASS REPS TABLE
    # ==========================================

    connection.execute("""
        CREATE TABLE IF NOT EXISTS class_reps (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            full_name TEXT NOT NULL,

            email TEXT NOT NULL UNIQUE,

            username TEXT NOT NULL UNIQUE,

            password TEXT NOT NULL

        )
    """)


    # ==========================================
    # CHECK OLD ATTENDANCE TABLE
    # ==========================================

    # This helps old databases that were created
    # before session_code was added.

    try:

        connection.execute("""
            ALTER TABLE attendance
            ADD COLUMN session_code TEXT
        """)

        connection.commit()

    except sqlite3.OperationalError:

        # Column already exists
        pass


    # ==========================================
    # CHECK OLD SESSIONS TABLE
    # ==========================================

    # This helps old databases that were created
    # before status was added.

    try:

        connection.execute("""
            ALTER TABLE sessions
            ADD COLUMN status TEXT
            DEFAULT 'Active'
        """)

        connection.commit()

    except sqlite3.OperationalError:

        # Column already exists
        pass


    # ==========================================
    # SAVE DATABASE CHANGES
    # ==========================================

    connection.commit()


    # ==========================================
    # CLOSE DATABASE CONNECTION
    # ==========================================

    connection.close()


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def home():

    return render_template(
        "index.html"
    )


# ==========================================
# STUDENT ATTENDANCE PAGE
# ==========================================

@app.route("/attendance")
def attendance():

    return render_template(
        "attendance.html"
    )


# ==========================================
# QR CODE ATTENDANCE PAGE
# ==========================================

@app.route(
    "/session-attendance/<session_code>"
)
def session_attendance(session_code):

    # Connect to database
    connection = get_db_connection()


    # ==========================================
    # FIND SESSION
    # ==========================================

    session_data = connection.execute(
        """
        SELECT *
        FROM sessions
        WHERE session_code = ?
        """,
        (
            session_code,
        )
    ).fetchone()


    # Close database
    connection.close()


    # ==========================================
    # CHECK IF SESSION EXISTS
    # ==========================================

    if session_data is None:

        return render_template(
            "attendance.html",

            error=(
                "This attendance session "
                "does not exist."
            )
        )


    # ==========================================
    # CHECK IF SESSION IS CLOSED
    # ==========================================

    if session_data["status"] != "Active":

        return render_template(
            "attendance.html",

            error=(
                "This attendance session "
                "has been closed. "
                "You can no longer submit attendance."
            ),

            session_data=session_data
        )


    # ==========================================
    # DISPLAY ATTENDANCE PAGE
    # ==========================================

    return render_template(
        "attendance.html",

        session_data=session_data
    )


# ==========================================
# SUBMIT ATTENDANCE
# ==========================================

@app.route(
    "/submit-attendance",
    methods=["POST"]
)
def submit_attendance():

    # ==========================================
    # GET FORM INFORMATION
    # ==========================================

    name = request.form.get(
        "name",
        ""
    ).strip()


    index_number = request.form.get(
        "index_number",
        ""
    ).strip()


    session_code = request.form.get(
        "session_code",
        ""
    ).strip()


    # ==========================================
    # CHECK EMPTY FIELDS
    # ==========================================

    if not name or not index_number or not session_code:

        return render_template(
            "attendance.html",

            error=(
                "Please fill in all the required fields."
            )
        )


    # ==========================================
    # CONNECT TO DATABASE
    # ==========================================

    connection = get_db_connection()


    # ==========================================
    # FIND SESSION
    # ==========================================

    session_data = connection.execute(
        """
        SELECT *
        FROM sessions
        WHERE session_code = ?
        """,
        (
            session_code,
        )
    ).fetchone()


    # ==========================================
    # SESSION DOES NOT EXIST
    # ==========================================

    if session_data is None:

        connection.close()

        return render_template(
            "attendance.html",

            error=(
                "Invalid session code. "
                "Please check with your class rep."
            )
        )


    # ==========================================
    # CHECK SESSION STATUS
    # ==========================================

    if session_data["status"] != "Active":

        connection.close()

        return render_template(
            "attendance.html",

            error=(
                "This attendance session "
                "has been closed. "
                "You can no longer submit attendance."
            ),

            session_data=session_data
        )


    # ==========================================
    # CHECK FOR DUPLICATE ATTENDANCE
    # ==========================================

    existing_attendance = connection.execute(
        """
        SELECT *
        FROM attendance
        WHERE index_number = ?
        AND session_code = ?
        """,
        (
            index_number,
            session_code
        )
    ).fetchone()


    # ==========================================
    # STUDENT ALREADY MARKED ATTENDANCE
    # ==========================================

    if existing_attendance:

        connection.close()

        return render_template(
            "attendance.html",

            error=(
                "You have already marked "
                "attendance for this session."
            ),

            session_data=session_data
        )


    # ==========================================
    # GET COURSE
    # ==========================================

    course = session_data[
        "course"
    ]


    # ==========================================
    # GET CURRENT DATE AND TIME
    # ==========================================

    date_time = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )


    # ==========================================
    # SAVE ATTENDANCE
    # ==========================================

    connection.execute(
        """
        INSERT INTO attendance
        (
            name,
            index_number,
            course,
            session_code,
            date_time
        )

        VALUES (?, ?, ?, ?, ?)
        """,
        (
            name,
            index_number,
            course,
            session_code,
            date_time
        )
    )


    # Save changes
    connection.commit()


    # Close database
    connection.close()


    # ==========================================
    # SHOW SUCCESS PAGE
    # ==========================================

    return render_template(

        "attendance_success.html",

        name=name,

        course=course,

        session_code=session_code,

        date_time=date_time

    )


# ==========================================
# CLASS REP REGISTRATION
# ==========================================

@app.route(
    "/register",
    methods=["GET", "POST"]
)
def register():

    # ==========================================
    # CHECK IF FORM IS SUBMITTED
    # ==========================================

    if request.method == "POST":

        full_name = request.form.get(
            "full_name",
            ""
        ).strip()


        email = request.form.get(
            "email",
            ""
        ).strip()


        username = request.form.get(
            "username",
            ""
        ).strip()


        password = request.form.get(
            "password",
            ""
        ).strip()


        # ==========================================
        # CHECK EMPTY FIELDS
        # ==========================================

        if (
            not full_name
            or not email
            or not username
            or not password
        ):

            return render_template(
                "register.html",

                error=(
                    "Please fill in all fields."
                )
            )


        # ==========================================
        # CONNECT TO DATABASE
        # ==========================================

        connection = get_db_connection()


        # ==========================================
        # CHECK USERNAME
        # ==========================================

        existing_user = connection.execute(
            """
            SELECT *
            FROM class_reps
            WHERE username = ?
            """,
            (
                username,
            )
        ).fetchone()


        if existing_user:

            connection.close()

            return render_template(
                "register.html",

                error=(
                    "Username already exists."
                )
            )


        # ==========================================
        # CHECK EMAIL
        # ==========================================

        existing_email = connection.execute(
            """
            SELECT *
            FROM class_reps
            WHERE email = ?
            """,
            (
                email,
            )
        ).fetchone()


        if existing_email:

            connection.close()

            return render_template(
                "register.html",

                error=(
                    "Email already registered."
                )
            )


        # ==========================================
        # CREATE CLASS REP ACCOUNT
        # ==========================================

        connection.execute(
            """
            INSERT INTO class_reps
            (
                full_name,
                email,
                username,
                password
            )

            VALUES (?, ?, ?, ?)
            """,
            (
                full_name,
                email,
                username,
                password
            )
        )


        # Save changes
        connection.commit()


        # Close database
        connection.close()


        # ==========================================
        # GO TO LOGIN
        # ==========================================

        return redirect(
            url_for("login")
        )


    # ==========================================
    # DISPLAY REGISTRATION PAGE
    # ==========================================

    return render_template(
        "register.html"
    )


# ==========================================
# CLASS REP LOGIN
# ==========================================

@app.route(
    "/login",
    methods=["GET", "POST"]
)
def login():

    # ==========================================
    # CHECK IF FORM IS SUBMITTED
    # ==========================================

    if request.method == "POST":

        username = request.form.get(
            "username",
            ""
        ).strip()


        password = request.form.get(
            "password",
            ""
        ).strip()


        # ==========================================
        # CONNECT TO DATABASE
        # ==========================================

        connection = get_db_connection()


        # ==========================================
        # FIND CLASS REP
        # ==========================================

        class_rep = connection.execute(
            """
            SELECT *
            FROM class_reps
            WHERE username = ?
            AND password = ?
            """,
            (
                username,
                password
            )
        ).fetchone()


        # Close database
        connection.close()


        # ==========================================
        # LOGIN SUCCESSFUL
        # ==========================================

        if class_rep:

            # Save login status
            session[
                "logged_in"
            ] = True


            # Save Class Rep ID
            session[
                "class_rep_id"
            ] = class_rep[
                "id"
            ]


            # Save Class Rep name
            session[
                "class_rep_name"
            ] = class_rep[
                "full_name"
            ]


            # Go to dashboard
            return redirect(
                url_for("dashboard")
            )


        # ==========================================
        # LOGIN FAILED
        # ==========================================

        return render_template(

            "login.html",

            error=(
                "Invalid username "
                "or password."
            )

        )


    # ==========================================
    # DISPLAY LOGIN PAGE
    # ==========================================

    return render_template(
        "login.html"
    )


# ==========================================
# CREATE ATTENDANCE SESSION
# ==========================================

@app.route(
    "/create-session",
    methods=["GET", "POST"]
)
def create_session():

    # ==========================================
    # CHECK LOGIN
    # ==========================================

    if not session.get(
        "logged_in"
    ):

        return redirect(
            url_for("login")
        )


    # ==========================================
    # CHECK FORM SUBMISSION
    # ==========================================

    if request.method == "POST":

        course = request.form.get(
            "course",
            ""
        ).strip()


        session_code = request.form.get(
            "session_code",
            ""
        ).strip()


        # ==========================================
        # CHECK EMPTY FIELDS
        # ==========================================

        if not course or not session_code:

            return render_template(

                "create_session.html",

                error=(
                    "Please enter both "
                    "course and session code."
                )

            )


        # ==========================================
        # GET DATE AND TIME
        # ==========================================

        date_time = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )


        # ==========================================
        # CONNECT TO DATABASE
        # ==========================================

        connection = get_db_connection()


        try:

            # ==========================================
            # CREATE ACTIVE SESSION
            # ==========================================

            connection.execute(
                """
                INSERT INTO sessions
                (
                    course,
                    session_code,
                    date_time,
                    status
                )

                VALUES (?, ?, ?, ?)
                """,
                (
                    course,
                    session_code,
                    date_time,
                    "Active"
                )
            )


            # Save changes
            connection.commit()


        except sqlite3.IntegrityError:

            connection.close()

            return render_template(

                "create_session.html",

                error=(
                    "This session code "
                    "already exists."
                )

            )


        # Close database
        connection.close()


        # ==========================================
        # RETURN TO DASHBOARD
        # ==========================================

        return redirect(
            url_for("dashboard")
        )


    # ==========================================
    # DISPLAY CREATE SESSION PAGE
    # ==========================================

    return render_template(
        "create_session.html"
    )


# ==========================================
# CLASS REP DASHBOARD
# ==========================================

@app.route(
    "/dashboard"
)
def dashboard():

    # ==========================================
    # CHECK LOGIN
    # ==========================================

    if not session.get(
        "logged_in"
    ):

        return redirect(
            url_for("login")
        )


    # ==========================================
    # GET TODAY'S DATE
    # ==========================================

    now_date = datetime.now().strftime(
        "%Y-%m-%d"
    )


    # ==========================================
    # GET SEARCH VALUES
    # ==========================================

    search = request.args.get(
        "search",
        ""
    )


    date = request.args.get(
        "date",
        ""
    )


    # ==========================================
    # CONNECT TO DATABASE
    # ==========================================

    connection = get_db_connection()


    # ==========================================
    # GET ATTENDANCE RECORDS
    # ==========================================

    query = """
        SELECT *
        FROM attendance
        WHERE 1=1
    """


    parameters = []


    # ==========================================
    # SEARCH BY NAME OR INDEX NUMBER
    # ==========================================

    if search:

        query += """
            AND (
                name LIKE ?
                OR index_number LIKE ?
            )
        """


        parameters.append(
            f"%{search}%"
        )


        parameters.append(
            f"%{search}%"
        )


    # ==========================================
    # FILTER BY DATE
    # ==========================================

    if date:

        query += """
            AND date_time LIKE ?
        """


        parameters.append(
            f"{date}%"
        )


    # ==========================================
    # SORT BY NEWEST
    # ==========================================

    query += """
        ORDER BY id DESC
    """


    # ==========================================
    # GET ATTENDANCE
    # ==========================================

    attendance = connection.execute(
        query,
        parameters
    ).fetchall()


    # ==========================================
    # GET ALL SESSIONS
    # ==========================================

    sessions = connection.execute(
        """
        SELECT

            sessions.id,

            sessions.course,

            sessions.session_code,

            sessions.date_time,

            sessions.status,

            COUNT(
                attendance.id
            ) AS student_count

        FROM sessions

        LEFT JOIN attendance

        ON sessions.session_code =
           attendance.session_code

        GROUP BY sessions.id

        ORDER BY sessions.id DESC

        """
    ).fetchall()


    # ==========================================
    # CLOSE DATABASE
    # ==========================================

    connection.close()


    # ==========================================
    # DISPLAY DASHBOARD
    # ==========================================

    return render_template(

        "dashboard.html",

        attendance=attendance,

        sessions=sessions,

        search=search,

        date=date,

        now_date=now_date,

        class_rep_name=session.get(
            "class_rep_name"
        )

    )


# ==========================================
# VIEW SESSION ATTENDANCE
# ==========================================

@app.route(
    "/session/<int:session_id>"
)
def view_session(session_id):

    # ==========================================
    # CHECK LOGIN
    # ==========================================

    if not session.get(
        "logged_in"
    ):

        return redirect(
            url_for("login")
        )


    # ==========================================
    # CONNECT TO DATABASE
    # ==========================================

    connection = get_db_connection()


    # ==========================================
    # GET SESSION INFORMATION
    # ==========================================

    session_data = connection.execute(
        """
        SELECT *
        FROM sessions
        WHERE id = ?
        """,
        (
            session_id,
        )
    ).fetchone()


    # ==========================================
    # SESSION DOES NOT EXIST
    # ==========================================

    if session_data is None:

        connection.close()

        return "Session not found"


    # ==========================================
    # GET ATTENDANCE
    # ==========================================

    attendance = connection.execute(
        """
        SELECT *
        FROM attendance
        WHERE session_code = ?
        ORDER BY id DESC
        """,
        (
            session_data[
                "session_code"
            ],
        )
    ).fetchall()


    # ==========================================
    # CLOSE DATABASE
    # ==========================================

    connection.close()


    # ==========================================
    # DISPLAY SESSION ATTENDANCE
    # ==========================================

    return render_template(

        "session_attendance.html",

        session_data=session_data,

        attendance=attendance

    )


# ==========================================
# CLOSE ATTENDANCE SESSION
# ==========================================

@app.route(
    "/close-session/<int:session_id>",
    methods=["POST"]
)
def close_session(session_id):

    # ==========================================
    # CHECK LOGIN
    # ==========================================

    if not session.get(
        "logged_in"
    ):

        return redirect(
            url_for("login")
        )


    # ==========================================
    # CONNECT TO DATABASE
    # ==========================================

    connection = get_db_connection()


    # ==========================================
    # CLOSE SESSION
    # ==========================================

    connection.execute(
        """
        UPDATE sessions

        SET status = 'Closed'

        WHERE id = ?
        """,
        (
            session_id,
        )
    )


    # Save changes
    connection.commit()


    # Close database
    connection.close()


    # ==========================================
    # RETURN TO DASHBOARD
    # ==========================================

    return redirect(
        url_for("dashboard")
    )


# ==========================================
# GENERATE QR CODE
# ==========================================

@app.route(
    "/generate-qr/<int:session_id>"
)
def generate_qr(session_id):

    # ==========================================
    # CHECK LOGIN
    # ==========================================

    if not session.get(
        "logged_in"
    ):

        return redirect(
            url_for("login")
        )


    # ==========================================
    # CONNECT TO DATABASE
    # ==========================================

    connection = get_db_connection()


    # ==========================================
    # GET SESSION
    # ==========================================

    session_data = connection.execute(
        """
        SELECT *
        FROM sessions
        WHERE id = ?
        """,
        (
            session_id,
        )
    ).fetchone()


    # Close database
    connection.close()


    # ==========================================
    # SESSION DOES NOT EXIST
    # ==========================================

    if session_data is None:

        return "Session not found"


    # ==========================================
    # CREATE ATTENDANCE URL
    # ==========================================

    attendance_url = url_for(

        "session_attendance",

        session_code=session_data[
            "session_code"
        ],

        _external=True

    )


    # ==========================================
    # CREATE QR CODE
    # ==========================================

    qr = qrcode.QRCode(

        version=1,

        box_size=10,

        border=5

    )


    # Add attendance URL
    qr.add_data(
        attendance_url
    )


    # Create QR code
    qr.make(
        fit=True
    )


    # ==========================================
    # CREATE QR IMAGE
    # ==========================================

    qr_image = qr.make_image(

        fill_color="black",

        back_color="white"

    )


    # ==========================================
    # CREATE QR CODE FOLDER
    # ==========================================

    qr_folder = os.path.join(

        "static",

        "qr_codes"

    )


    os.makedirs(

        qr_folder,

        exist_ok=True

    )


    # ==========================================
    # CREATE FILE NAME
    # ==========================================

    filename = (

        f"session_{session_id}.png"

    )


    # ==========================================
    # CREATE FULL FILE PATH
    # ==========================================

    filepath = os.path.join(

        qr_folder,

        filename

    )


    # ==========================================
    # SAVE QR CODE
    # ==========================================

    qr_image.save(

        filepath

    )


    # ==========================================
    # DISPLAY QR CODE PAGE
    # ==========================================

    return render_template(

        "qr_code.html",

        session_data=session_data,

        qr_filename=filename,

        attendance_url=attendance_url

    )


# ==========================================
# LOGOUT
# ==========================================

@app.route(
    "/logout"
)
def logout():

    # Clear login session
    session.clear()


    # ==========================================
    # RETURN TO LOGIN
    # ==========================================

    return redirect(
        url_for("login")
    )


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    # ==========================================
    # CREATE DATABASE TABLES
    # ==========================================

    create_table()


    # ==========================================
    # START FLASK SERVER
    # ==========================================

    app.run(

        host="0.0.0.0",

        port=5000,

        debug=True

    )
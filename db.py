"""Database access for the Japan National Football Team app.

All SQL used by the app lives here. main.py only handles menus and input.
"""

import os
import random

import mysql.connector
from dotenv import load_dotenv

load_dotenv()


def get_conn():
    """Connect using the settings in .env (see env.example)."""
    missing = [key for key in ("DB_USER", "DB_PASSWORD", "DB_NAME") if not os.getenv(key)]
    if missing:
        raise SystemExit(f"Missing from your .env file: {', '.join(missing)}")

    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "cssql.seattleu.edu"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        autocommit=True,  # so reads never leave a table locked
    )


def fetch_all(conn, sql, params=()):
    """Run a SELECT and return the rows as a list of dictionaries."""
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        cursor.close()


def execute_write(conn, sql, params=()):
    """Run an INSERT, UPDATE or DELETE. Commits, or rolls back on an error."""
    cursor = conn.cursor()
    try:
        cursor.execute(sql, params)
        conn.commit()
        return cursor.rowcount
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        cursor.close()


# ---------- Users ----------

def get_user(conn, username):
    """Return the user's row, or None if the username doesn't exist."""
    rows = fetch_all(
        conn,
        "SELECT user_id, username, password FROM USER WHERE username = %s",
        (username,),
    )
    return rows[0] if rows else None


def check_login(conn, username, password):
    """Return the user's row if the password is right, otherwise None."""
    user = get_user(conn, username)
    # Compare in Python: MySQL's default text comparison ignores upper/lower case.
    if user and user["password"] == password:
        return user
    return None


def create_user(conn, username, password, email, phone, birthday, hometown):
    """Add a user and return the new user_id."""
    # user_id is VARCHAR(2), so IDs are two-character strings: "00" to "99".
    taken = {row["user_id"] for row in fetch_all(conn, "SELECT user_id FROM USER")}
    available = [f"{n:02d}" for n in range(100) if f"{n:02d}" not in taken]
    if not available:
        raise ValueError("All 100 user IDs are taken.")

    user_id = random.choice(available)
    execute_write(
        conn,
        """
        INSERT INTO USER
            (user_id, username, password, email, phone, birthday, hometown)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (user_id, username, password, email, phone, birthday, hometown),
    )
    return user_id


# ---------- Players ----------

def find_players(conn, name):
    """Find players by first name, last name, or full name."""
    name = " ".join(name.split())
    return fetch_all(
        conn,
        """
        SELECT * FROM PLAYER
        WHERE fname = %s OR lname = %s OR CONCAT(fname, ' ', lname) = %s
        ORDER BY lname, fname
        """,
        (name, name, name),
    )


def get_average_rating(conn, player_id):
    """Return the player's match count and average rating (None if no matches)."""
    return fetch_all(
        conn,
        """
        SELECT COUNT(*) AS matches_count, AVG(rating) AS avg_rating
        FROM PERFORMANCE_METRICS
        WHERE player_id = %s
        """,
        (player_id,),
    )[0]


# ---------- Favorites ----------

def get_favorites(conn, user_id):
    return fetch_all(
        conn,
        """
        SELECT p.player_id, p.fname, p.lname, p.position, p.club
        FROM USER_FAV_PLAYER u
        JOIN PLAYER p ON p.player_id = u.player_id
        WHERE u.user_id = %s
        ORDER BY p.lname, p.fname
        """,
        (user_id,),
    )


def add_favorite(conn, user_id, player_id):
    """Save a favorite. Returns False if it was already saved."""
    try:
        execute_write(
            conn,
            "INSERT INTO USER_FAV_PLAYER (user_id, player_id) VALUES (%s, %s)",
            (user_id, player_id),
        )
        return True
    except mysql.connector.IntegrityError as err:
        if err.errno == mysql.connector.errorcode.ER_DUP_ENTRY:
            return False
        raise

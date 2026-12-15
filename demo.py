"""Runs the 5 Milestone 2 queries and an insert/delete test. Run: python demo.py"""

import mysql.connector

import db

QUERIES = {
    "SUBQUERY: Keito Nakamura's metrics vs Tunisia (World Cup)": """
        SELECT * FROM PERFORMANCE_METRICS
        WHERE player_id = (
            SELECT player_id FROM PLAYER
            WHERE fname = 'Keito' AND lname = 'Nakamura'
        )
        AND match_id = (
            SELECT match_id FROM MATCH_tab
            WHERE opponent = 'Tunisia' AND match_type = 'FIFA World Cup'
        )
    """,

    "GROUP BY / HAVING: players with 2+ matches and avg rating >= 7": """
        SELECT p.fname, p.lname,
               COUNT(pm.match_id) AS matches_count,
               AVG(pm.rating) AS avg_rating
        FROM PERFORMANCE_METRICS pm
        JOIN PLAYER p ON pm.player_id = p.player_id
        GROUP BY p.player_id, p.fname, p.lname
        HAVING COUNT(pm.match_id) > 1 AND AVG(pm.rating) >= 7.0
        ORDER BY avg_rating DESC
    """,

    "LEFT OUTER JOIN: every player and how many matches they have data for": """
        SELECT p.fname, p.lname, p.position,
               COUNT(pm.match_id) AS matches_count
        FROM PLAYER p
        LEFT JOIN PERFORMANCE_METRICS pm ON p.player_id = pm.player_id
        GROUP BY p.player_id, p.fname, p.lname, p.position
        ORDER BY matches_count DESC, p.lname
    """,

    "INNER JOIN: how many users picked each player as a favorite": """
        SELECT p.fname, p.lname, COUNT(u.user_id) AS favorites
        FROM PLAYER p
        JOIN USER_FAV_PLAYER u ON p.player_id = u.player_id
        GROUP BY p.player_id, p.fname, p.lname
        ORDER BY favorites DESC, p.lname
    """,

    "AGGREGATE FUNCTION: player(s) with the most appearances": """
        SELECT fname, lname, appearances
        FROM PLAYER
        WHERE appearances = (SELECT MAX(appearances) FROM PLAYER)
    """,
}


def run_queries(conn):
    for title, sql in QUERIES.items():
        print(f"\n{title}")
        rows = db.fetch_all(conn, sql)
        if rows:
            print(list(rows[0].keys()))
        for row in rows:
            print(tuple(str(value) for value in row.values()))


def run_write_test(conn):
    """Insert a test player, show the row, then delete it."""
    db.execute_write(
        conn,
        """
        INSERT INTO PLAYER
            (player_id, fname, lname, age, date_of_birth, birthplace, height,
             position, club, market_value, appearances, goals, injured)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        ("31", "Andres", "Torres", 19, "2007-11-05", "Seattle, Washington, US",
         1.85, "FW", "Real Madrid", "€2,500,000.00", 0, 0, "N"),
    )
    try:
        print("\nAndres added to the squad!")
        print(db.fetch_all(conn, "SELECT * FROM PLAYER WHERE player_id = %s", ("31",)))
    finally:
        db.execute_write(conn, "DELETE FROM PLAYER WHERE player_id = %s", ("31",))
        print("Andres has been released.")


if __name__ == "__main__":
    connection = db.get_conn()
    try:
        run_queries(connection)
        run_write_test(connection)
    except mysql.connector.Error as err:
        print("Database error:", err)
    finally:
        connection.close()

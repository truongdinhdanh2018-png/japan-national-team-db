# Japan National Football Team Database

A MySQL database for the Japan national football team, with a Python menu app. Users can sign up, log in, look up player stats and save favorite players.

Built as a team project for the Databases course at Seattle University (Fall 2026) by William, Andres and Danh.

## What's inside

| File | What it does |
| --- | --- |
| `Japan_National_Team_Database_MASTER.sql` | Creates the 13 tables, sample data, queries, view, trigger and stored procedure |
| `main.py` | The menu app |
| `db.py` | Database connection and all SQL used by the app |
| `demo.py` | Runs five example queries and an insert/delete test |
| `backup.py` | Saves the database to a `.sql` file |

## How to run

1. Change the database name on line 1 of the SQL file to your own empty database, then run the file. One insert near the end is rejected on purpose, to show the age trigger working. If your client stops there, the app's tables and data are already in place.
2. Install the packages: `pip install -r requirements.txt`
3. Copy `env.example` to `.env` and fill in your database login.
4. Run `python main.py`

## Known limits

This is a class project. Passwords are stored as plain text, so don't use a real one, and user IDs allow up to 100 users.

"""Menu app for the Japan National Football Team database. Run: python main.py"""

import datetime

import mysql.connector

import db


# ---------- Input helpers ----------

def choose(title, options):
    """Show a numbered menu and return the chosen number."""
    while True:
        print(f"\n{title}")
        for number, option in enumerate(options, start=1):
            print(f"{number}. {option}")
        answer = input("> ").strip()
        if answer.isdecimal() and 1 <= int(answer) <= len(options):
            return int(answer)
        print(f"Please enter a number from 1 to {len(options)}.")


def ask(prompt, max_length):
    """Ask until the answer is not empty and fits in the database column."""
    while True:
        answer = input(prompt).strip()
        if not answer:
            print("This can't be empty.")
        elif len(answer) > max_length:
            print(f"Please use {max_length} characters or fewer.")
        else:
            return answer


def ask_birthday():
    while True:
        answer = input("Birthday (YYYY-MM-DD): ").strip()
        try:
            birthday = datetime.datetime.strptime(answer, "%Y-%m-%d").date()
        except ValueError:
            print("Please use the format YYYY-MM-DD, for example 2004-05-17.")
            continue
        if birthday > datetime.date.today():
            print("Birthday can't be in the future.")
            continue
        return birthday


def pick_player(conn):
    """Ask for a name and return one player, or None if there is no match."""
    name = ask("Player name (first, last, or full): ", 101)
    players = db.find_players(conn, name)
    if not players:
        print(f"Player {name} not found.")
        return None
    if len(players) == 1:
        return players[0]
    choice = choose("More than one player matches:",
                    [f"{p['fname']} {p['lname']} ({p['club']})" for p in players])
    return players[choice - 1]


# ---------- Logged-in menu ----------

def show_player_stats(conn):
    player = pick_player(conn)
    if player is None:
        return
    ratings = db.get_average_rating(conn, player["player_id"])

    print(f"\n{player['fname']} {player['lname']} ({player['position']})")
    print(f"  Club:         {player['club']}")
    print(f"  Age:          {player['age']}")
    print(f"  Height:       {player['height']} m")
    print(f"  Birthplace:   {player['birthplace']}")
    print(f"  Market value: {player['market_value']}")
    print(f"  Appearances:  {player['appearances']}")
    print(f"  Goals:        {player['goals']}")
    print(f"  Injured:      {'Yes' if player['injured'] == 'Y' else 'No'}")
    if ratings["matches_count"]:
        print(f"  Avg rating:   {ratings['avg_rating']:.2f} "
              f"({ratings['matches_count']} matches)")
    else:
        print("  Avg rating:   no match data")


def add_favorite_player(conn, user):
    player = pick_player(conn)
    if player is None:
        return
    name = f"{player['fname']} {player['lname']}"
    if db.add_favorite(conn, user["user_id"], player["player_id"]):
        print(f"{name} added to your favorites!")
    else:
        print(f"{name} is already in your favorites.")


def show_favorites(conn, user):
    favorites = db.get_favorites(conn, user["user_id"])
    if not favorites:
        print("You have no favorite players yet.")
        return
    print("\nYour favorite players:")
    for p in favorites:
        print(f"  {p['fname']} {p['lname']} ({p['position']}, {p['club']})")


def user_menu(conn, user):
    """Stay here until the user logs out."""
    while True:
        option = choose("Select from menu:", [
            "Look up player stats",
            "Add favorite player",
            "View favorite players",
            "Log out",
        ])
        try:
            if option == 1:
                show_player_stats(conn)
            elif option == 2:
                add_favorite_player(conn, user)
            elif option == 3:
                show_favorites(conn, user)
            else:
                print("Logged out.")
                return
        except mysql.connector.Error as err:
            print("Database error:", err)


# ---------- Main menu ----------

def login(conn):
    username = ask("Username: ", 50)
    password = input("Password: ")
    user = db.check_login(conn, username, password)
    if user is None:
        print("Invalid username or password.")
        return
    print(f"Login successful! Welcome, {user['username']}.")
    user_menu(conn, user)


def sign_up(conn):
    username = ask("Create a username: ", 50)
    if db.get_user(conn, username):
        print("That username is taken. Log in, or sign up with a different one.")
        return
    password = ask("Create a password (max 10 characters): ", 10)
    email = ask("Email address: ", 70)
    phone = ask("Phone number (digits only, max 11): ", 11)
    birthday = ask_birthday()
    hometown = ask("Hometown: ", 30)
    try:
        db.create_user(conn, username, password, email, phone, birthday, hometown)
    except ValueError as err:
        print("Could not create account:", err)
        return
    print("\nAccount successfully created! You can log in now.")


def main():
    try:
        conn = db.get_conn()
    except mysql.connector.Error as err:
        print("Could not connect to the database:", err)
        return

    try:
        print("Welcome to the Japanese National Team, Samurai Blue!")
        print("ようこそ、日本代表へ、サムライブルー！")
        while True:
            option = choose("Select from menu:", ["Login", "Sign up", "Exit"])
            try:
                if option == 1:
                    login(conn)
                elif option == 2:
                    sign_up(conn)
                else:
                    print("Goodbye!")
                    return
            except mysql.connector.Error as err:
                print("Database error:", err)
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye!")
    finally:
        conn.close()


if __name__ == "__main__":
    main()

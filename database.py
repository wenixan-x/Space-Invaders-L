import sqlite3
import hashlib


class Database:
    def __init__(self, db_name="space_game.db"):
        self.conn = sqlite3.connect(db_name)
        self.cursor = self.conn.cursor()
        self.create_tables()

    def create_tables(self):
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                login TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                selected_skin INTEGER DEFAULT 0
            )
        """)
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS matches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                distance INTEGER,
                level INTEGER DEFAULT 1,
                survival_time REAL,
                kills_total INTEGER,
                date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)
        self.conn.commit()

    def make_hash(self, password):
        return hashlib.sha256(password.encode()).hexdigest()

    def register_user(self, login, password):
        try:
            self.cursor.execute(
                "INSERT INTO users (login, password_hash) VALUES (?, ?)",
                (login, self.make_hash(password))
            )
            self.conn.commit()
            return True, "Регистрация прошла успешно!"
        except sqlite3.IntegrityError:
            return False, "Такой логин уже занят."

    def login_user(self, login, password):
        self.cursor.execute(
            "SELECT id, login, selected_skin FROM users WHERE login = ? AND password_hash = ?",
            (login, self.make_hash(password))
        )
        user = self.cursor.fetchone()
        if user:
            return {"id": user[0], "login": user[1], "skin": user[2]}
        return None

    def update_skin(self, user_id, skin_index):
        self.cursor.execute(
            "UPDATE users SET selected_skin = ? WHERE id = ?",
            (skin_index, user_id)
        )
        self.conn.commit()

    def save_match(self, user_id, distance, level, survival_time, kills_total):
        self.cursor.execute(
            "INSERT INTO matches (user_id, distance, level, survival_time, kills_total) VALUES (?, ?, ?, ?, ?)",
            (user_id, int(distance), level, round(survival_time, 1), kills_total)
        )
        self.conn.commit()

    def get_user_stats(self, user_id):
        self.cursor.execute(
            "SELECT MAX(distance) FROM matches WHERE user_id = ?", (user_id,)
        )
        best_dist = self.cursor.fetchone()[0] or 0

        self.cursor.execute("""
            SELECT distance, level, survival_time, kills_total, date 
            FROM matches WHERE user_id = ? 
            ORDER BY id DESC LIMIT 5
        """, (user_id,))
        recent = self.cursor.fetchall()
        return best_dist, recent

import sqlite3
import os

DB_PATH = "/app/storage/db/app_data.db" if os.path.exists("/app") else "storage/db/app_data.db"

def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS custom_prompts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                prompt_name TEXT NOT NULL,
                prompt_content TEXT NOT NULL,
                UNIQUE(prompt_name)
            )
        """)
    print(" [DB] Database initialized.")

def save_prompt(user_id, name, content):
    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "INSERT INTO custom_prompts (user_id, prompt_name, prompt_content) VALUES (?, ?, ?)",
                (str(user_id), name, content)
            )
    except sqlite3.IntegrityError:
        print(f" [DB ERROR] due to: {content}")


def delete_prompt(user_id, prompt_name):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM custom_prompts WHERE user_id = ? AND prompt_name = ?", (user_id, prompt_name))
    conn.commit()
    conn.close()

def get_user_prompts(user_id):
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT prompt_name, prompt_content FROM custom_prompts WHERE user_id = ?", (str(user_id),))
        return cursor.fetchall()


def get_prompt_content(user_id, prompt_name):
    if not prompt_name:
        return ""

    try:
        with sqlite3.connect("/app/storage/db/app_data.db") as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT prompt_content FROM custom_prompts WHERE user_id = ? AND prompt_name = ?",
                (str(user_id), str(prompt_name))
            )
            result = cursor.fetchone()
            return result[0] if result else prompt_name
    except sqlite3.Error as e:
        print(f" [DB ERROR] Fallback to raw string due to: {e}")
        return prompt_name
# Sample 1: Python code with multiple bugs and security issues

import sqlite3

def get_user(db_path, username):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    # SQL injection vulnerability
    query = "SELECT * FROM users WHERE username = '" + username + "'"
    cursor.execute(query)
    result = cursor.fetchone()
    # Resource leak: connection never closed
    return result

def calculate_average(numbers):
    total = 0
    for n in numbers:
        total += n
    # Bug: division by zero when list is empty
    return total / len(numbers)

def process_user_data(user):
    # Bug: None dereference if user is None
    name = user["name"].upper()
    age = user["age"]
    # Bug: off-by-one, should be >= 18
    if age > 18:
        return f"Adult user: {name}"
    return f"Minor user: {name}"

PASSWORD = "admin123"  # Hardcoded credential

def login(username, pw):
    if pw == PASSWORD:
        return True

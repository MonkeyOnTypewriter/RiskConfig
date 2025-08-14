import sqlite3
from flask import g

DATABASE = 'test_database.db'


def initialize_database():
    connection = sqlite3.connect(DATABASE)
    with open("init_db.txt", "r") as file:
        sql_script = file.read()
    
    try:
        with connection:
            connection.executescript(sql_script)
        print("database initialized successfully!")
    except sqlite3.Error as e:
        print(f"database initialization error: {e}")
    finally:
        connection.close()


def get_connection():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
    return db

def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

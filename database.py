"""SQLite storage: one requirement has many test cases."""
import sqlite3
from contextlib import closing
from pathlib import Path

from test_case_generator import FIELDS

DB_PATH = Path(__file__).with_name("test_cases.db")
COLUMNS = ["id"] + FIELDS


def _connect(path):
    con = sqlite3.connect(path)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(f"""
        CREATE TABLE IF NOT EXISTS requirements(
            req_id INTEGER PRIMARY KEY AUTOINCREMENT, text TEXT NOT NULL,
            created TEXT DEFAULT (datetime('now', 'localtime')));
        CREATE TABLE IF NOT EXISTS test_cases(
            req_id INTEGER NOT NULL REFERENCES requirements ON DELETE CASCADE,
            {', '.join(c + ' TEXT NOT NULL' for c in COLUMNS)});
    """)
    return closing(con)


def save(text, cases, req_id=None, path=DB_PATH):
    """Insert a new record, or replace an existing one. Returns its ID."""
    with _connect(path) as con, con:
        if req_id is None:
            req_id = con.execute("INSERT INTO requirements(text) VALUES (?)", (text,)).lastrowid
        else:
            con.execute("UPDATE requirements SET text=? WHERE req_id=?", (text, req_id))
            con.execute("DELETE FROM test_cases WHERE req_id=?", (req_id,))
        marks = ",".join("?" * (len(COLUMNS) + 1))
        con.executemany(f"INSERT INTO test_cases VALUES ({marks})",
                        [[req_id] + [c[k] for k in COLUMNS] for c in cases])
    return req_id


def history(path=DB_PATH):
    with _connect(path) as con:
        return con.execute("SELECT req_id, text, created FROM requirements "
                           "ORDER BY req_id DESC").fetchall()


def load(req_id, path=DB_PATH):
    with _connect(path) as con:
        rows = con.execute(f"SELECT {','.join(COLUMNS)} FROM test_cases "
                           "WHERE req_id=? ORDER BY rowid", (req_id,)).fetchall()
    return [dict(zip(COLUMNS, row)) for row in rows]


def delete(req_id, path=DB_PATH):
    with _connect(path) as con, con:
        con.execute("DELETE FROM requirements WHERE req_id=?", (req_id,))

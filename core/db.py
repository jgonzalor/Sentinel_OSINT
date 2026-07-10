import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).resolve().parents[1] / "sentinel_osint.db"

def connect():
    return sqlite3.connect(DB_PATH)

def init_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS cases(
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          name TEXT NOT NULL, reference TEXT, description TEXT,
          status TEXT DEFAULT 'Activo', created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS activities(
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          case_id INTEGER, timestamp TEXT NOT NULL, module TEXT,
          action TEXT, target TEXT, result TEXT, notes TEXT
        );
        CREATE TABLE IF NOT EXISTS phone_labels(
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          phone_e164 TEXT NOT NULL, label TEXT NOT NULL, source TEXT,
          confidence TEXT, case_id INTEGER, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS favorites(tool_name TEXT PRIMARY KEY);
        """)

def add_case(name, reference="", description=""):
    with connect() as con:
        con.execute("INSERT INTO cases(name,reference,description,created_at) VALUES(?,?,?,?)",
                    (name,reference,description,datetime.now().isoformat(timespec="seconds")))

def cases():
    with connect() as con:
        return con.execute("SELECT id,name,reference,status,created_at FROM cases ORDER BY id DESC").fetchall()

def log(case_id, module, action, target="", result="", notes=""):
    with connect() as con:
        con.execute("""INSERT INTO activities(case_id,timestamp,module,action,target,result,notes)
                       VALUES(?,?,?,?,?,?,?)""",
                    (case_id,datetime.now().isoformat(timespec="seconds"),module,action,target,result,notes))

def add_phone_label(phone,label,source,confidence,case_id):
    with connect() as con:
        con.execute("""INSERT INTO phone_labels(phone_e164,label,source,confidence,case_id,created_at)
                       VALUES(?,?,?,?,?,?)""",
                    (phone,label,source,confidence,case_id,datetime.now().isoformat(timespec="seconds")))

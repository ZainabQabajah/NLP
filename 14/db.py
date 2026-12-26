# The database: one SQLite file, hospital.db, created on the first run (Chapter 14)
import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).parent / "hospital.db"

TABLES = """
CREATE TABLE IF NOT EXISTS departments (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS doctors (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    department_id INTEGER NOT NULL REFERENCES departments (id)
);
CREATE TABLE IF NOT EXISTS appointments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doctor_id INTEGER NOT NULL REFERENCES doctors (id),
    slot TEXT NOT NULL,            -- for example 2026-12-28 09:30
    patient_name TEXT NOT NULL,
    email TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'confirmed' CHECK (status IN ('confirmed', 'cancelled'))
);
-- The database itself refuses two active appointments with the same doctor at the same time
CREATE UNIQUE INDEX IF NOT EXISTS one_booking_per_slot
    ON appointments (doctor_id, slot) WHERE status = 'confirmed';
"""

DEPARTMENTS = [(1, "الباطنية"), (2, "الأطفال"), (3, "العيون"), (4, "الأسنان")]
DOCTORS = [
    (1, "د. سامر عواد", 1), (2, "د. ليلى حداد", 1),
    (3, "د. رنا شاهين", 2), (4, "د. كريم ناصر", 2),
    (5, "د. هدى سلامة", 3), (6, "د. يوسف خليل", 4),
]


def run(sql, values=()):
    """Runs one SQL statement and returns its rows. The values always go through ? placeholders."""
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        with conn:   # commits, or rolls back if the statement fails
            return conn.execute(sql, values).fetchall()


def init_db():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.executescript(TABLES)
        with conn:
            conn.executemany("INSERT OR IGNORE INTO departments VALUES (?, ?)", DEPARTMENTS)
            conn.executemany("INSERT OR IGNORE INTO doctors VALUES (?, ?, ?)", DOCTORS)


def get_departments():
    return {name: id for id, name in run("SELECT id, name FROM departments ORDER BY id")}


def get_doctors(department_id):
    return {name: id for id, name in
            run("SELECT id, name FROM doctors WHERE department_id = ? ORDER BY id", (department_id,))}


def get_booked_slots(doctor_id):
    return {slot for slot, in
            run("SELECT slot FROM appointments WHERE doctor_id = ? AND status = 'confirmed'", (doctor_id,))}


def save_appointment(doctor_id, slot, patient_name, email):
    """Returns the appointment's number, or None if somebody took this time a moment ago."""
    try:
        rows = run("INSERT INTO appointments (doctor_id, slot, patient_name, email) "
                   "VALUES (?, ?, ?, ?) RETURNING id", (doctor_id, slot, patient_name, email))
        return rows[0][0]
    except sqlite3.IntegrityError:
        return None


def get_upcoming(email, now):
    """The patient's active appointments from now on, the nearest first."""
    return run("""SELECT appointments.id, departments.name, doctors.name, slot, patient_name
                  FROM appointments
                  JOIN doctors ON doctors.id = appointments.doctor_id
                  JOIN departments ON departments.id = doctors.department_id
                  WHERE email = ? AND status = 'confirmed' AND slot >= ?
                  ORDER BY slot""", (email, now))


def cancel_appointment(appointment_id, email):
    # The row stays in the table for the record, and its time becomes free again
    run("UPDATE appointments SET status = 'cancelled' WHERE id = ? AND email = ?", (appointment_id, email))

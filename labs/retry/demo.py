"""A local tool succeeds, then its caller crashes before checkpointing."""
import sqlite3
import tempfile
from pathlib import Path


class Interrupted(Exception):
    pass


def create_note(service, operation_id, body):
    # The unique request key and the write are committed together by the tool.
    with sqlite3.connect(service) as db:
        db.execute("CREATE TABLE IF NOT EXISTS note ("
                   "id INTEGER PRIMARY KEY, op TEXT UNIQUE NOT NULL, body TEXT NOT NULL)")
        db.execute("INSERT INTO note(op, body) VALUES (?, ?) ON CONFLICT(op) DO NOTHING",
                   (operation_id, body))
        row = db.execute("SELECT id, body FROM note WHERE op = ?", (operation_id,)).fetchone()
        if row[1] != body:
            raise ValueError("Operation key reused for a different payload")
        return row[0]


def run_step(folder, key, interrupt=False):
    checkpoint = folder / "result"
    if checkpoint.exists():
        return int(checkpoint.read_text())
    result = create_note(folder / "notes.db", key, "Read the paper")
    if interrupt:
        raise Interrupted  # Tool has committed, but its result has not been saved.
    checkpoint.write_text(str(result))
    return result


def experiment(stable):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        try:
            run_step(root, "job-7/write-1", interrupt=True)
        except Interrupted:
            pass
        key = "job-7/write-1" if stable else "job-7/write-2"
        result = run_step(root, key)
        with sqlite3.connect(root / "notes.db") as db:
            count = db.execute("SELECT COUNT(*) FROM note").fetchone()[0]
        return result, count


if __name__ == "__main__":
    for persistent in (False, True):
        saved_id, notes = experiment(persistent)
        print(f"stable key = {str(persistent):5} | result ID = {saved_id} | notes = {notes}")

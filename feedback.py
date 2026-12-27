"""Local, editable result ratings. Feedback does not retrain either model."""
from dataclasses import asdict
from contextlib import contextmanager
from pathlib import Path
import json
import math
import sqlite3


class FeedbackStore:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as connection:
            connection.execute('''CREATE TABLE IF NOT EXISTS feedback (
                hit_id TEXT PRIMARY KEY, rating TEXT NOT NULL, note TEXT NOT NULL,
                corrected_start REAL, corrected_end REAL, hit_json TEXT NOT NULL,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)''')

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.path, timeout=10)
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def get(self, hit_id):
        with self.connect() as connection:
            connection.row_factory = sqlite3.Row
            row = connection.execute('SELECT * FROM feedback WHERE hit_id=?', (hit_id,)).fetchone()
            return dict(row) if row else None

    def save(self, hit, rating, note="", corrected_start=None, corrected_end=None, duration=None):
        if rating not in {"Correct", "Wrong", "Unsure"}:
            raise ValueError("Choose Correct, Wrong or Unsure.")
        if (corrected_start is None) != (corrected_end is None):
            raise ValueError("Supply both corrected timestamps.")
        if corrected_start is not None:
            if not all(math.isfinite(x) for x in (corrected_start, corrected_end)) or not 0 <= corrected_start < corrected_end:
                raise ValueError("Start must be nonnegative and earlier than end.")
            if duration is not None and corrected_end > duration + 1e-6:
                raise ValueError("Corrected range exceeds the source video duration.")
        with self.connect() as connection:
            connection.execute('''INSERT INTO feedback(hit_id,rating,note,corrected_start,corrected_end,hit_json)
                VALUES(?,?,?,?,?,?) ON CONFLICT(hit_id) DO UPDATE SET rating=excluded.rating,
                note=excluded.note, corrected_start=excluded.corrected_start,
                corrected_end=excluded.corrected_end,hit_json=excluded.hit_json,updated_at=CURRENT_TIMESTAMP''',
                (hit.identity, rating, note[:4000], corrected_start, corrected_end, json.dumps(asdict(hit))))

    def remove(self, hit_id):
        with self.connect() as connection:
            connection.execute('DELETE FROM feedback WHERE hit_id=?', (hit_id,))

    def export(self):
        with self.connect() as connection:
            connection.row_factory = sqlite3.Row
            rows = [dict(row) for row in connection.execute('SELECT * FROM feedback ORDER BY updated_at,hit_id')]
        for row in rows:
            row['hit'] = json.loads(row.pop('hit_json'))
        return json.dumps(rows, indent=2)

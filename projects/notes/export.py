"""Writes notes out to a CSV file."""

import csv
import io
from pathlib import Path

CSV_COLUMNS = ("id", "text")


def to_csv(notes):
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(CSV_COLUMNS)
    writer.writerows(csv_row(note) for note in notes)
    return buffer.getvalue()


def csv_row(note):
    return [note[column] for column in CSV_COLUMNS]


def write_file(path, text):
    Path(path).write_text(text, encoding="utf-8")

"""Notes kept in a JSON file."""

import json
from pathlib import Path

NOTES_FILE = Path("notes.json")


def load_notes():
    if not NOTES_FILE.exists():
        return []
    return json.loads(NOTES_FILE.read_text(encoding="utf-8"))


def save_notes(notes):
    NOTES_FILE.write_text(json.dumps(notes, indent=2), encoding="utf-8")


def add_note(text):
    notes = load_notes()
    number = max((note["id"] for note in notes), default=0) + 1
    note = {"id": number, "text": text, "tags": []}
    save_notes([*notes, note])
    return note


def list_notes(tag=None):
    notes = load_notes()
    if tag:
        notes = [note for note in notes if has_tag(note, tag)]
    return notes


def add_tag(note_id, tag):
    notes = load_notes()
    for note in notes:
        if note["id"] == note_id:
            label = normalize_tag(tag)
            if label not in note["tags"]:
                note["tags"].append(label)
            save_notes(notes)
            return True
    return False


def has_tag(note, tag):
    return normalize_tag(tag) in note["tags"]


def normalize_tag(tag):
    return tag.strip().lstrip("#").lower()

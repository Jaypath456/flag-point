"""Command-line notes: one command per run."""

import sys

from export import to_csv, write_file
from store import add_note, add_tag, list_notes, load_notes


def format_note(note):
    return f"{note['id']}. {note['text']}"


def add_command(args):
    if not args:
        return "Usage: add TEXT"
    note = add_note(" ".join(args))
    return f"Added note {note['id']}."


def list_command(args):
    notes = list_notes(args[0] if args else None)
    return "\n".join(format_note(note) for note in notes) or "No notes."


def tag_command(args):
    if len(args) != 2 or not args[0].isdigit():
        return "Usage: tag ID NAME"
    if not add_tag(int(args[0]), args[1]):
        return f"No note {args[0]}."
    return f"Tagged note {args[0]}."


def export_command(args):
    path = args[0] if args else "notes.csv"
    notes = load_notes()
    write_file(path, to_csv(notes))
    return f"Exported {len(notes)} note(s) to {path}."


COMMANDS = {
    "add": add_command,
    "list": list_command,
    "tag": tag_command,
    "export": export_command,
}


def main(argv=None):
    name, *args = (sys.argv[1:] if argv is None else argv) or [""]
    handler = COMMANDS.get(name)
    if handler is None:
        print(f"Commands: {', '.join(COMMANDS)}")
        return 1
    print(handler(args))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

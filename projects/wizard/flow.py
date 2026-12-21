"""Step-by-step signup prompt."""

import sys

from render import render_step, render_summary
from steps import STEPS, is_valid


class Wizard:
    def __init__(self):
        self.index = 0
        self.answers = {}
        self.visited = []

    def next(self, answer):
        step = STEPS[self.index]
        if not is_valid(step, answer):
            return False
        self.answers[step.key] = answer
        self.visited.append(self.index)
        self.index += 1
        return True

    def back(self):
        if not self.visited:
            return False
        self.index = self._pop_history()
        self._clear_answer(self.index)
        return True

    def _pop_history(self):
        return self.visited.pop()

    def _clear_answer(self, index):
        self.answers.pop(STEPS[index].key, None)


def run(read=input, write=print):
    wizard = Wizard()
    write(render_step(wizard.index))
    while wizard.index < len(STEPS):
        choice = read("> ").strip()
        if choice == "q":
            break
        if choice == "b":
            wizard.back()
            write(render_step(wizard.index))
        elif not wizard.next(choice):
            write("That answer is not valid.")
        elif wizard.index < len(STEPS):
            write(render_step(wizard.index))
    write(render_summary(wizard.answers))
    return wizard.answers


def preview(write=print):
    for index in range(len(STEPS)):
        write(render_step(index))


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if "--preview" in args:
        preview()
    else:
        run()


if __name__ == "__main__":
    main()

"""Which definition a call refers to, on small made-up sources."""

from flagpoint.callgraph import callees, reachable_from
from flagpoint.index import build_index

LIB = """
def helper():
    pass


class Box:
    def open(self):
        self.shake()

    def shake(self):
        helper()

    def close(self):
        pass


class Lid:
    def close(self):
        pass
"""


def graph(body):
    return build_index("x", {"lib.py": LIB, "use.py": body})


def test_self_module_alias_and_constructed_values():
    index = graph(
        "import lib\nfrom lib import Box, helper as h\n\n"
        "def a():\n    lib.helper()\n\ndef b():\n    h()\n\n"
        "def c():\n    box = Box()\n    box.open()\n\ndef d():\n    Box().shake()\n"
    )
    assert callees(index, "use.py:a") == {"lib.py:helper"}
    assert callees(index, "use.py:b") == {"lib.py:helper"}
    assert callees(index, "use.py:c") == {"lib.py:Box", "lib.py:Box.open"}
    assert callees(index, "use.py:d") == {"lib.py:Box", "lib.py:Box.shake"}
    assert callees(index, "lib.py:Box.open") == {"lib.py:Box.shake"}


def test_unknown_receiver_links_only_a_unique_method_name():
    index = graph("def a(thing):\n    thing.shake()\n    thing.close()\n")
    assert callees(index, "use.py:a") == {"lib.py:Box.shake"}


def test_a_local_name_hides_the_imported_one():
    index = graph("from lib import helper\n\ndef a(helper):\n    helper()\n")
    assert callees(index, "use.py:a") == set()


def test_only_the_body_of_an_if_is_behind_its_branch():
    index = graph(
        "def yes():\n    pass\n\ndef no():\n    pass\n\ndef test():\n    pass\n\n"
        "def run(x):\n    if test():\n        yes()\n    else:\n        no()\n"
    )
    found = reachable_from(index, "use.py:run", {("use.py:run", 11)})
    assert found == {"use.py:run", "use.py:test", "use.py:no"}

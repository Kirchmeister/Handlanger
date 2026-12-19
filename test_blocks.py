import os
import subprocess
import unittest
from blocks import History


class Tests(unittest.TestCase):
    def test_limit(self):
        h = History()
        for i in range(12):
            h.begin(str(i))
            h.stop()
        assert len(h.items) == 10 and h.items[-1].command == "2"

    def test_live(self):
        h = History()
        h.begin("read name")
        b = h.active
        for c in "ignore" + h.prefix + "B\x1fQuestion?":
            h.feed(c)
        assert b.text() == "Question?"
        h.drop(b, "output")
        h.feed("more")
        assert b.output is None
        h.clear()
        h.feed(h.prefix + "0\x1f")
        assert not h.items and not h.active

    @unittest.skipIf(os.name == "nt", "Bash test on Linux")
    def test_shell(self):
        for code, expected, status in [
            ("echo hello", "hello\n", "0"),
            ("printf '%s' \"it's fine!\"\necho ok", "it's fine!ok\n", "0"),
            ("cat <<'EOF'\n$HOME\nEOF", "$HOME\n", "0"),
            ("printf '\\033[31mred\\033[0m'; false", "red", "1"),
            ('read -p "Name? " name; echo "$name"', "Alice\n", "0"),
            ('printf "\\t"', "\t", "0"),
        ]:
            h = History()
            cmd = h.begin(code)
            output = subprocess.run(
                ["bash", "--noprofile", "--norc", "-c", cmd[:-1]],
                input="Alice\n",
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=4,
            ).stdout
            visible = "".join(h.feed(c) for c in output + "prompt")
            assert h.items[0].text() == expected, (code, h.items)
            assert h.items[0].state == status
            assert visible.endswith("prompt") and h.prefix not in visible


if __name__ == "__main__":
    unittest.main()

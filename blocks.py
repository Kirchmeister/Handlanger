"""Per-session Bash framing. Never infer commands from raw keystrokes."""

import re
import secrets
import shlex
from dataclasses import dataclass

LIMIT = 2_000_000
ANSI = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)|[@-_])")


@dataclass(eq=False)
class Block:
    command: str | None
    output: str | None = ""
    state: str = "pending"
    clipped: bool = False
    protected: bool = False

    submitted: bool = False

    def append(self, data):
        if self.output is not None and not self.protected:
            room = LIMIT - len(self.output)
            self.clipped |= len(data) > room
            self.output += data[:room]

    def text(self):
        return ANSI.sub("", self.output or "").replace("\r\n", "\n").replace("\r", "\n")


class History:
    def __init__(self):
        self.pending = []
        self.items = []
        self.active = None
        self.tail = ""

    def begin(self, code):
        if (
            self.active
            or not code.strip()
            or any(
                (ord(c) < 32 and c not in "\n\t") or 127 <= ord(c) <= 159 for c in code
            )
        ):
            raise ValueError("invalid command")
        self.active = Block(code)
        self.items.insert(0, self.active)
        del self.items[10:]
        token = secrets.token_hex(10)
        self.prefix = "\x1eHL" + token + ":"
        # Quote every byte of shell syntax as a single eval argument.
        quoted = shlex.quote(code).replace("\t", "'$'\\t''").replace("\n", "'$'\\n''")
        marker = "builtin printf '\\036HL" + token + ":%s\\037' "
        return " " + marker + "B; builtin eval -- " + quoted + "; " + marker + '"$?"\r'

    def flush_pending(self):
        text = "".join(self.pending)
        self.pending.clear()
        return text

    def stop(self):
        self.pending.clear()
        if self.active:
            self.active.append(self.tail)
            self.active.state = "stopped"
        self.active = None
        self.tail = ""

    def drop(self, item, field):
        setattr(item, field, None)
        if item.command is None and item.output is None and item in self.items:
            self.items.remove(item)

    def clear(self):
        for item in self.items:
            item.command = item.output = None
        self.items.clear()

    def feed(self, data):
        if not self.active:
            return data
        data = self.tail + data
        self.tail = ""
        visible = []

        def emit(s):
            if self.active and self.active.state == "pending":
                self.pending.append(s)
                return
            if self.active and self.active.protected:
                # Discard potential echo, including fragmented data after Enter.
                if not self.active.submitted or "\n" not in s:
                    return
                s = "\r\n" + s.split("\n", 1)[1]
                self.active.protected = self.active.submitted = False
            visible.append(s)
            if self.active and self.active.state == "live":
                self.active.append(s)

        while self.active:
            i = data.find("\x1e")
            if i < 0:
                emit(data)
                return "".join(visible)
            emit(data[:i])
            data = data[i:]
            if (
                len(data) < len(self.prefix) + 5
                and "\x1f" not in data
                and (self.prefix.startswith(data) or data.startswith(self.prefix))
            ):
                self.tail = data
                return "".join(visible)
            match = re.match(re.escape(self.prefix) + r"(B|[0-9]{1,3})\x1f", data)
            if not match:
                emit(data[0])
                data = data[1:]
                continue
            data = data[match.end() :]
            state = match[1]
            if state == "B":
                # Wait for the matching start sentinel before editing the echo.
                # Only collapse the line bearing this command's random token.
                echo = self.flush_pending()
                token = self.prefix[1:-1]
                pos = echo.find(token)
                if pos >= 0:
                    start = echo.rfind(" builtin printf", 0, pos)
                    if start < 0:
                        start = echo.rfind("\n", 0, pos) + 1
                    end = echo.find("\n", echo.rfind(token))
                    echo = echo[:start] + (
                        echo[end + 1 :].replace("\x1b[?2004l\r", "\x1b[?2004l")
                        if end >= 0
                        else ""
                    )
                visible.append(echo)
                if self.active.command:
                    visible.append(
                        self.active.command.rstrip("\n").replace("\n", "\r\n") + "\r\n"
                    )
                self.active.state = "live"
            else:
                self.active.state = state
                self.active = None
        return "".join(visible) + data

"""Handlanger 0.1.2 — desktop SSH client."""

import asyncio
import json
import sys
import ctypes
import os
from pathlib import Path
import asyncssh
import pyte
from PySide6.QtCore import Qt, QTimer, QLocale, QMimeData, QStandardPaths
from PySide6.QtGui import QFont, QPainter, QColor, QFontMetrics
from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QMainWindow,
    QTabWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSplitter,
    QScrollArea,
    QLineEdit,
    QInputDialog,
    QMessageBox,
    QDialog,
    QFormLayout,
    QComboBox,
    QSpinBox,
    QDialogButtonBox,
    QFileDialog,
    QPlainTextEdit,
)
from qasync import QEventLoop

K = Qt.Key
CTRL = Qt.KeyboardModifier.ControlModifier
SHIFT = Qt.KeyboardModifier.ShiftModifier
de = QLocale.system().name().startswith("de")


def tr(german, english):
    return german if de else english


def button(text, fn):
    b = QPushButton(text)
    b.setFocusPolicy(Qt.NoFocus)
    b.clicked.connect(lambda: fn())
    return b


def row(layout, *items):
    line = QHBoxLayout()
    for item in items:
        if item is None:
            line.addStretch()
        else:
            line.addWidget(item)
    layout.addLayout(line)


def ask(parent, text):
    return (
        QMessageBox.question(
            parent, "Handlanger", text, QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        == QMessageBox.Yes
    )


def connection_key(p):
    return f"{p['host'].lower()}:{p['port']}"


async def verified(p, pins, confirm, save, secret):
    host, port = p["host"], p["port"]
    key = await asyncio.wait_for(
        asyncssh.get_server_host_key(host, port, config=None), 15
    )
    if key is None:
        raise ValueError("Missing server key")
    name = connection_key(p)
    fp = key.get_fingerprint()
    if name in pins and pins[name] != fp:
        raise ValueError(
            tr(
                "Serverschlüssel geändert! Verbindung blockiert. ",
                "Host key changed! Connection blocked. ",
            )
            + fp
        )
    if name not in pins:
        if not await confirm(
            name
            + "\n"
            + fp
            + "\n\n"
            + tr(
                "Fingerabdruck unabhängig geprüft und vertrauenswürdig?",
                "Independently verified and trust this fingerprint?",
            )
        ):
            return
        pins[name] = fp
        save()
    pw, ok = await secret(bool(p["key"]))
    if not ok:
        return
    keys = [asyncssh.read_private_key(p["key"], pw or None)] if p["key"] else None
    return await asyncssh.connect(
        host,
        port,
        username=p["user"],
        config=None,
        known_hosts=([key], [], []),
        agent_path=None,
        client_keys=keys,
        password=None if keys else pw,
        connect_timeout=25,
        keepalive_interval=30,
    )


class Terminal(QWidget):
    def __init__(self, win, profile):
        super().__init__()
        self.win, self.profile = win, profile
        self.screen = pyte.HistoryScreen(80, 24, history=2000)
        self.stream = pyte.Stream(self.screen)
        self.proc = self.task = None
        self.selection = None
        self.flashed = self.pasted = False
        self.setFocusPolicy(Qt.StrongFocus)
        self.start = 0
        self.setFont(QFont("Consolas" if os.name == "nt" else "Monospace", 12))
        metrics = QFontMetrics(self.font())
        self.cw, self.ch = metrics.horizontalAdvance("M"), metrics.height() + 2
        self.flash = QTimer(self, singleShot=True)
        self.flash.timeout.connect(self.unflash)
        self.status = tr("Verbinde …", "Connecting …")

    def unflash(self):
        self.flashed = False
        self.update()

    def resizeEvent(self, event):
        cols, lines = max(2, (self.width() - 20) // self.cw), max(
            2, (self.height() - 16) // self.ch
        )
        self.screen.resize(lines, cols)
        if self.proc:
            self.proc.change_terminal_size(cols, lines)
        self.selection = None

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#090f18"))
        s = self.screen
        lo, hi = sorted(self.selection) if self.selection else (-1, -1)
        for y in range(s.lines):
            for x, cell in list(s.buffer[y].items()):
                if x >= s.columns:
                    continue

                def color(c, fallback):
                    if c == "default":
                        return fallback
                    return (
                        "#" + c
                        if len(c) == 6 and all(z in "0123456789abcdefABCDEF" for z in c)
                        else c.replace("bright", "")
                    )

                fg, bg = color(cell.fg, "#dee7f2"), color(cell.bg, "#090f18")
                if cell.reverse:
                    fg, bg = bg, fg
                left, top = 10 + x * self.cw, 8 + y * self.ch
                if lo <= y * s.columns + x <= hi:
                    bg = "#315689"
                painter.fillRect(left, top, self.cw, self.ch, QColor(bg))
                painter.setPen(QColor(fg))
                painter.drawText(left, top + self.ch - 5, cell.data)
        if not s.cursor.hidden:
            x, y = 10 + s.cursor.x * self.cw, 8 + s.cursor.y * self.ch
            c = QColor("#5caeff" if self.flashed else "#59e2a7")
            painter.setPen(c)
            if self.hasFocus():
                painter.fillRect(x, y, self.cw, self.ch, c)
                painter.setPen(QColor("#090f18"))
                painter.drawText(
                    x, y + self.ch - 5, s.buffer[s.cursor.y][s.cursor.x].data
                )
            else:
                painter.drawRect(x, y, self.cw - 1, self.ch - 1)
        painter.end()

    def point(self, e):
        s = self.screen
        return min(
            s.lines - 1, max(0, int(e.position().y() - 8) // self.ch)
        ) * s.columns + min(
            s.columns - 1, max(0, int(e.position().x() - 10) // self.cw)
        )

    def mousePressEvent(self, e):
        if e.button() == Qt.RightButton:
            self.paste()
        else:
            self.start = self.point(e)
            self.selection = None
            self.update()

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.LeftButton:
            self.selection = (self.start, self.point(e))
            self.update()

    def wheelEvent(self, e):
        (self.screen.prev_page if e.angleDelta().y() > 0 else self.screen.next_page)()
        self.selection = None
        self.update()

    def send(self, data):
        if not data or not self.proc:
            return
        while self.screen.history.bottom:
            self.screen.next_page()
        self.proc.stdin.write(data)
        self.selection = None
        self.update()

    def paste(self):
        if not self.proc:
            return
        data = QApplication.clipboard().text()
        if not data:
            return
        if any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in data):
            self.win.notice(
                tr(
                    "Steuerzeichen oder Zeilenumbruch: Skript separat prüfen.",
                    "Control characters or newline: review script separately.",
                )
            )
            return
        if self.pasted and not ask(
            self,
            tr("Schon eingefügt. Erneut einfügen?", "Already pasted. Paste again?"),
        ):
            return
        self.send(data)
        self.pasted = self.flashed = True
        self.flash.start(1100)
        self.win.notice(
            tr("Eingefügt · Eingabe noch nicht bestätigt", "Pasted · Enter not sent")
        )

    def keyPressEvent(self, e):
        key, mod = e.key(), e.modifiers()
        if key in (K.Key_Control, K.Key_Shift, K.Key_Alt, K.Key_Meta, K.Key_AltGr):
            return
        if mod & CTRL and key == K.Key_C:
            if mod & SHIFT:
                self.send(chr(3))
                return
            if not self.selection:
                self.win.notice(
                    tr(
                        "Nichts markiert · Abbruch mit Strg+Umschalt+C",
                        "No selection · Interrupt with Ctrl+Shift+C",
                    )
                )
                return
            a, b = sorted(self.selection)
            n = self.screen.columns
            lines = self.screen.display
            self.win.copy(
                "\n".join(
                    lines[i][
                        a % n if i == a // n else 0 : b % n + 1 if i == b // n else n
                    ].rstrip()
                    for i in range(a // n, b // n + 1)
                )
            )
            return
        if mod & CTRL and (key == K.Key_V or (key == K.Key_P and mod & SHIFT)):
            self.paste()
            return
        if mod & CTRL and not mod & Qt.AltModifier and 65 <= key <= 90:
            self.send(chr(key - 64))
            return
        seq = {
            K.Key_Return: "\r",
            K.Key_Enter: "\r",
            K.Key_Backspace: "\x7f",
            K.Key_Escape: "\x1b",
            K.Key_Tab: "\t",
            K.Key_Up: "\x1b[A",
            K.Key_Down: "\x1b[B",
            K.Key_Right: "\x1b[C",
            K.Key_Left: "\x1b[D",
            K.Key_Delete: "\x1b[3~",
            K.Key_Home: "\x1b[H",
            K.Key_End: "\x1b[F",
            K.Key_PageUp: "\x1b[5~",
            K.Key_PageDown: "\x1b[6~",
        }
        if key in (K.Key_Return, K.Key_Enter):
            self.pasted = False
        self.send(seq.get(key, e.text()))

    def focusNextPrevChild(self, next):
        return False

    async def dialog(self, box):
        future = asyncio.get_running_loop().create_future()
        box.finished.connect(
            lambda code: None if future.done() else future.set_result(code)
        )
        box.open()
        try:
            return await future
        finally:
            box.hide()
            box.deleteLater()

    async def trust(self, text):
        box = QMessageBox(
            QMessageBox.Question,
            "Handlanger",
            text,
            QMessageBox.Yes | QMessageBox.No,
            self,
        )
        box.setTextFormat(Qt.PlainText)
        box.setDefaultButton(QMessageBox.No)
        return await self.dialog(box) == QMessageBox.Yes

    async def secret(self, key):
        box = QInputDialog(self)
        box.setWindowTitle(self.profile["name"])
        box.setLabelText(
            tr("Schlüsselpassphrase (optional)", "Key passphrase (optional)")
            if key
            else tr("Passwort", "Password")
        )
        box.setTextEchoMode(QLineEdit.Password)
        ok = await self.dialog(box)
        return box.textValue(), ok

    async def run(self):
        p = self.profile
        conn = None
        try:
            async with self.win.auth:
                conn = await verified(
                    p,
                    self.win.cfg.setdefault("pins", {}),
                    self.trust,
                    self.win.save,
                    self.secret,
                )
            if not conn:
                return
            self.proc = await conn.create_process(
                term_type="xterm-256color",
                term_size=(self.screen.columns, self.screen.lines),
                errors="replace",
                stderr=asyncssh.STDOUT,
            )
            self.status = tr("Verbunden", "Connected")
            self.win.refresh()
            while data := await self.proc.stdout.read(8192):
                self.stream.feed(data)
                self.update()
                await asyncio.sleep(0.005)
        except Exception as exc:
            box = QMessageBox(
                QMessageBox.Warning,
                "SSH",
                str(exc) or type(exc).__name__,
                QMessageBox.Ok,
                self,
            )
            box.setTextFormat(Qt.PlainText)
            await self.dialog(box)
        finally:
            self.proc = None
            if conn:
                conn.close()
            self.status = tr("Getrennt", "Disconnected")
            self.win.refresh()


class Window(QMainWindow):
    def __init__(self, path):
        global de
        super().__init__()
        self.auth = asyncio.Lock()
        self.path = path
        self.cfg = json.loads(path.read_text("utf8")) if path.exists() else {}
        self.profiles = self.cfg.setdefault("profiles", [])
        if self.cfg.get("lang"):
            de = self.cfg["lang"] == 1
        self.setWindowTitle("Handlanger  •  0.1.2")
        self.resize(1210, 760)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        title = QLabel("❯_  Handlanger")
        title.setObjectName("brand")
        row(
            layout,
            title,
            QLabel("0.1.2"),
            None,
            button("☼", self.theme),
            button(tr("Einstellungen", "Settings"), self.settings),
        )
        split = QSplitter()
        layout.addWidget(split, 1)
        self.side = QScrollArea()
        self.side.setWidgetResizable(True)
        split.addWidget(self.side)
        right = QWidget()
        split.addWidget(right)
        split.setSizes([280, 930])
        panel = QVBoxLayout(right)
        panel.setContentsMargins(0, 0, 0, 0)
        self.info = QLabel()
        self.info.setTextFormat(Qt.PlainText)
        row(
            panel,
            self.info,
            None,
            button(tr("Neu verbinden", "Reconnect"), self.retry),
            button(tr("Skript …", "Script …"), self.script),
            button("▣  Screenshot", self.shot),
        )
        self.tabs = QTabWidget()
        self.tabs.setMovable(True)
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.tabBarDoubleClicked.connect(self.rename)
        self.tabs.currentChanged.connect(self.refresh)
        panel.addWidget(self.tabs)
        self.welcome = QLabel(
            tr(
                "Neue Verbindung anlegen oder links einen Server auswählen.",
                "Add a connection or select a server on the left.",
            )
        )
        self.welcome.setAlignment(Qt.AlignCenter)
        panel.addWidget(self.welcome, 1)
        self.message = QLabel()
        row(layout, QLabel("SSH   /   UTF-8"), None, self.message)
        self.expiry = QTimer(self, singleShot=True)
        self.expiry.timeout.connect(self.clear)
        self.owned = None
        QApplication.clipboard().dataChanged.connect(self.changed)
        self.build()
        self.refresh()
        self.style_ui()

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.cfg, indent=2), "utf8")
        tmp.replace(self.path)

    def theme(self):
        self.cfg["light"] = not self.cfg.get("light")
        self.save()
        self.style_ui()

    def style_ui(self):
        bg, panel, fg, accent = (
            ("#edf2f6", "#ffffff", "#203043", "#006e5c")
            if self.cfg.get("light")
            else ("#101620", "#1c2633", "#e0eaf6", "#5be2bc")
        )
        self.setStyleSheet(f"""
        QWidget {{background:{bg};color:{fg};font-size:14px}}
        QLabel#brand {{font-size:22px;font-weight:bold;color:{accent};padding:10px}}
        QPushButton,QTabBar::tab,QLineEdit,QComboBox,QSpinBox,QPlainTextEdit {{background:{panel};border:1px solid #536478;border-radius:6px;padding:8px}}
        QPushButton#host {{text-align:left;padding:13px}}
        QPushButton:hover,QTabBar::tab:selected {{color:{accent};border:1px solid {accent}}}
        QTabBar::tab {{padding:10px 15px}}
        QFrame,QTabWidget::pane {{border:0}}
        Terminal {{font:12pt "{'Consolas' if os.name=='nt' else 'Monospace'}"}}
        """)

    def build(self):
        w = QWidget()
        box = QVBoxLayout(w)
        row(
            box, QLabel(tr("VERBINDUNGEN", "CONNECTIONS")), None, button("+", self.edit)
        )
        for p in self.profiles:
            b = button(
                p["name"] + "\n" + p["user"] + "@" + p["host"] + ":" + str(p["port"]),
                lambda p=p: self.open(p),
            )
            b.setObjectName("host")
            row(box, b, button("✎", lambda p=p: self.edit(p)))
        box.addWidget(button(tr("+ Neue Verbindung", "+ New connection"), self.edit))
        box.addStretch()
        self.side.setWidget(w)

    def form(self, title):
        d = QDialog(self)
        d.setWindowTitle(title)
        d.setMinimumWidth(440)
        form = QFormLayout(d)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(d.accept)
        buttons.rejected.connect(d.reject)
        return d, form, buttons

    def settings(self):
        d, f, b = self.form(tr("Einstellungen", "Settings"))
        lang = QComboBox()
        lang.addItems(["System", "Deutsch", "English"])
        lang.setCurrentIndex(self.cfg.get("lang", 0))
        f.addRow(tr("Sprache ab Neustart", "Language after restart"), lang)
        seconds = QSpinBox()
        seconds.setRange(0, 3600)
        seconds.setValue(self.cfg.get("seconds", 10))
        f.addRow(
            tr(
                "Ablage leeren · Sekunden (0 = aus)",
                "Clear clipboard · seconds (0 = off)",
            ),
            seconds,
        )
        f.addRow(b)
        if d.exec():
            self.cfg.update(lang=lang.currentIndex(), seconds=seconds.value())
            self.save()

    def edit(self, p=None):
        d, f, b = self.form(tr("Verbindung", "Connection"))
        fields = {}
        for name, label in zip(
            ["name", "host", "user", "port", "key"],
            [
                "Name",
                "Host",
                tr("Benutzer", "User"),
                "Port",
                tr("Privater Schlüssel (optional)", "Private key (optional)"),
            ],
        ):
            fields[name] = QLineEdit(
                str((p or {}).get(name, 22 if name == "port" else ""))
            )
            f.addRow(label, fields[name])

        def choose():
            path = QFileDialog.getOpenFileName(d)[0]
            if path:
                fields["key"].setText(path)

        f.addRow(button(tr("Schlüssel auswählen", "Choose key"), choose))
        if p:

            def delete():
                if ask(d, tr("Profil löschen?", "Delete profile?")):
                    self.profiles.remove(p)
                    self.save()
                    self.build()
                    d.reject()

            f.addRow(button(tr("Profil löschen", "Delete profile"), delete))
        f.addRow(b)
        while d.exec():
            values = {k: v.text().strip() for k, v in fields.items()}
            if (
                all(values[k] for k in ("host", "user", "name"))
                and values["port"].isdecimal()
                and len(values["port"]) <= 5
                and 0 < int(values["port"]) <= 65535
            ):
                values["port"] = int(values["port"])
                if p:
                    p.update(values)
                else:
                    self.profiles.append(values)
                self.save()
                self.build()
                return
            QMessageBox.warning(
                self,
                "Handlanger",
                tr(
                    "Name, Host, Benutzer und Port prüfen.",
                    "Check name, host, user and port.",
                ),
            )

    def open(self, p):
        if self.tabs.count() >= 10:
            self.notice(tr("Maximal 10 Tabs", "Maximum 10 tabs"))
            return
        t = Terminal(self, p.copy())
        i = self.tabs.addTab(t, p["name"])
        self.tabs.setTabToolTip(i, p["name"])
        self.tabs.setCurrentIndex(i)
        self.refresh()
        t.task = asyncio.ensure_future(t.run())

    def refresh(self, *args):
        t = self.tabs.currentWidget()
        self.tabs.setVisible(bool(t))
        self.welcome.setVisible(not t)
        self.info.setText(
            f"{t.status}  ·  {t.profile['user']}@{t.profile['host']}  ·  {self.tabs.count()}/10"
            if t
            else ""
        )
        if t:
            t.setFocus()

    def retry(self):
        t = self.tabs.currentWidget()
        if t and t.task.done():
            t.status = tr("Verbinde …", "Connecting …")
            self.refresh()
            t.task = asyncio.ensure_future(t.run())

    def rename(self, i):
        if i >= 0:
            s, ok = QInputDialog.getText(self, "Tab", "Name", text=self.tabs.tabText(i))
            if ok and s.strip():
                self.tabs.setTabText(i, s.strip())
                self.tabs.setTabToolTip(i, s.strip())

    def script(self):
        t = self.tabs.currentWidget()
        if not t or not t.proc:
            return
        d, f, b = self.form(
            tr("Befehle prüfen und ausführen", "Review and execute commands")
        )
        text = QPlainTextEdit()
        text.setMinimumSize(570, 320)
        f.addRow(
            QLabel(
                tr(
                    "Nur am Shell-Prompt verwenden. Keine Passwörter!",
                    "Use only at a shell prompt. No passwords!",
                )
            )
        )
        f.addRow(text)
        b.button(QDialogButtonBox.Ok).setText(tr("Ausführen", "Execute"))
        f.addRow(b)
        if d.exec() and text.toPlainText().strip():
            code = text.toPlainText()
            if any(ord(c) < 32 and c != "\n" or 127 <= ord(c) <= 159 for c in code):
                self.notice(
                    tr("Steuerzeichen abgelehnt", "Control characters rejected")
                )
                return
            t.send(code.rstrip("\n") + "\r")
        t.setFocus()

    def notice(self, msg):
        self.message.setText(msg)

    def shot(self):
        t = self.tabs.currentWidget()
        if t:
            self.copy(t.grab().toImage())

    def changed(self):
        if (
            self.owned is not None
            and QApplication.clipboard().mimeData() is not self.owned
        ):
            self.expiry.stop()
            self.owned = None

    def copy(self, value):
        self.expiry.stop()
        mime = QMimeData()
        if isinstance(value, str):
            mime.setText(value)
        else:
            mime.setImageData(value)
        for tag in (
            "ExcludeClipboardContentFromMonitorProcessing",
            "CanIncludeInClipboardHistory",
            "CanUploadToCloudClipboard",
        ):
            mime.setData('application/x-qt-windows-mime;value="' + tag + '"', bytes(4))
        QApplication.clipboard().setMimeData(mime)
        self.owned = mime
        if os.name == "nt":
            self.sequence = ctypes.windll.user32.GetClipboardSequenceNumber()
        sec = self.cfg.get("seconds", 10)
        if sec:
            self.expiry.start(sec * 1000)
        self.notice(
            ("Screenshot" if not isinstance(value, str) else "Text")
            + tr(" kopiert", " copied")
            + (f" · {sec} s" if sec else "")
        )

    def clear(self):
        cb = QApplication.clipboard()
        if (
            self.owned is not None
            and cb.mimeData() is self.owned
            and (
                os.name != "nt"
                or self.sequence == ctypes.windll.user32.GetClipboardSequenceNumber()
            )
        ):
            cb.clear()
            self.notice(tr("Ablage geleert", "Clipboard cleared"))
        self.owned = None

    def close_tab(self, i):
        t = self.tabs.widget(i)
        if not t.task.done() and not ask(
            self, tr("Sitzung schließen?", "Close session?")
        ):
            return
        t.task.cancel()
        self.tabs.removeTab(i)
        t.task.add_done_callback(lambda future: t.deleteLater())

    def closeEvent(self, event):
        tasks = [self.tabs.widget(i).task for i in range(self.tabs.count())]
        count = sum(not task.done() for task in tasks)
        if count and not ask(
            self,
            tr(
                f"{count} Sitzungen schließen und Handlanger beenden?",
                f"Close {count} sessions and exit Handlanger?",
            ),
        ):
            event.ignore()
            return
        for task in tasks:
            task.cancel()
        if self.expiry.isActive():
            self.clear()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("Handlanger")
    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)
    path = (
        Path(QStandardPaths.writableLocation(QStandardPaths.AppConfigLocation))
        / "settings.json"
    )
    win = Window(path)
    win.show()
    with loop:
        loop.run_forever()

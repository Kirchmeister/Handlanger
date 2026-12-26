"""Handlanger 0.7.1 — desktop SSH client."""

import asyncio
from PySide6.QtWidgets import QTableWidget, QTableWidgetItem, QHeaderView
from PySide6.QtGui import QDesktopServices
from PySide6.QtCore import QUrl, QDir, QObject, QEvent

VERSION = "0.7.1"
import operations as ops
import re
from datetime import datetime
from PySide6.QtCore import QPoint
import tips_de, tips_en
from PySide6.QtCore import QSize, QRect
from blocks import History
from PySide6.QtWidgets import (
    QTabBar,
    QMenu,
    QColorDialog,
    QCheckBox,
    QFrame,
    QSizePolicy,
)
import json
import sys
import ctypes
import os
from pathlib import Path
import asyncssh
import pyte
from PySide6.QtCore import Qt, QTimer, QLocale, QMimeData, QStandardPaths
from PySide6.QtGui import QIcon, QPixmap, QFont, QPainter, QColor, QFontMetrics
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
    QScrollBar,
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


def safe_default(buttons):
    ok = buttons.button(QDialogButtonBox.Ok)
    cancel = buttons.button(QDialogButtonBox.Cancel)
    ok.setDefault(False)
    cancel.setDefault(True)
    cancel.setFocus()


class QuestionNavigation(QObject):
    def eventFilter(self, target, event):
        box = self.parent()
        if event.type() == QEvent.FocusIn and target is not box:
            if box.defaultButton() is not target:
                box.setDefaultButton(target)
        if event.type() == QEvent.KeyPress:
            if event.key() in (K.Key_Left, K.Key_Right, K.Key_Up, K.Key_Down):
                other = (
                    QMessageBox.Yes
                    if box.defaultButton() is box.button(QMessageBox.No)
                    else QMessageBox.No
                )
                box.button(other).setFocus()
                return True
            if event.key() in (K.Key_Enter, K.Key_Return):
                box.defaultButton().click()
                return True
        return False


def localize_question(box):
    box.button(QMessageBox.Yes).setText(tr("Ja", "Yes"))
    box.button(QMessageBox.No).setText(tr("Nein", "No"))
    box.setDefaultButton(QMessageBox.No)
    box.button(QMessageBox.No).setFocus()
    box.setEscapeButton(QMessageBox.No)
    nav = QuestionNavigation(box)
    for target in (box, box.button(QMessageBox.Yes), box.button(QMessageBox.No)):
        target.installEventFilter(nav)


def profile_text(cfg, include_paths=False, compact=False):
    guide = "https://github.com/Kirchmeister/Handlanger/blob/main/AI-INSTRUCTIONS.md"
    intro = tr(
        f"Ich nutze Handlanger {VERSION} unter Windows für SSH und SFTP anstelle von PuTTY und PowerShell.",
        f"I use Handlanger {VERSION} on Windows for SSH and SFTP instead of PuTTY and PowerShell.",
    )
    manual = tr(
        "Ich führe alles selbst aus. Kein Serverzugriff für dich. Erkläre kurz die Wirkung, gib mir pro Schritt einen Codeblock und warte auf meine Rückmeldung.",
        "I execute every step myself. You have no server access. Explain the effect, give one code block per step and wait for feedback.",
    )
    docs = (
        tr(
            "Prüfe bei Bedarf die aktuelle Anleitung auf GitHub.",
            "Consult the current GitHub guide when needed.",
        )
        + "\n"
        + guide
    )
    if compact:
        lines = [
            intro,
            manual,
            tr(
                "Strg+Umschalt+V zum Prüfen. Eingabe und Ausgabe als Blöcke kopierbar. Nur bereinigte Ausgaben oder Screenshots anfordern, nie Geheimnisse.",
                "Ctrl+Shift+V to review. Input and output blocks can be copied. Request only redacted output or screenshots, never secrets.",
            ),
            "@upload @UPLOAD/file @HOME/",
            "@download @TEMP/file @DOWNLOAD/file",
            docs,
        ]
    else:
        lines = [
            intro,
            "",
            tr("Ablauf", "Workflow"),
            manual,
            tr(
                "Ich prüfe Bash-Befehle mit Strg+Umschalt+V am freien Shell-Prompt und bestätige sie selbst. Ich kann Eingabe und Ausgabe separat als Blöcke kopieren, auch während einer Rückfrage.",
                "I review Bash commands with Ctrl+Shift+V at an empty shell prompt and confirm manually. I can copy input and output as separate blocks, even while a prompt is pending.",
            ),
            "",
            tr("Dateiübertragung", "File transfers"),
            tr(
                "Nutze @UPLOAD und @DOWNLOAD für lokale Ordner, @HOME für das SFTP-Startverzeichnis und @TEMP für /tmp. Gib jeden Transfer einzeln über Strg+Umschalt+V an, getrennt von Bash.",
                "Use @UPLOAD and @DOWNLOAD for local folders, @HOME for the SFTP starting directory and @TEMP for /tmp. Give each transfer separately via Ctrl+Shift+V, outside Bash.",
            ),
            "@upload @UPLOAD/update.zip @HOME/",
            "@download @HOME/backup.zip @DOWNLOAD/backup.zip",
            "",
            tr("Rückmeldung und Sicherheit", "Feedback and safety"),
            tr(
                "Bitte bei Bedarf um den bereinigten Ausgabeblock oder einen geschwärzten Screenshot des aktiven Terminals. Fordere keine Passwörter, MFA-Codes oder privaten Schlüssel an.",
                "Ask for a redacted output block or redacted screenshot of the active terminal if needed. Never request passwords, MFA codes or private keys.",
            ),
            "",
            docs,
        ]
    if include_paths:
        for folder in ("upload", "download"):
            if cfg.get(folder):
                lines.append(
                    "@" + folder.upper() + " = " + QDir.toNativeSeparators(cfg[folder])
                )
    return "\n".join(lines)


def ask(parent, text):
    box = QMessageBox(
        QMessageBox.Question,
        "Handlanger",
        text,
        QMessageBox.Yes | QMessageBox.No,
        parent,
    )
    box.setTextFormat(Qt.PlainText)
    localize_question(box)
    accepted = box.exec() == QMessageBox.Yes
    box.deleteLater()
    return accepted


def connection_key(p):
    return f"{p['host'].lower()}:{p['port']}"


class Login(asyncssh.SSHClient):
    """Ask only when requested. Never reuse a password as a second factor."""

    def __init__(self, ask_secret):
        self.ask_secret = ask_secret
        self.password_sent = False
        self.interactive_started = False
        self.cancelled = False

    async def password_auth_requested(self):
        if self.password_sent or self.cancelled:
            return None
        self.password_sent = True
        value, ok = await self.ask_secret(False)
        self.cancelled = not ok
        return value if ok else None

    def kbdint_auth_requested(self):
        if self.interactive_started or self.cancelled:
            return None
        self.interactive_started = True
        return ""

    async def kbdint_challenge_received(self, name, instructions, lang, prompts):
        answers = []
        for prompt, _ in prompts:
            question = "\n".join(
                part for part in (name[:120], instructions[:600], prompt[:300]) if part
            )
            value, ok = await self.ask_secret(
                False, question or tr("Antwort", "Response")
            )
            if not ok:
                self.cancelled = True
                return None
            answers.append(value)
        return answers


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
    keys = None
    if p["key"]:
        pw, ok = await secret(True)
        if not ok:
            return
        keys = [asyncssh.read_private_key(p["key"], pw or None)]
    login = Login(secret)
    try:
        return await asyncssh.connect(
            client_factory=lambda: login,
            kbdint_auth=not p.get("test_key", False),
            password_auth=not bool(keys),
            host=host,
            port=port,
            username=p["user"],
            config=None,
            known_hosts=([key], [], []),
            agent_path=None,
            client_keys=keys,
            connect_timeout=120,
            login_timeout=110,
            keepalive_interval=30,
        )
    except asyncssh.PermissionDenied:
        if login.cancelled:
            return
        raise


def guide_url():
    return "https://github.com/Kirchmeister/Handlanger/blob/main/" + tr(
        "USER-GUIDE-de.md", "USER-GUIDE.md"
    )


def guide_link():
    link = QLabel()
    link.setOpenExternalLinks(True)
    link.setTextInteractionFlags(Qt.TextBrowserInteraction)
    update_link(link)
    return link


def update_link(link):
    url = guide_url()
    link.setText(f'<a href="{url}" style="color:#3287d6">{url}</a>')


class CommandButton(QPushButton):
    def __init__(self, command, action):
        super().__init__()
        self.preview = "❯  " + " ".join(command.split())
        self.setFocusPolicy(Qt.NoFocus)
        self.clicked.connect(lambda: action())
        self.command = command
        self.popup = None
        self.delay = QTimer(self, singleShot=True)
        self.delay.timeout.connect(self.show_preview)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.full_view)

    def enterEvent(self, e):
        super().enterEvent(e)
        self.delay.start(400)

    def leaveEvent(self, e):
        self.dismiss()
        super().leaveEvent(e)

    def hideEvent(self, e):
        self.dismiss()
        super().hideEvent(e)

    def dismiss(self):
        self.delay.stop()
        if self.popup is not None:
            self.popup.hide()
            self.popup.deleteLater()
            self.popup = None

    def show_preview(self):
        win = self.window()
        if (
            not self.isVisible()
            or not isinstance(win, QMainWindow)
            or QApplication.activeModalWidget()
        ):
            return
        self.dismiss()
        root = win.centralWidget()
        pos = self.mapTo(root, QPoint(0, self.height() + 5))
        view = QPlainTextEdit(root)
        self.popup = view
        view.setReadOnly(True)
        view.setFocusPolicy(Qt.NoFocus)
        view.setAttribute(Qt.WA_TransparentForMouseEvents)
        view.setStyleSheet(
            "background:#142337;color:#eef6ff;border:2px solid #599aff;border-radius:6px;padding:8px;font:14px 'Consolas','Monospace'"
        )
        view.setPlainText(self.command)
        width = min(root.width() - 20, max(430, min(850, self.width() + 180)))
        height = min(
            max(70, root.height() - pos.y() - 8),
            max(
                74,
                54
                + 22
                * sum(
                    1 + len(line) // max(1, (width - 48) // 9)
                    for line in self.command.splitlines()
                ),
            ),
        )
        view.setGeometry(
            max(8, min(pos.x(), root.width() - width - 8)), pos.y(), width, height
        )
        view.show()
        view.raise_()
        self.destroyed.connect(view.deleteLater)

    def full_view(self, *args):
        self.dismiss()
        d = QDialog(self.window())
        d.setWindowTitle(tr("Vollständiger Befehl", "Full command"))
        d.resize(740, 450)
        box = QVBoxLayout(d)
        text = QPlainTextEdit()
        text.setReadOnly(True)
        text.setPlainText(self.command)
        box.addWidget(text)
        box.addWidget(button(tr("Schließen", "Close"), d.accept))
        d.exec()
        d.deleteLater()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.setText(
            self.fontMetrics()
            .elidedText(self.preview, Qt.ElideMiddle, max(0, self.width() - 20))
            .replace("&", "&&")
        )


class Tips(QDialog):
    def __init__(self, win, first=0):
        super().__init__(win)
        self.setWindowTitle(tr("Wusstest du schon?", "Did you know?"))
        self.setMinimumWidth(530)
        self.page = first * 2
        self.tips = tips_de.TIPS if de else tips_en.TIPS
        box = QVBoxLayout(self)
        box.setContentsMargins(25, 22, 25, 20)
        box.setSpacing(15)
        self.counter = QLabel()
        self.counter.setStyleSheet(
            "color:"
            + ("#006c58" if win.cfg.get("light") else "#59e5bf")
            + ";font-weight:bold"
        )
        box.addWidget(self.counter)
        self.title = QLabel()
        self.title.setStyleSheet("font-size:20px;font-weight:bold")
        box.addWidget(self.title)
        self.body = QLabel()
        self.body.setWordWrap(True)
        self.body.setMinimumHeight(104)
        self.body.setFixedWidth(480)
        self.body.setStyleSheet("font-size:16px")
        box.addWidget(self.body)
        self.auto = QCheckBox(tr("Tipps beim Start anzeigen", "Show tips at startup"))
        self.auto.setChecked(win.cfg.get("tips", True))
        box.addWidget(guide_link())
        box.addWidget(self.auto)
        self.back = button(tr("← Zurück", "← Back"), lambda: self.move_page(-1))
        self.next = button("", lambda: self.move_page(1))
        self.next.setDefault(True)
        self.next.setStyleSheet(
            "background:#1959b8;color:white;font-weight:bold;padding:10px 16px"
        )
        close = button(tr("Schließen", "Close"), self.reject)
        for b in (close, self.back, self.next):
            b.setFocusPolicy(Qt.StrongFocus)
            b.setAutoDefault(False)
        self.next.setDefault(True)
        row(box, close, None, self.back, self.next)
        self.move_page(0)

    def move_page(self, step):
        self.page += step
        if self.page >= 2 * len(self.tips):
            self.accept()
            return
        i, how = divmod(self.page, 2)
        title, summary, steps = self.tips[i]
        self.counter.setText(
            tr(f"Tipp {i+1} von {len(self.tips)}", f"Tip {i+1} of {len(self.tips)}")
            + "    /    "
            + (
                tr("So funktioniert’s", "How to use it")
                if how
                else tr("Wusstest du schon?", "Did you know?")
            )
        )
        self.title.setText(title)
        self.body.setText(steps if how else summary)
        self.back.setEnabled(self.page > 0)
        self.next.setText(
            tr("Fertig", "Done")
            if self.page == 2 * len(self.tips) - 1
            else (
                tr("Nächster Tipp →", "Next tip →") if how else tr("Weiter →", "Next →")
            )
        )


class Sessions(QTabBar):
    def __init__(self):
        super().__init__()
        self.setExpanding(False)
        self.setUsesScrollButtons(True)
        self.setElideMode(Qt.ElideRight)
        self.setIconSize(QSize(42, 22))
        self.panes = QSplitter()
        self.panes.setChildrenCollapsible(False)
        self.mode = 0
        self.views = []

    def addTab(self, t, name):
        used = {self.widget(j).number for j in range(self.count())}
        t.number = next(n for n in range(1, 11) if n not in used)
        palette = [
            "#5ce0bc",
            "#ffbd63",
            "#b8a2ff",
            "#79caff",
            "#ff91ae",
            "#cee677",
            "#e8b3fb",
            "#89dce9",
            "#ff9773",
            "#dddfe3",
        ]
        taken = {self.widget(j).tint for j in range(self.count())}
        tint = t.profile.get("color") or palette[t.number - 1]
        t.tint = (
            tint if tint not in taken else next(c for c in palette if c not in taken)
        )
        t.frame = QFrame()
        t.frame.setObjectName("sessionFrame")
        layout = QVBoxLayout(t.frame)
        layout.setContentsMargins(3, 3, 3, 3)
        layout.setSpacing(0)
        t.header = button("", lambda: t.setFocus())
        t.header.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        t.header.setFixedHeight(32)
        t.header.setIconSize(QSize(42, 22))
        layout.addWidget(t.header)
        layout.addWidget(t, 1)
        t.frame.hide()
        self.panes.addWidget(t.frame)
        i = super().addTab(name)
        self.setTabData(i, t)
        return i

    def widget(self, i):
        return self.tabData(i) if i >= 0 else None

    def currentWidget(self):
        return self.widget(self.currentIndex())

    def removeTab(self, i):
        t = self.widget(i)
        t.frame.hide()
        self.views = [v for v in self.views if v is not t]
        super().removeTab(i)

    def arrange(self):
        current = self.currentWidget()
        self.panes.setVisible(bool(current))
        if not current:
            return
        pool = [self.widget(i) for i in range(self.count())]
        pool = [t for t in pool if t]
        size = min(len(pool), self.mode or 1)
        views = [t for t in self.views if t in pool][:size]
        if current not in views:
            views = views[: size - 1] + [current]
        views += [t for t in pool if t not in views][: size - len(views)]
        if views != self.views:
            self.views = views
            for t in pool:
                t.frame.setVisible(t in views)
            self.panes.setSizes(
                [
                    1000 if self.panes.widget(i) in [v.frame for v in views] else 0
                    for i in range(self.panes.count())
                ]
            )
        for t in pool:
            t.update()


class PaneScreen(pyte.HistoryScreen):
    """Preserve off-screen columns during resize and scrollback navigation."""

    scrolled = 0

    def index(self):
        if self.cursor.y == (self.margins.bottom if self.margins else self.lines - 1):
            self.scrolled += 1
        super().index()

    def after_event(self, event):
        # pyte truncates scrollback after paging. Keep only its cursor update.
        super().after_event(
            "viewport" if event in ("prev_page", "next_page") else event
        )

    def erase_in_line(self, how=0, private=False):
        if how in (0, 2):
            line = self.buffer[self.cursor.y]
            for x in list(line):
                if x >= self.columns:
                    del line[x]
        super().erase_in_line(how, private)

    def erase_in_display(self, how=0, *args, **kwargs):
        for y, line in self.buffer.items():
            if (
                how in (2, 3)
                or (how == 0 and y >= self.cursor.y)
                or (how == 1 and y < self.cursor.y)
            ):
                for x in list(line):
                    if x >= self.columns:
                        del line[x]
        super().erase_in_display(how, *args, **kwargs)


class Terminal(QWidget):
    def __init__(self, win, profile):
        super().__init__()
        self.win, self.profile = win, profile
        self.history = History()
        self.echo_timer = QTimer(self, singleShot=True)
        self.echo_timer.timeout.connect(self.echo_timeout)
        self.offset = 0
        self.bar = QScrollBar(Qt.Vertical, self)
        self.bar.setFocusPolicy(Qt.NoFocus)
        self.bar.setRange(0, 0)
        self.bar.valueChanged.connect(lambda _: self.update())
        self.drag_timer = QTimer(self, interval=40)
        self.drag_timer.timeout.connect(self.drag_step)
        self.drag_pos = None
        self.setMinimumSize(160, 90)
        self.saved_column = None
        self.resize_timer = QTimer(self, singleShot=True)
        self.resize_timer.timeout.connect(self.apply_size)
        self.screen = PaneScreen(80, 24, history=2000)
        self.stream = pyte.Stream(self.screen)
        self.proc = self.task = self.conn = None
        self.locked = False
        self.stamp = ""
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
        width = self.bar.sizeHint().width()
        self.bar.setGeometry(self.width() - width, 0, width, self.height())
        # Ignore transient splitter geometry while Qt moves panes.
        if self.isVisible():
            self.resize_timer.start(100)

    def showEvent(self, event):
        super().showEvent(event)
        self.resize_timer.start(100)

    def apply_size(self):
        if not self.isVisible() or self.isMinimized() or self.window().isMinimized():
            return
        cols, lines = max(2, (self.width() - 20 - self.bar.width()) // self.cw), max(
            2, (self.height() - 16) // self.ch
        )
        # pyte normally discards the first rows even when the bottom is empty.
        s = self.screen
        if (cols, lines) == (s.columns, s.lines):
            return
        if lines < s.lines:
            shift = max(0, s.cursor.y - lines + 1)
            s.scrolled += shift
            for i in range(shift):
                s.history.top.append(s.buffer[i])
            visible = [s.buffer[i + shift] for i in range(lines)]
            s.buffer.clear()
            s.buffer.update(enumerate(visible))
            s.cursor.y -= shift
            s.lines = lines
            s.set_margins()
        # Painting and text selection already respect columns. Do not call
        # Screen.resize here: it permanently drops cells beyond the right edge.
        logical_x = s.cursor.x if self.saved_column is None else self.saved_column
        self.saved_column = logical_x if logical_x >= cols else None
        s.columns = cols
        s.lines = lines
        s.cursor.x = min(logical_x, cols - 1)
        s.dirty.update(range(lines))
        self.sync_history()
        self.stop_drag()
        self.update()
        if self.proc:
            self.proc.change_terminal_size(cols, lines)
        self.selection = None

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#090f18"))
        s = self.screen
        lo, hi = sorted(self.selection) if self.selection else (-1, -1)
        first = self.bar.value()
        for y in range(s.lines):
            for x, cell in list(self.row_at(first + y).items()):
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
                if lo <= (first + y) * s.columns + x <= hi:
                    bg = "#315689"
                painter.fillRect(left, top, self.cw, self.ch, QColor(bg))
                painter.setPen(QColor(fg))
                painter.drawText(left, top + self.ch - 5, cell.data)
        if first == self.bar.maximum() and not s.cursor.hidden:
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

    def focusInEvent(self, event):
        super().focusInEvent(event)
        tabs = self.win.tabs
        for i in range(tabs.count()):
            if tabs.widget(i) is self:
                tabs.setCurrentIndex(i)
                break

    def execute(self, code):
        if self.proc and not self.history.active:
            self.offset = 0
            self.echo_timer.start(4000)
            self.send(self.history.begin(code))
            self.win.cards(True)

    def echo_timeout(self):
        if self.history.active and self.history.active.state == "pending":
            self.stream.feed(self.history.flush_pending())
            self.sync_history()
            self.history.stop()
            self.update()
            if self.win.tabs.currentWidget() is self:
                self.win.cards()
                self.win.notice(
                    tr(
                        "Bash-Startmarke fehlt · Erfassung beendet",
                        "Missing Bash marker · capture stopped",
                    )
                )

    def receive(self, data):
        self.saved_column = None
        active = self.history.active
        self.stream.feed(self.history.feed(data))
        self.sync_history()
        if not self.history.active or self.history.active.state != "pending":
            self.echo_timer.stop()
        cursor = self.screen.cursor
        line = "".join(
            self.screen.buffer[cursor.y][x].data
            for x in range(min(cursor.x, self.screen.columns))
        )
        block = self.history.active
        if not self.pasted and not (block and block.protected):
            self.locked = bool(
                re.search(
                    r"(?i)(password|passwort|passphrase|kennwort|verification code|bestätigungscode|einmalcode|authenticator|\bpin\b|\botp\b)[^:]{0,90}[:：]\s*$",
                    line,
                )
            )
        if self.win.tabs.currentWidget() is self:
            self.win.indicator(self)
        if active and self.win.tabs.currentWidget() is self:
            if not self.history.active:
                self.win.cards(True)
            elif not self.win.repaint_cards.isActive():
                self.win.repaint_cards.start(200)
        self.update()

    def sync_history(self):
        # Keep pyte at the live cursor. Only the view moves through history.
        s = self.screen
        top = len(s.history.top)
        old = self.bar.maximum()
        pos = self.bar.value()
        lost = max(0, old + s.scrolled - top)
        s.scrolled = 0
        if lost:
            shift = lost * s.columns
            self.start = max(0, self.start - shift)
            if self.selection:
                self.selection = (tuple(max(0, i - shift) for i in self.selection)
                                  if max(self.selection) >= shift else None)
        self.bar.setPageStep(s.lines)
        self.bar.setRange(0, top)
        follow = pos == old and self.drag_pos is None and not self.bar.isSliderDown()
        self.bar.setValue(top if follow else max(0, pos - lost))

    def row_at(self, index):
        history = self.screen.history.top
        return history[index] if index < len(history) else self.screen.buffer[index - len(history)]

    def point(self, pos):
        s = self.screen
        y = min(s.lines - 1, max(0, (pos.y() - 8) // self.ch))
        x = min(s.columns - 1, max(0, (pos.x() - 10) // self.cw))
        return (self.bar.value() + y) * s.columns + x

    def mousePressEvent(self, e):
        if e.button() == Qt.RightButton:
            self.paste()
        elif e.button() == Qt.LeftButton:
            self.drag_pos = e.position().toPoint()
            self.start = self.point(self.drag_pos)
            self.selection = None
            self.update()

    def mouseMoveEvent(self, e):
        if self.drag_pos is not None and e.buttons() & Qt.LeftButton:
            self.drag_pos = e.position().toPoint()
            self.selection = (self.start, self.point(self.drag_pos))
            if 0 <= self.drag_pos.y() < self.height():
                self.drag_timer.stop()
            elif not self.drag_timer.isActive():
                self.drag_timer.start()
            self.update()

    def drag_step(self):
        y = self.drag_pos.y()
        distance = -y if y < 0 else y - self.height() + 1
        speed = min(self.screen.lines, 1 + distance // self.ch)
        self.bar.setValue(self.bar.value() + (-speed if y < 0 else speed))
        self.selection = (self.start, self.point(self.drag_pos))
        self.update()

    def stop_drag(self):
        self.drag_timer.stop()
        self.drag_pos = None

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.stop_drag()

    def hideEvent(self, e):
        self.stop_drag()
        super().hideEvent(e)

    def wheelEvent(self, e):
        self.bar.wheelEvent(e)

    def send(self, data):
        if not data or not self.proc:
            return
        self.bar.setValue(self.bar.maximum())
        self.proc.stdin.write(data)
        self.selection = None
        self.update()

    def protect(self):
        self.locked = True
        if self.history.active:
            self.history.active.protected = True
        self.win.indicator(self)

    def paste(self, protected=False):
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
        if protected or self.locked:
            self.protect()
        self.send(data)
        self.stamp = datetime.now().strftime("%H:%M:%S")
        self.win.indicator(self)
        self.update()
        self.pasted = self.flashed = True
        self.flash.start(1100)
        self.win.notice("")

    def keyPressEvent(self, e):
        key, mod = e.key(), e.modifiers()
        if key in (K.Key_Control, K.Key_Shift, K.Key_Alt, K.Key_Meta, K.Key_AltGr):
            return
        if mod & CTRL and mod & SHIFT and key == K.Key_V:
            self.win.script(True)
            return
        if mod & CTRL and mod & Qt.AltModifier and key == K.Key_C:
            if self.history.items:
                self.win.copy_output(self.history.items[0])
            return
        if mod & CTRL and key == K.Key_C:
            if mod & SHIFT:
                if self.history.active and self.history.active.protected:
                    self.history.active.submitted = True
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
            lines = []
            for i in range(a // n, b // n + 1):
                row = self.row_at(i)
                left = a % n if i == a // n else 0
                right = b % n + 1 if i == b // n else n
                lines.append("".join(row[x].data for x in range(left, right)).rstrip())
            self.win.copy("\n".join(lines))
            return
        if mod & CTRL and (key == K.Key_V or (key == K.Key_P and mod & SHIFT)):
            self.paste(key == K.Key_P)
            return
        if self.locked:
            self.protect()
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
            if self.history.active and self.history.active.protected:
                self.history.active.submitted = True
            self.pasted = self.locked = False
            self.stamp = ""
            self.win.indicator(self)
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
        localize_question(box)
        return await self.dialog(box) == QMessageBox.Yes

    async def secret(self, key, question=None):
        box = QInputDialog(self)
        box.setCancelButtonText(tr("Abbrechen", "Cancel"))
        box.setWindowTitle("SSH · " + self.profile["user"] + "@" + self.profile["host"])
        box.setLabelText(
            tr("Schlüsselpassphrase (optional)", "Key passphrase (optional)")
            if key
            else tr("Passwort", "Password")
        )
        if question is not None:
            clean = "".join(c for c in question if c.isprintable() or c == "\n")
            box.setLabelText(tr("SSH-Server fragt", "SSH server prompt") + "\n" + clean)
            for label in box.findChildren(QLabel):
                label.setTextFormat(Qt.PlainText)
                label.setWordWrap(True)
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
            self.apply_size()
            self.proc = await conn.create_process(
                term_type="xterm-256color",
                term_size=(self.screen.columns, self.screen.lines),
                errors="replace",
                stderr=asyncssh.STDOUT,
            )
            self.conn = conn
            self.status = tr("Verbunden", "Connected")
            self.win.refresh()
            while data := await self.proc.stdout.read(8192):
                self.receive(data)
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
            self.history.stop()
            self.proc = self.conn = None
            self.pasted = self.locked = False
            self.stamp = ""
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
        self.setWindowTitle("Handlanger  •  0.7.1")
        self.resize(1210, 760)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        self.translated = []

        def local_button(german, english, fn):
            b = button(tr(german, english), fn)
            self.translated.append((b, german, english))
            return b

        self.updating = False
        self.tools_button = local_button("Extras", "Tools", self.tools_menu)
        title = QLabel("❯_  Handlanger")
        title.setObjectName("brand")
        row(
            layout,
            title,
            QLabel("0.7.1"),
            None,
            self.tools_button,
            local_button("KI-Profil", "AI profile", self.profile_dialog),
            local_button("Schlüssel", "Keys", self.keys),
            button("↑ Upload", lambda: self.transfer(True)),
            button("↓ Download", lambda: self.transfer(False)),
            button("?", self.show_tips),
            button("☼", self.theme),
            local_button("Einstellungen", "Settings", self.settings),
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
            local_button("Neu verbinden", "Reconnect", self.retry),
            local_button("Befehl / Skript …", "Command / script …", lambda: self.script(True)),
            button("▣  Screenshot", self.shot),
        )
        self.tabs = Sessions()
        self.tabs.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tabs.customContextMenuRequested.connect(self.tab_menu)
        self.repaint_cards = QTimer(self, singleShot=True)
        self.repaint_cards.timeout.connect(self.live_labels)
        self.labels = {}
        self.cardbox = QWidget()
        self.cardbox.setFixedHeight(110)
        self.cardlayout = QHBoxLayout(self.cardbox)
        self.cardlayout.setContentsMargins(0, 0, 0, 0)
        self.info.setMinimumWidth(60)
        self.info.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.tabs.setMovable(True)
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.tabBarDoubleClicked.connect(self.rename)
        self.tabs.currentChanged.connect(self.refresh)
        panel.addWidget(self.tabs)
        self.tools = QWidget()
        tools = QVBoxLayout(self.tools)
        tools.setContentsMargins(0, 0, 0, 0)
        self.counter = QLabel()
        self.finish = local_button(
            "Erfassung beenden", "Stop capture", self.end_capture
        )
        row(
            tools,
            self.counter,
            button("‹", lambda: self.page(1)),
            button("›", lambda: self.page(-1)),
            local_button("Leeren", "Clear", self.empty_cards),
            None,
            self.finish,
            local_button("Teilen", "Split", self.split_menu),
            local_button("Duplizieren", "Duplicate", self.duplicate),
        )
        panel.addWidget(self.tools)
        panel.addWidget(self.cardbox)
        panel.addWidget(self.tabs.panes, 1)
        self.welcome = QLabel(
            tr(
                "Neue Verbindung anlegen oder links einen Server auswählen.",
                "Add a connection or select a server on the left.",
            )
        )
        self.welcome.setAlignment(Qt.AlignCenter)
        panel.addWidget(self.welcome, 1)
        self.message = QLabel()
        self.docs = guide_link()
        self.job = self.job_tab = None
        self.progress = QLabel()
        self.progress.setTextFormat(Qt.PlainText)
        self.progress.setWordWrap(True)
        self.cancel = local_button("Abbrechen", "Cancel", self.cancel_job)
        self.cancel.hide()
        self.progress.hide()
        row(layout, self.progress, self.cancel)
        self.protection = QLabel()
        row(
            layout,
            self.docs,
            None,
            self.protection,
            self.message,
            local_button("Ablage leeren", "Clear clipboard", self.clear),
        )
        self.expiry = QTimer(self, singleShot=True)
        self.expiry.timeout.connect(self.clear)
        self.countdown = QTimer(self)
        self.countdown.timeout.connect(self.tick)
        self.owned = None
        QApplication.clipboard().dataChanged.connect(self.changed)
        self.build()
        self.refresh()
        self.style_ui()

    def show_tips(self, startup=False):
        if startup and not self.cfg.get("tips", True):
            return
        previous = self.cfg.get("tip_version")
        # A release can point at its featured tip. First use always starts at 1.
        featured = {}
        first = (
            featured.get("0.7.1", 0)
            if startup and previous and previous != "0.7.1"
            else 0
        )
        dialog = Tips(self, first)
        dialog.adjustSize()
        dialog.move(self.geometry().center() - dialog.rect().center())
        dialog.exec()
        self.cfg.update(tips=dialog.auto.isChecked(), tip_version="0.7.1")
        self.save()
        dialog.deleteLater()

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.cfg, indent=2), "utf8")
        tmp.replace(self.path)

    def theme(self):
        self.cfg["light"] = not self.cfg.get("light")
        self.save()
        self.style_ui()
        self.refresh()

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
        QDialog QPushButton:default {{background:#1858b6;color:white;border:1px solid #6aaaff}}
        QPushButton:hover {{color:{accent};border:1px solid {accent}}}
        QDialog QPushButton:focus, QMessageBox QPushButton:focus {{background:#1858b6;color:white;border:1px solid #91c6ff}}
        QTabBar::tab {{padding:9px 12px;margin-right:3px}}
        QTabBar::tab:selected {{color:white;background:#1858b6;border:1px solid #498ff4;font-weight:bold}}
        QFrame,QTabWidget::pane {{border:0}}
        Terminal {{font:12pt "{'Consolas' if os.name=='nt' else 'Monospace'}"}}
        """)

    def build(self):
        w = QWidget()
        box = QVBoxLayout(w)
        row(
            box, QLabel(tr("VERBINDUNGEN", "CONNECTIONS")), None, button("+", self.edit)
        )
        groups = {}
        for p in self.profiles:
            group = p.get("group") or tr("Allgemein", "General")
            if group not in groups:
                head = button("▾  " + group, lambda: None)
                head.setCheckable(True)
                body = QWidget()
                body_layout = QVBoxLayout(body)
                body_layout.setContentsMargins(0, 0, 0, 0)
                head.toggled.connect(body.setHidden)
                head.toggled.connect(
                    lambda checked, h=head, g=group: h.setText(
                        ("▸  " if checked else "▾  ") + g
                    )
                )
                box.addWidget(head)
                box.addWidget(body)
                groups[group] = body_layout
            b = button(
                p["name"] + "\n" + p["user"] + "@" + p["host"] + ":" + str(p["port"]),
                lambda p=p: self.open(p),
            )
            b.setObjectName("host")
            b.setStyleSheet("border-left:3px solid " + p.get("color", "#41b798"))
            pen = button("✎", lambda p=p: self.edit(p))
            pen.setFixedWidth(36)
            row(groups[group], b, pen)
        box.addWidget(button(tr("+ Neue Verbindung", "+ New connection"), self.edit))
        box.addStretch()
        self.side.setWidget(w)

    def form(self, title):
        d = QDialog(self)
        d.setWindowTitle(title)
        d.setMinimumWidth(440)
        form = QFormLayout(d)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Cancel).setText(tr("Abbrechen", "Cancel"))
        buttons.accepted.connect(d.accept)
        buttons.rejected.connect(d.reject)
        return d, form, buttons

    def tools_menu(self):
        menu = QMenu(self)
        for label, fn in [
            (tr("Übertragungsverlauf", "Transfer history"), self.transfer_history),
            (tr("Autorisierte SSH-Schlüssel", "Authorized SSH keys"), self.server_keys),
            (tr("Profile exportieren", "Export profiles"), self.export_profiles),
            (tr("Profile importieren", "Import profiles"), self.import_profiles),
            (tr("Auf Updates prüfen", "Check for updates"), self.check_update),
        ]:
            menu.addAction(label, fn)
        menu.exec(self.tools_button.mapToGlobal(self.tools_button.rect().bottomLeft()))
        menu.deleteLater()

    def check_update(self):
        if self.updating:
            return
        self.updating = True
        self.notice(tr("Prüfe GitHub …", "Checking GitHub …"))

        async def run():
            try:
                version = await asyncio.to_thread(ops.github_version)
                newer = ops.version_tuple(version) > ops.version_tuple(VERSION)
                msg = (
                    tr("Neuere Version auf GitHub", "Newer version on GitHub")
                    if newer
                    else tr("Keine neuere Version gefunden", "No newer version found")
                )
                box = QMessageBox(
                    QMessageBox.Information, "Handlanger", msg, QMessageBox.Ok, self
                )
                box.setTextFormat(Qt.PlainText)
                box.setInformativeText(
                    tr("Lokal", "Local")
                    + " "
                    + VERSION
                    + "   |   GitHub (main) "
                    + version
                )
                layout = box.layout()
                link = QLabel(
                    '<a href="https://github.com/Kirchmeister/Handlanger/actions">https://github.com/Kirchmeister/Handlanger/actions</a>'
                )
                link.setOpenExternalLinks(True)
                layout.addWidget(link, layout.rowCount(), 0, 1, layout.columnCount())
                box.setAttribute(Qt.WA_DeleteOnClose)
                box.open()
            except Exception as exc:
                self.warning(exc)
            finally:
                self.notice("")
                self.updating = False

        self.update_task = asyncio.ensure_future(run())

    def export_profiles(self):
        if not self.profiles:
            self.notice(tr("Keine Profile", "No profiles"))
            return
        if not ask(
            self,
            tr(
                "Profile als JSON exportieren? Enthält Namen, Gruppen, Farben, Hosts, Ports und Benutzernamen im Klartext. Bitte privat aufbewahren.",
                "Export profiles to JSON? Contains names, groups, colors, hosts, ports and usernames in plain text. Keep private.",
            ),
        ):
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Export", "Handlanger-profiles.json", "JSON (*.json)"
        )
        if not path:
            return
        try:
            data = ops.export_profiles(self.profiles)
            with Path(path).open("x", encoding="utf-8") as out:
                out.write(data)
            self.notice(tr("Profile exportiert", "Profiles exported"))
        except FileExistsError:
            self.warning(
                tr("Bitte einen freien Dateinamen wählen.", "Choose a new filename.")
            )
        except Exception as exc:
            self.warning(exc)

    def import_profiles(self):
        path, _ = QFileDialog.getOpenFileName(self, "Import", "", "JSON (*.json)")
        if not path:
            return
        try:
            with Path(path).open("rb") as src:
                data = src.read(2097153)
            if len(data) > 2097152:
                raise ValueError("JSON > 2 MiB")
            items = ops.import_profiles(data, self.profiles)
            if not items:
                raise ValueError(tr("Keine Profile", "No profiles"))
            d, f, b = self.form(tr("Profile hinzufügen?", "Add profiles?"))
            text = QPlainTextEdit()
            text.setReadOnly(True)
            text.setPlainText(
                "\n".join(
                    f"{p['name']}   {p['user']}@{p['host']}:{p['port']}" for p in items
                )
            )
            f.addRow(
                QLabel(
                    tr(
                        "Ziele prüfen. Schlüssel müssen neu zugeordnet werden.",
                        "Check destinations. Assign keys again after import.",
                    )
                )
            )
            f.addRow(text)
            f.addRow(b)
            safe_default(b)
            d.resize(660, 410)
            accepted = d.exec()
            d.deleteLater()
            if accepted:
                old = len(self.profiles)
                self.profiles.extend(items)
                try:
                    self.save()
                except Exception:
                    del self.profiles[old:]
                    raise
                self.build()
                self.notice(
                    tr("Profile importiert", "Profiles imported") + f" · {len(items)}"
                )
        except Exception as exc:
            self.warning(exc)

    def transfer_history(self):
        d, f, b = self.form(tr("Lokale Übertragungen", "Local transfers"))
        d.resize(880, 490)
        table = QTableWidget(0, 5)
        table.setHorizontalHeaderLabels(
            [
                tr("Zeit", "Time"),
                tr("Richtung", "Direction"),
                tr("Lokale Datei", "Local file"),
                "Status",
                "SHA-256",
            ]
        )
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.verticalHeader().hide()
        table.setSelectionBehavior(QTableWidget.SelectRows)
        statuses = {
            "done": tr("Fertig", "Done"),
            "cancel": tr("Abgebrochen", "Cancelled"),
            "error": tr("Fehler", "Error"),
            "verified": tr("Identisch", "Matched"),
            "off": tr("Aus", "Off"),
            "failed": tr("Abweichung", "Mismatch"),
            "unknown": "—",
        }
        for i, item in enumerate(self.cfg.get("transfers", [])):
            table.insertRow(i)
            for j, val in enumerate(
                [
                    item["time"],
                    item["direction"],
                    item["file"],
                    statuses[item["result"]],
                    statuses[item["check"]],
                ]
            ):
                cell = QTableWidgetItem(val)
                table.setItem(i, j, cell)
        table.resizeColumnsToContents()
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        f.addRow(table)
        keep = QCheckBox(
            tr(
                "Bis zu 100 Übertragungen lokal speichern (inklusive Dateiname)",
                "Save up to 100 transfers locally including filenames",
            )
        )
        keep.setChecked(self.cfg.get("remember", True))
        f.addRow(keep)

        def clear():
            if ask(d, tr("Verlauf sofort leeren?", "Clear history now?")):
                self.cfg["transfers"] = []
                self.save()
                table.setRowCount(0)

        f.addRow(button(tr("Verlauf leeren", "Clear history"), clear), b)
        if d.exec():
            self.cfg["remember"] = keep.isChecked()
            self.save()
        d.deleteLater()

    def record_transfer(self, entry, result, error=None):
        token, name, checked = entry
        check = (
            "off"
            if not checked
            else (
                "verified"
                if result == "done"
                else "failed" if isinstance(error, ops.Mismatch) else "unknown"
            )
        )
        if self.cfg.get("remember", True):
            rows = self.cfg.setdefault("transfers", [])
            rows.insert(
                0,
                dict(
                    time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    direction=token.title(),
                    file=Path(name).name,
                    result=result,
                    check=check,
                ),
            )
            del rows[100:]
            try:
                self.save()
            except OSError as exc:
                self.warning(exc)
        self.countdown.stop()
        if result == "cancel":
            self.notice(token.title() + tr(" abgebrochen", " cancelled"))
        elif result == "error":
            self.notice(token.title() + tr(" fehlgeschlagen", " failed"))

    def server_keys(self):
        t = self.tabs.currentWidget()

        async def manage(sftp):
            path, original = await ops.key_file(sftp)
            entries = ops.key_rows(original)
            if not entries:
                return tr("Keine lesbaren Schlüssel gefunden", "No readable keys found")
            host = t.profile["user"] + "@" + connection_key(t.profile)
            d = QDialog(self)
            d.setWindowTitle(tr("Autorisierte SSH-Schlüssel", "Authorized SSH keys"))
            d.resize(940, 420)
            layout = QVBoxLayout(d)
            label = QLabel()
            label.setTextFormat(Qt.PlainText)
            label.setText(host + "\n" + path)
            layout.addWidget(label)
            table = QTableWidget(len(entries), 3)
            table.setHorizontalHeaderLabels(
                [
                    tr("Zeile", "Line"),
                    tr("Kommentar", "Comment"),
                    tr("Fingerabdruck", "Fingerprint"),
                ]
            )
            table.setSelectionBehavior(QTableWidget.SelectRows)
            table.setSelectionMode(QTableWidget.SingleSelection)
            table.setEditTriggers(QTableWidget.NoEditTriggers)
            table.verticalHeader().hide()
            for i, (idx, fp, comment) in enumerate(entries):
                for j, v in enumerate([str(idx + 1), comment[:256] or "—", fp]):
                    table.setItem(i, j, QTableWidgetItem(v))
            table.resizeColumnsToContents()
            table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
            layout.addWidget(table)
            layout.addWidget(
                QLabel(
                    tr(
                        "Nur erkannte Einträge. Vor dem Entfernen einen zweiten Zugang testen.",
                        "Recognized entries only. Test alternate access before removal.",
                    )
                )
            )
            close = button(tr("Schließen", "Close"), d.reject)
            close.setFocusPolicy(Qt.StrongFocus)
            close.setDefault(True)
            delete = button(
                tr("Ausgewählten Schlüssel entfernen …", "Remove selected key …"),
                d.accept,
            )
            delete.setFocusPolicy(Qt.StrongFocus)
            delete.setAutoDefault(True)
            delete.setEnabled(False)
            table.itemSelectionChanged.connect(
                lambda: delete.setEnabled(bool(table.selectedItems()))
            )
            row(layout, delete, None, close)
            if not await t.dialog(d) or not table.selectedItems():
                return
            entry = entries[table.currentRow()]
            index, fp, comment = entry
            question = tr(
                "Diesen Zugang wirklich entfernen? Die Anmeldung mit diesem Schlüssel kann danach scheitern.",
                "Remove this access? Future logins with this key may fail.",
            )
            if len(entries) == 1:
                question += tr(
                    "\nLetzter erkannter Schlüssel!", "\nLast recognized key!"
                )
            if not await t.trust(
                f"{question}\n\n{host}\n{path}\n#{index+1}  {comment[:256]}\n{fp}"
            ):
                return tr("Entfernen abgebrochen", "Removal cancelled")
            self.cancel.setEnabled(False)
            await ops.remove_key(sftp, path, original, entry)
            return tr("Schlüsseleintrag entfernt", "Key entry removed")

        self.start_job(t, manage)

    def profile_dialog(self):
        d, f, b = self.form(
            tr("KI-Profil · Text zum Kopieren", "AI profile · Copy instructions")
        )
        d.resize(720, 520)
        preview = QPlainTextEdit()
        preview.setReadOnly(True)
        paths = QCheckBox(
            tr(
                "Lokale Ordnerpfade einfügen (kann Benutzernamen zeigen)",
                "Include local folder paths (may reveal username)",
            )
        )

        compact = QCheckBox(tr("Kompaktversion", "Compact version"))

        def show_text():
            preview.setPlainText(
                profile_text(self.cfg, paths.isChecked(), compact.isChecked())
            )

        compact.toggled.connect(show_text)

        paths.toggled.connect(show_text)
        show_text()
        f.addRow(
            QLabel(
                tr(
                    "Nur Vorschau. Du entscheidest, wo du den Text einfügst.",
                    "Preview only. You choose where to paste the text.",
                )
            )
        )
        f.addRow(preview)
        f.addRow(paths)
        f.addRow(compact)
        b.button(QDialogButtonBox.Ok).setText(
            tr("Profiltext kopieren", "Copy profile text")
        )
        f.addRow(b)
        if d.exec():
            self.copy(preview.toPlainText())
        d.deleteLater()

    def settings(self):
        d, f, b = self.form(tr("Einstellungen", "Settings"))
        d.resize(min(820, int(self.screen().availableGeometry().width() * 0.92)), 330)
        lang = QComboBox()
        lang.setMaximumWidth(195)
        lang.addItems(["System", "Deutsch", "English"])
        lang.setCurrentIndex(self.cfg.get("lang", 0))
        f.addRow(tr("Sprache", "Language"), lang)
        seconds = QSpinBox()
        seconds.setMaximumWidth(120)
        seconds.setRange(0, 3600)
        seconds.setValue(self.cfg.get("seconds", 10))
        f.addRow(
            tr(
                "Ablage leeren · Sekunden (0 = aus)",
                "Clear clipboard · seconds (0 = off)",
            ),
            seconds,
        )
        verify = QCheckBox(
            tr("Übertragungen mit SHA-256 prüfen", "Verify transfers with SHA-256")
        )
        verify.setChecked(self.cfg.get("verify", False))
        f.addRow(verify)
        f.addRow(
            QLabel(
                tr(
                    "Bei Uploads liest Handlanger die Datei dafür einmal vom Server zurück.",
                    "For uploads Handlanger reads the file back once from the server.",
                )
            )
        )
        folders = {}
        for name in ("upload", "download"):
            field = QLineEdit(QDir.toNativeSeparators(self.cfg.get(name, "")))
            field.setReadOnly(True)
            field.setToolTip(field.text())
            field.textChanged.connect(field.setToolTip)
            field.setCursorPosition(0)
            folders[name] = field

            def choose(field=field):
                path = QFileDialog.getExistingDirectory(
                    d, tr("Ordner wählen", "Choose folder"), field.text()
                )
                if path:
                    field.setText(QDir.toNativeSeparators(path))

            line = QHBoxLayout()
            line.addWidget(field)
            line.addWidget(button("…", choose))

            def explore(field=field):
                path = field.text()
                try:
                    ops.local_path(path, ".handlanger-check")
                    if not QDesktopServices.openUrl(QUrl.fromLocalFile(path)):
                        raise ValueError(
                            tr("Ordner nicht geöffnet", "Cannot open folder")
                        )
                except Exception as exc:
                    self.warning(exc)

            line.addWidget(button(tr("Öffnen", "Open"), explore))
            line.addWidget(button("×", field.clear))
            f.addRow("@" + name.upper(), line)
        f.addRow(b)
        if d.exec():
            self.cfg.update({k: v.text() for k, v in folders.items()})
            self.cfg.update(
                lang=lang.currentIndex(),
                seconds=seconds.value(),
                verify=verify.isChecked(),
            )
            self.save()
            self.apply_language(lang.currentIndex())
        d.deleteLater()

    def apply_language(self, index):
        global de
        chosen = QLocale.system().name().startswith("de") if index == 0 else index == 1
        if chosen == de:
            return
        de = chosen
        for widget, german, english in self.translated:
            widget.setText(tr(german, english))
        for i in range(self.tabs.count()):
            t = self.tabs.widget(i)
            for pair in (
                ("Verbunden", "Connected"),
                ("Getrennt", "Disconnected"),
                ("Verbinde …", "Connecting …"),
            ):
                if t.status in pair:
                    t.status = tr(*pair)
                    break
        self.welcome.setText(
            tr(
                "Neue Verbindung anlegen oder links einen Server auswählen.",
                "Add a connection or select a server on the left.",
            )
        )
        self.message.clear()
        if self.expiry.isActive():
            self.copy_label = self.copy_label.split()[0] + tr(" kopiert", " copied")
        update_link(self.docs)
        self.build()
        self.refresh()

    def edit(self, p=None, clone=False):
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

        group = QLineEdit((p or {}).get("group", ""))
        f.addRow(tr("Gruppe", "Group"), group)
        color = button((p or {}).get("color", "#41b798"), lambda: None)

        def select_color():
            c = QColorDialog.getColor(QColor(color.text()), d)
            if c.isValid():
                color.setText(c.name())
                color.setStyleSheet("border-left:12px solid " + c.name())

        color.clicked.connect(select_color)
        f.addRow(tr("Farbe", "Color"), color)
        if clone:
            fields["name"].setText(fields["name"].text() + tr(" Kopie", " copy"))
            p = None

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

            def duplicate_profile():
                d.reject()
                self.edit(p, True)

            f.addRow(
                button(tr("Profil duplizieren", "Duplicate profile"), duplicate_profile)
            )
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
                values.update(group=group.text().strip(), color=color.text())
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
        self.indicator(t)
        self.tabs.setVisible(bool(t))
        self.welcome.setVisible(not t)
        self.info.setText(
            f"{t.status}  ·  {t.profile['user']}@{t.profile['host']}  ·  {self.tabs.count()}/10"
            if t
            else ""
        )
        self.tools.setVisible(bool(t))
        self.tabs.arrange()
        self.cards()
        for i in range(self.tabs.count()):
            session = self.tabs.widget(i)
            if session:
                active = session is t
                self.tabs.setTabTextColor(
                    i,
                    QColor(
                        "#ffffff"
                        if active
                        else ("#203043" if self.cfg.get("light") else "#e0eaf6")
                    ),
                )
                name = self.tabs.tabText(i)
                address = session.profile["user"] + "@" + session.profile["host"]
                session.header.setToolTip(name + " · " + address)
                label = (
                    (tr("AKTIV", "ACTIVE") + "   ·   " if active else "")
                    + name
                    + "    "
                    + address
                )
                session.header.setText(label.replace("&", "&&"))
                session.header.setVisible(len(self.tabs.views) > 1)
                session.header.setStyleSheet(
                    "text-align:left;padding:3px 8px;border:0;border-radius:0;color:white;font-weight:bold;background:"
                    + ("#1858b6" if active else "#29394d")
                )
                session.frame.setStyleSheet(
                    "QFrame#sessionFrame {background:"
                    + ("#428afb" if active else "#29394d")
                    + ";border:0}"
                )
                color = (
                    "#4ad49e"
                    if session.proc
                    else (
                        "#f0b660"
                        if session.status == tr("Verbinde …", "Connecting …")
                        else "#98a7b5"
                    )
                )
                icon = QPixmap(42, 22)
                icon.fill(Qt.transparent)
                painter = QPainter(icon)
                painter.setRenderHint(QPainter.Antialiasing)
                painter.setPen(Qt.NoPen)
                tint = QColor(session.tint)
                painter.setBrush(tint)
                painter.drawRoundedRect(0, 0, 26, 22, 5, 5)
                painter.setPen(
                    QColor(
                        "#091321"
                        if tint.lightnessF() > 0.55 or tint.green() > 155
                        else "white"
                    )
                )
                font = QFont()
                font.setBold(True)
                font.setPixelSize(13)
                painter.setFont(font)
                painter.drawText(
                    QRect(0, 0, 26, 22), Qt.AlignCenter, str(session.number)
                )
                painter.setPen(QColor("#263749"))
                painter.setBrush(QColor(color))
                painter.drawEllipse(31, 6, 10, 10)
                painter.end()
                self.tabs.setTabIcon(i, QIcon(icon))
                session.header.setIcon(QIcon(icon))
                self.tabs.setTabToolTip(
                    i, self.tabs.tabText(i) + " · " + session.status
                )
        if t and not QApplication.activeModalWidget():
            t.setFocus()

    def retry(self):
        t = self.tabs.currentWidget()
        if t and t.task.done():
            t.status = tr("Verbinde …", "Connecting …")
            self.refresh()
            t.task = asyncio.ensure_future(t.run())

    def rename(self, i):
        if i >= 0:
            dlg = QInputDialog(self)
            dlg.setWindowTitle("Tab")
            dlg.setLabelText("Name")
            dlg.setCancelButtonText(tr("Abbrechen", "Cancel"))
            dlg.setTextValue(self.tabs.tabText(i))
            ok = dlg.exec()
            s = dlg.textValue()
            dlg.deleteLater()
            if ok and s.strip():
                self.tabs.setTabText(i, s.strip())
                self.tabs.setTabToolTip(i, s.strip())
                self.refresh()

    def indicator(self, t):
        if t is self.tabs.currentWidget():
            label = tr("🔒 Geschützt", "🔒 Protected") if t and t.locked else ""
            if t and t.stamp:
                label = (
                    (
                        tr("🔒 Passwort eingefügt um ", "🔒 Password pasted at ")
                        if t.locked
                        else tr("Eingefügt um ", "Pasted at ")
                    )
                    + t.stamp
                    + tr(" · Enter ausstehend", " · Enter pending")
                )
            self.protection.setText(label)

    def warning(self, exc):
        box = QMessageBox(
            QMessageBox.Warning,
            "Handlanger",
            str(exc) or type(exc).__name__,
            QMessageBox.Ok,
            self,
        )
        box.setTextFormat(Qt.PlainText)
        box.setAttribute(Qt.WA_DeleteOnClose)
        box.open()

    def cancel_job(self):
        if self.job:
            self.cancel.setEnabled(False)
            self.job.cancel()

    def start_job(self, t, action, entry=None):
        if self.job or not t or not t.conn:
            self.warning(
                tr("SFTP belegt oder nicht verbunden", "SFTP busy or disconnected")
            )
            return
        conn = t.conn
        self.job_tab = t
        self.progress.setText("SFTP · " + t.profile["host"])
        self.progress.show()
        self.cancel.setEnabled(True)
        self.cancel.show()

        async def run():
            async with conn.start_sftp_client() as sftp:
                return await action(sftp)

        def finish(task):
            self.job = self.job_tab = None
            self.progress.hide()
            self.cancel.hide()
            if entry:
                result = (
                    "cancel"
                    if task.cancelled()
                    else (
                        "error"
                        if task.exception()
                        else "done" if task.result() else "cancel"
                    )
                )
                self.record_transfer(
                    entry, result, None if task.cancelled() else task.exception()
                )
                if result == "cancel":
                    return
            if task.cancelled():
                self.notice(tr("Abgebrochen", "Cancelled"))
            elif task.exception():
                self.warning(task.exception())
            elif task.result():
                self.notice(task.result())

        self.job = asyncio.ensure_future(run())
        self.job.add_done_callback(finish)

    def transfer(self, upload, name="", remote=""):
        t = self.tabs.currentWidget()
        if not t or not t.conn:
            self.warning(tr("Zuerst verbinden", "Connect first"))
            return
        token = "upload" if upload else "download"
        folder = self.cfg.get(token)
        if not folder:
            self.settings()
            folder = self.cfg.get(token)
            if not folder:
                return
        d, f, b = self.form("SFTP · " + token.title())
        local = QLineEdit(name)
        server = QLineEdit(remote or ("@HOME/" if upload else ""))
        server.setPlaceholderText("@HOME/example.txt")
        root = QLineEdit(QDir.toNativeSeparators(folder))
        root.setReadOnly(True)
        f.addRow("@" + token.upper(), root)
        line = QHBoxLayout()
        line.addWidget(local)
        if upload:

            def choose():
                try:
                    ops.local_path(folder, ".handlanger-check")
                    select = QInputDialog(d)
                    select.setCancelButtonText(tr("Abbrechen", "Cancel"))
                    select.setWindowTitle("Upload")
                    names = sorted(
                        p.name
                        for p in Path(folder).iterdir()
                        if not p.is_symlink() and p.is_file()
                    )
                    if not names:
                        raise ValueError(tr("Keine Dateien", "No files"))
                    select.setComboBoxItems(names)
                    if select.exec():
                        local.setText(select.textValue())
                except Exception as exc:
                    self.warning(exc)

            line.addWidget(button("…", choose))
        else:
            local.setPlaceholderText(
                tr("Leer = Name vom Server", "Empty = server filename")
            )
        f.addRow(tr("Lokale Datei", "Local file"), line)
        f.addRow(tr("Serverpfad", "Server path"), server)
        verify = QCheckBox(tr("SHA-256 prüfen", "Verify SHA-256"))
        verify.setChecked(self.cfg.get("verify", False))
        f.addRow(verify)
        if upload:
            f.addRow(
                QLabel(
                    tr(
                        "Die Prüfung liest die Datei einmal vom Server zurück.",
                        "Verification reads the file back once from the server.",
                    )
                )
            )
        f.addRow(b)
        safe_default(b)
        if not d.exec():
            self.record_transfer(
                (
                    token,
                    local.text() or server.text().split("/")[-1],
                    verify.isChecked(),
                ),
                "cancel",
            )
            d.deleteLater()
            return
        d.deleteLater()
        checked = verify.isChecked()
        value = server.text()
        filename = local.text() or ("" if upload else value.split("/")[-1])

        async def perform(sftp):
            path = ops.local_path(folder, filename)
            target = ops.remote_path(value, await sftp.realpath("."), upload, filename)
            src, dst = (str(path), target) if upload else (target, str(path))
            if not await t.trust(
                f"{token.title()} · {t.profile['user']}@{connection_key(t.profile)}\n\n{src}\n→ {dst}"
            ):
                return

            async def overwrite(dest):
                return await t.trust(
                    tr("Vorhandene Datei ersetzen?", "Overwrite existing file?")
                    + "\n"
                    + dest
                )

            def progress(done, total):
                self.progress.setText(
                    f"{token.title()} · {t.profile['host']} · {done:,} / {total:,} Bytes"
                )

            def checking(done, total):
                self.progress.setText(f"SHA-256 · {done:,} / {total:,} Bytes")

            if await ops.transfer(
                sftp,
                upload,
                folder,
                filename,
                target,
                overwrite,
                progress,
                checked,
                checking,
            ):
                if checked:
                    return (
                        "✅ "
                        + token.title()
                        + tr(" · SHA-256 stimmt überein", " · SHA-256 matched")
                    )
                return token.title() + tr(" abgeschlossen", " complete")

        self.start_job(t, perform, (token, filename, checked))

    def keys(self):
        folder = Path.home() / ".ssh"
        t = self.tabs.currentWidget()
        d, f, b = self.form(tr("SSH-Schlüssel", "SSH keys"))
        combo = QComboBox()
        details = QPlainTextEdit()
        details.setReadOnly(True)
        details.setMinimumWidth(530)

        def update():
            path = combo.currentData()
            if not path:
                details.clear()
                return
            profiles = [
                p["name"]
                for p in self.profiles
                if p.get("key") and Path(p["key"]) == path
            ]
            try:
                fp = ops.public(path).get_fingerprint()
            except Exception:
                fp = tr("Keine lesbare .pub-Datei", "No readable .pub file")
            details.setPlainText(
                f"{path}\n{fp}\n"
                + tr("Profile", "Profiles")
                + " · "
                + (", ".join(profiles) or "—")
            )

        combo.currentIndexChanged.connect(update)

        def refresh(selected=None):
            combo.clear()
            paths = {Path(p["key"]) for p in self.profiles if p.get("key")}
            paths.update(p.with_suffix("") for p in folder.glob("*.pub"))
            for path in sorted(paths):
                combo.addItem(path.name, path)
                if selected == path:
                    combo.setCurrentIndex(combo.count() - 1)

        def create():
            dlg, form, buttons = self.form("Ed25519")
            name = QLineEdit(ops.available_name(folder))
            a, b = QLineEdit(), QLineEdit()
            for field in (a, b):
                field.setEchoMode(QLineEdit.Password)
            form.addRow("Name", name)
            form.addRow(tr("Passphrase (empfohlen)", "Passphrase (recommended)"), a)
            form.addRow(tr("Wiederholen", "Repeat"), b)
            form.addRow(buttons)
            try:
                if not dlg.exec():
                    return
                if a.text() != b.text():
                    raise ValueError(
                        tr("Passphrasen stimmen nicht überein", "Passphrase mismatch")
                    )
                if not a.text() and not ask(
                    dlg, tr("Ohne Passphrase speichern?", "Save without passphrase?")
                ):
                    return
                refresh(ops.generate(folder, name.text(), a.text()))
            except FileExistsError:
                self.warning(
                    tr(
                        "Ein SSH-Schlüssel mit diesem Namen existiert bereits. Bitte wähle einen anderen Namen. Der vorhandene Schlüssel bleibt unverändert.",
                        "An SSH key with this name already exists. Choose another name. The existing key is unchanged.",
                    )
                )
            except Exception as exc:
                self.warning(exc)
            finally:
                a.clear()
                b.clear()
                dlg.deleteLater()

        def use(test):
            path = combo.currentData()
            if not path or not t or not t.conn:
                self.warning(
                    tr("Verbindung und Schlüssel wählen", "Select a connection and key")
                )
                return
            if test:
                if not path.is_file():
                    self.warning(tr("Privater Schlüssel fehlt", "Private key missing"))
                    return
                d.accept()
                self.open(
                    dict(
                        t.profile,
                        key=str(path),
                        test_key=True,
                        name="Test · " + t.profile["name"],
                    )
                )
                return
            try:
                key = ops.public(path)
            except Exception as exc:
                self.warning(exc)
                return

            async def install(sftp):
                if not await t.trust(
                    tr("Öffentlichen Schlüssel hinzufügen?", "Add public key?")
                    + "\n"
                    + path.name
                    + f"\n{t.profile['user']}@{connection_key(t.profile)}\n~/.ssh/authorized_keys\n{key.get_fingerprint()}"
                ):
                    return
                self.cancel.setEnabled(False)
                if await ops.install_public(sftp, key, path.name):
                    return tr("Schlüssel hinzugefügt", "Key added")
                return tr("Schlüssel bereits vorhanden", "Key already present")

            d.accept()
            self.start_job(t, install)

        f.addRow(combo, button(tr("Erzeugen", "Generate"), create))
        f.addRow(details)
        if t:
            host = QLineEdit(t.profile["user"] + "@" + connection_key(t.profile))
            host.setReadOnly(True)
            f.addRow("SSH", host)
        f.addRow(
            button(
                tr("Öffentlichen Schlüssel übertragen", "Install public key"),
                lambda: use(False),
            ),
            button(tr("Test im neuen Tab", "Test in new tab"), lambda: use(True)),
        )
        if t:

            def manage():
                d.accept()
                self.server_keys()

            f.addRow(
                button(tr("Autorisierte SSH-Schlüssel", "Authorized SSH keys"), manage)
            )
        f.addRow(button(tr("Schließen", "Close"), d.reject))
        refresh()
        d.exec()
        d.deleteLater()

    def script(self, prefill=False):
        t = self.tabs.currentWidget()
        if not t or not t.proc:
            return
        active = t.history.active
        if active:
            question = tr(
                "Erfassung noch aktiv. Erfassung beenden und einen neuen Befehl vorbereiten? Der Prozess auf dem Server läuft weiter.",
                "Capture is active. Stop capture and prepare another command? The remote process will keep running.",
            )
            if t.locked:
                question += tr(
                    "\n\nPassworteingabe aktiv. Das Befehlsfenster bleibt bis zum Ende der Eingabe gesperrt.",
                    "\n\nPassword input active. The command editor stays locked until input ends.",
                )
            if not ask(self, question):
                return
            if t is not self.tabs.currentWidget() or not t.proc:
                return
            if t.history.active is active:
                self.end_capture()
        if t.locked:
            self.warning(
                tr(
                    "Passworteingabe aktiv. Schließe die Eingabe zuerst ab. Nutze Strg+Umschalt+P nur für eine verdeckte Eingabe.",
                    "Password input active. Finish the prompt first. Use Ctrl+Shift+P only for hidden input.",
                )
            )
            return
        d, f, b = self.form(
            tr("Befehle prüfen und ausführen", "Review and execute commands")
        )
        text = QPlainTextEdit()
        text.setMinimumSize(570, 320)
        if prefill:
            text.setPlainText(QApplication.clipboard().text())
        track = QCheckBox(tr("Bash · als Block erfassen", "Bash · capture as block"))
        track.setChecked(True)
        f.addRow(track)
        f.addRow(
            QLabel(
                tr(
                    "Nur am Shell-Prompt verwenden. Keine Passwörter!",
                    "Use only at a shell prompt. No passwords!",
                )
            )
        )
        f.addRow(text)
        f.addRow(b)
        execute = b.button(QDialogButtonBox.Ok)
        execute.setText(tr("Ausführen", "Execute"))
        execute.setDefault(True)
        execute.setFocus()
        accepted = d.exec()
        d.deleteLater()
        if accepted and text.toPlainText().strip():
            code = text.toPlainText()
            if any(
                ord(c) < 32
                and c not in ("\n\t" if track.isChecked() else "\n")
                or 127 <= ord(c) <= 159
                for c in code
            ):
                self.notice(
                    tr("Steuerzeichen abgelehnt", "Control characters rejected")
                )
                return
            if t.locked:
                self.warning(
                    tr(
                        "Passwortabfrage erkannt. Befehl nicht gesendet.",
                        "Password prompt detected. Command not sent.",
                    )
                )
                return
            if not t.proc or t is not self.tabs.currentWidget():
                return
            try:
                action = ops.parse_action(code)
            except ValueError as exc:
                self.warning(exc)
                return
            if action:
                self.transfer(*action)
            elif track.isChecked():
                t.execute(code)
            else:
                t.send(code.rstrip("\n") + "\r")
        t.setFocus()

    def tab_menu(self, pos):
        i = self.tabs.tabAt(pos)
        if i < 0:
            return
        self.tabs.setCurrentIndex(i)
        menu = QMenu(self)
        menu.addAction(tr("Umbenennen", "Rename"), lambda: self.rename(i))
        menu.addAction(tr("Duplizieren", "Duplicate"), self.duplicate)
        menu.addAction(tr("Schließen", "Close"), lambda: self.close_tab(i))
        menu.exec(self.tabs.mapToGlobal(pos))

    def duplicate(self):
        t = self.tabs.currentWidget()
        if t:
            self.open(t.profile)

    def split_menu(self):
        menu = QMenu(self)
        menu.addAction(
            tr("Einzelansicht", "Single pane"), lambda: self.split(0, Qt.Horizontal)
        )
        for count in range(2, min(4, self.tabs.count()) + 1):
            for orientation, label in [
                (Qt.Horizontal, tr("nebeneinander", "side by side")),
                (Qt.Vertical, tr("übereinander", "stacked")),
            ]:
                menu.addAction(
                    f"{count} {label}", lambda n=count, o=orientation: self.split(n, o)
                )
        if self.tabs.count() == 1:
            menu.addAction(
                tr("Zweite Sitzung öffnen", "Open second session"), self.duplicate
            )
        menu.exec(self.cursor().pos())

    def split(self, count, orientation):
        self.tabs.mode = count
        self.tabs.panes.setOrientation(orientation)
        self.tabs.views = []
        self.refresh()

    def end_capture(self):
        t = self.tabs.currentWidget()
        t.stream.feed(t.history.flush_pending())
        t.history.stop()
        t.sync_history()
        t.update()
        self.cards()

    def empty_cards(self):
        self.tabs.currentWidget().history.clear()
        self.cards()

    def page(self, step):
        self.tabs.currentWidget().offset += step
        self.cards()

    def copy_output(self, item):
        if item.output is not None and item.output:
            self.copy(item.text())
        else:
            self.notice(tr("Keine Ausgabe", "No output"))

    def remove_field(self, t, item, field):
        t.history.drop(item, field)
        self.cards()

    def live_labels(self):
        for item, (label, btn) in self.labels.items():
            if item.state == "live":
                label.setText(
                    label.text().split("    ")[0]
                    + "    "
                    + tr("● Läuft", "● Running")
                    + (" · …" if item.clipped else "")
                )
                if btn and item.output is not None:
                    btn.setText(
                        tr("⧉  Ausgabe", "⧉  Output") + f"  ·  {len(item.output):,}"
                    )

    def cards(self, flash=False):
        self.labels.clear()
        self.repaint_cards.stop()
        t = self.tabs.currentWidget()
        layout = self.cardlayout
        while layout.count():
            w = layout.takeAt(0).widget()
            if w:
                w.hide()
                w.deleteLater()
        self.cardbox.setVisible(bool(t and t.history.items))
        if not t:
            return
        history = t.history
        self.finish.setVisible(bool(history.active))
        n = len(history.items)
        t.offset = max(0, min(max(0, n - 3), t.offset))
        self.counter.setText(tr("Verlauf", "History") + f"  {n}/10")
        for index, item in reversed(
            list(enumerate(history.items))[t.offset : t.offset + 3]
        ):
            frame = QFrame()
            frame.setObjectName("card")
            frame.setMinimumWidth(90)
            frame.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            v = QVBoxLayout(frame)
            v.setContentsMargins(6, 3, 6, 3)
            v.setSpacing(2)
            state = {
                "pending": tr("Start …", "Starting …"),
                "live": tr("● Läuft", "● Running"),
                "stopped": tr("Erfassung beendet", "Capture stopped"),
                "0": tr("✓ Fertig", "✓ Done"),
            }.get(item.state, "Exit " + item.state)
            if item.clipped:
                state += tr(" · gekürzt", " · truncated")
            title = QLabel(f"  #{n-index}    " + state)
            colors = (
                ("#06734b", "#175abb", "#a45106", "#be2036")
                if self.cfg.get("light")
                else ("#58e2ad", "#73baff", "#ffb65c", "#ff8590")
            )
            color = colors[
                {"0": 0, "pending": 1, "live": 1, "stopped": 2}.get(item.state, 3)
            ]
            title.setStyleSheet(f"color:{color};font-weight:bold;font-size:12px")
            v.addWidget(title)
            self.labels[item] = (title, None)
            for field in ("command", "output"):
                data = getattr(item, field)
                if data is None:
                    continue
                if field == "command":
                    action = lambda item=item: (
                        self.copy(item.command) if item.command else None
                    )
                else:
                    caption = tr("⧉  Ausgabe", "⧉  Output") + f"  ·  {len(data):,}"
                    action = lambda item=item: self.copy_output(item)
                b = (
                    CommandButton(data, action)
                    if field == "command"
                    else button(caption, action)
                )
                if field == "output":
                    self.labels[item] = (title, b)
                b.setMinimumWidth(32)
                b.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
                b.setStyleSheet(
                    "text-align:left;padding:5px;font-family:monospace;font-size:12px"
                )
                if field == "output":
                    b.setToolTip(tr("Kopieren", "Copy"))
                delete = button(
                    "×",
                    lambda item=item, field=field: self.remove_field(t, item, field),
                )
                delete.setFixedSize(26, 26)
                delete.setStyleSheet("padding:0")
                row(v, b, delete)
            neutral = "QFrame#card {border:1px solid #485b71;border-radius:8px}"
            frame.setStyleSheet(neutral)
            if flash and index == 0:
                frame.setStyleSheet(neutral.replace("#485b71", "#62acff"))
                timer = QTimer(frame, singleShot=True)
                timer.timeout.connect(lambda f=frame: f.setStyleSheet(neutral))
                timer.start(1400)
            layout.addWidget(frame, 1)

    def notice(self, msg):
        self.message.setText(msg)

    def shot(self):
        t = self.tabs.currentWidget()
        if t:
            self.copy(t.grab().toImage())

    def tick(self):
        if not self.expiry.isActive():
            self.countdown.stop()
            return
        self.notice(self.copy_label + f" · {(self.expiry.remainingTime()+999)//1000} s")

    def changed(self):
        if (
            self.owned is not None
            and QApplication.clipboard().mimeData() is not self.owned
        ):
            self.expiry.stop()
            self.notice("")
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
        self.copy_label = ("Screenshot" if not isinstance(value, str) else "Text") + tr(
            " kopiert", " copied"
        )
        if sec:
            self.countdown.start(250)
        self.notice(
            ("Screenshot" if not isinstance(value, str) else "Text")
            + tr(" kopiert", " copied")
            + (f" · {sec} s" if sec else "")
        )

    def clear(self):
        self.expiry.stop()
        self.countdown.stop()
        self.notice(tr("Ablage unverändert", "Clipboard unchanged"))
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
        if self.job_tab is t:
            self.notice(tr("Zuerst Übertragung beenden", "Finish transfer first"))
            return
        if not t.task.done() and not ask(
            self, tr("Sitzung schließen?", "Close session?")
        ):
            return
        t.task.cancel()
        self.tabs.removeTab(i)
        self.refresh()
        t.task.add_done_callback(lambda future: t.frame.deleteLater())

    def closeEvent(self, event):
        if self.job:
            self.notice(tr("Zuerst Übertragung beenden", "Finish transfer first"))
            event.ignore()
            return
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
        if self.updating:
            self.update_task.cancel()
        for task in tasks:
            task.cancel()
        if self.expiry.isActive():
            self.clear()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("Handlanger")
    app.setWindowIcon(QIcon(str(Path(__file__).with_name("Handlanger.ico"))))
    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)
    path = (
        Path(QStandardPaths.writableLocation(QStandardPaths.AppConfigLocation))
        / "settings.json"
    )
    smoke = sys.argv[1:] == ["--startup-test"]
    if smoke:
        from tempfile import TemporaryDirectory

        sandbox = TemporaryDirectory()
        path = Path(sandbox.name) / "settings.json"
    win = Window(path)
    win.show()
    if smoke:

        def check_startup():
            if win.isVisible() and not win.grab().isNull() and not win.windowIcon().pixmap(32).isNull():
                Path("startup.ok").touch(exist_ok=False)
            win.close()

        QTimer.singleShot(500, check_startup)
    else:
        QTimer.singleShot(100, lambda: win.show_tips(True))
    with loop:
        loop.run_forever()

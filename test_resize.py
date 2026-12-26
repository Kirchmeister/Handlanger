import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from pathlib import Path
from tempfile import TemporaryDirectory
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
import handlanger as h

app = QApplication([])
with TemporaryDirectory() as tmp:
    w = h.Window(Path(tmp) / "config.json")
    w.resize(1450, 780)
    w.show()
    terms = []
    for i in range(2):
        t = h.Terminal(w, dict(name=str(i), user="demo", host="localhost"))
        terms.append(t)
        w.tabs.addTab(t, str(i))
    line = "Linux pi-hole 6.18.50+rpt-rpi-v7 #1 End of line"
    prompt = "pi-hole@pi-hole:~ $ "

    def settle():
        # Qt posts layout events before Handlanger debounces PTY size changes.
        for _ in range(100):
            QTest.qWait(20)
            if all(
                t.isVisible()
                and not t.resize_timer.isActive()
                and t.screen.columns == max(2, (t.width() - 20 - t.bar.width()) // t.cw)
                for t in terms
            ):
                return
        raise AssertionError([(t.width(), t.cw, t.screen.columns) for t in terms])

    def full_width():
        # Give each terminal the full available width before writing or
        # comparing the complete line. Splitter weights aren't pixel sizes.
        w.split(2, Qt.Vertical)
        settle()
        for t in terms:
            assert t.screen.columns >= len(line), (t.screen.columns, t.cw, t.width())

    def check_restored():
        full_width()
        for t in terms:
            assert t.screen.display[0].rstrip() == line
            assert t.screen.display[1].startswith(prompt)
            assert (t.screen.cursor.x, t.screen.cursor.y) == (len(prompt), 1)

    w.tabs.panes.setMinimumWidth(max(t.cw for t in terms) * (len(line) + 2) + 32)
    full_width()
    for t in terms:
        t.receive(line + "\r\n" + prompt)
        assert t.screen.display[0].rstrip() == line
    w.split(2, Qt.Horizontal)
    settle()
    for index, narrow in enumerate(terms):
        sizes = [10000, 10000]
        sizes[index] = 1
        w.tabs.panes.setSizes(sizes)
        settle()
        cols = narrow.screen.columns
        print("Pane", index, "narrowed to", cols, "columns")
        assert 0 < cols < len(line)
        assert narrow.screen.display[0] == line[:cols]
    check_restored()
    w.split(0, Qt.Horizontal)
    for i in range(8):
        w.tabs.setCurrentIndex(i % 2)
        app.processEvents()
    check_restored()
    print("Both sessions retained output and cursor position")
    a, b = terms
    assert a.number != b.number and a.tint != b.tint
    w.tabs.moveTab(0, 1)
    for direction in (Qt.Horizontal, Qt.Vertical):
        w.split(2, direction)
        QTest.qWait(150)
        for t in (b, a):
            QTest.mouseClick(t.header, Qt.LeftButton)
            app.processEvents()
            assert w.tabs.currentWidget() is t
            assert t.header.text().startswith(h.tr("AKTIV", "ACTIVE"))
            assert t.hasFocus()
            other = b if t is a else a
            assert not other.header.text().startswith(h.tr("AKTIV", "ACTIVE"))
            assert t.grab().height() < t.frame.grab().height()
            QTest.mouseClick(other, Qt.LeftButton)
            assert w.tabs.currentWidget() is other
        w.theme()
    assert a.number == 1 and b.number == 2
    print("Pane and header focus, stable IDs, themes and capture bounds passed")

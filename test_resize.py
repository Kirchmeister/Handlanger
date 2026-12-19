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
    w.split(2, Qt.Horizontal)
    QTest.qWait(200)
    line = "Linux pi-hole 6.18.50+rpt-rpi-v7 #1 End of line"
    prompt = "pi-hole@pi-hole:~ $ "
    for t in terms:
        t.receive(line + "\r\n" + prompt)
    for sizes in ([160, 1000], [1000, 160], [600, 600]):
        w.tabs.panes.setSizes(sizes)
        QTest.qWait(200)
    for t in terms:
        print(t.screen.columns, repr(t.screen.display[0].rstrip()))
        assert t.screen.display[0].rstrip() == line
        assert t.screen.cursor.x == len(prompt)
    w.split(0, Qt.Horizontal)
    for i in range(8):
        w.tabs.setCurrentIndex(i % 2)
        app.processEvents()
    w.split(2, Qt.Horizontal)
    QTest.qWait(200)
    for t in terms:
        assert t.screen.display[0].rstrip() == line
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

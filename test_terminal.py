import os
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from pathlib import Path
from tempfile import TemporaryDirectory
from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPlainTextEdit, QDialogButtonBox
import handlanger as h

app = QApplication([])
with TemporaryDirectory() as tmp:
    w = h.Window(Path(tmp) / "config.json")
    w.show()
    t = h.Terminal(w, dict(name="test", user="demo", host="localhost"))
    w.tabs.addTab(t, "test")
    QTest.qWait(250)
    t.proc = object()
    t.send = lambda data: None
    t.history.begin("sudo example")
    marker = t.history.prefix
    t.receive(marker + "B\x1f[sudo] Passwort für test: ")
    for i in range(2):
        assert t.locked
        QTest.keyClicks(t, "dummy")
        t.receive("du")
        QTest.keyClick(t, Qt.Key_Return)
        t.receive("mmy\r")
        t.receive("\n" + ("Password: " if i == 0 else "done\r\n"))
    t.receive(marker + "0\x1f$ ")
    block = t.history.items[0]
    assert block.state == "0" and block.text().endswith("done\n")
    assert "dummy" not in block.text() and "dummy" not in "".join(t.screen.display)
    assert not t.locked
    calls = []
    t.execute = calls.append
    app.clipboard().setText("echo example")
    def confirm():
        d = app.activeModalWidget()
        focus = d.focusWidget()
        if (focus is d.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok)
                and d.findChild(QPlainTextEdit).toPlainText() == "echo example"):
            QTest.keyClick(focus, Qt.Key_Return)
        else:
            d.reject()
    QTimer.singleShot(100, confirm)
    next(btn for btn, de, en in w.translated if de == "Befehl / Skript …").click()
    assert calls == ["echo example"]
    t.receive("".join(f"row-{i}\r\n" for i in range(2200)))
    bar = t.bar
    assert bar.maximum() == 2000 and bar.value() == bar.maximum()
    from PySide6.QtGui import QWheelEvent
    wheel = QWheelEvent(QPoint(15, 15), QPoint(15, 15), QPoint(), QPoint(0, 120),
                        Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False)
    app.sendEvent(t, wheel)
    assert bar.value() < bar.maximum()
    bar.setValue(500)
    row = t.row_at(500)
    t.receive("next\r\n")
    assert t.row_at(bar.value()) is row
    QTest.mousePress(t, Qt.LeftButton, pos=QPoint(10, 10))
    for distance in (1, 100):
        QTest.mouseMove(t, QPoint(10, -distance))
        before = bar.value()
        t.drag_step()
        assert before - bar.value() == 1 + distance // t.ch
    QTest.mouseRelease(t, Qt.LeftButton, pos=QPoint(10, -100))
    assert not t.drag_timer.isActive()
    QTest.keyClick(t, Qt.Key_C, Qt.ControlModifier)
    assert app.clipboard().text().count("\n") == 2 + 100 // t.ch
    QTest.mousePress(t, Qt.LeftButton, pos=QPoint(10, 10))
    QTest.mouseMove(t, QPoint(10, t.height() + 30))
    before = bar.value()
    QTest.qWait(120)
    QTest.mouseRelease(t, Qt.LeftButton)
    assert bar.value() > before and not t.drag_timer.isActive()
    t.proc = None
    w.hide()
    w.deleteLater()
    app.sendPostedEvents(None, h.QEvent.DeferredDelete)
    app.processEvents()
    print("Protected retries, clipboard dialog, scrollback and drag selection passed")
    app.clipboard().clear()

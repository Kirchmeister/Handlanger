import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from pathlib import Path
from tempfile import TemporaryDirectory
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
import handlanger as h
from blocks import History

app = QApplication([])
with TemporaryDirectory() as tmp:
    w = h.Window(Path(tmp) / "config.json")
    w.show()
    for lang in (True, False):
        h.de = lang
        widget = h.Tips(w)
        assert len(widget.tips) == 13
        for i in range(26):
            assert widget.page == i and widget.body.text()
            if i == 1:
                assert " + V" in widget.body.text()
                widget.back.click()
                assert widget.page == 0
                widget.next.click()
            widget.next.click()
        assert widget.result() == 1

    def close_tip():
        box = app.activeModalWidget()
        box.auto.setChecked(False)
        box.close()

    QTimer.singleShot(50, close_tip)
    w.show_tips(True)
    assert not h.json.loads(w.path.read_text())["tips"]
    w.show_tips(True)
    b = h.CommandButton("echo '<example> & text' " * 10, lambda: None)
    b.resize(130, 30)
    b.show()
    app.processEvents()
    short = b.text()
    b.resize(550, 30)
    app.processEvents()
    assert len(b.text()) > len(short) and "<example>" in b.command
    hst = History()
    code = "echo one\n    echo two"
    echo = hst.begin(code)
    data = (
        "notice\r\n"
        + echo
        + "\n\x1b[?2004l\r"
        + hst.prefix
        + "B\x1f"
        + "one\r\ntwo\r\n"
        + hst.prefix
        + "0\x1fprompt"
    )
    shown = "".join(hst.feed(c) for c in data)
    assert (
        shown == "notice\r\n\x1b[?2004lecho one\r\n    echo two\r\none\r\ntwo\r\nprompt"
    ), repr(shown)
    assert hst.items[0].text() == "one\ntwo\n"
    print(
        "Tip pages, preferences, button width, escaped preview and fragmented Bash echo passed"
    )
    from PySide6.QtTest import QTest
    from PySide6.QtCore import Qt

    t = h.Terminal(w, dict(name="Pi", user="demo", host="pi"))
    w.tabs.addTab(t, "Pi")
    w.refresh()
    command = "echo '<example> & text'\n    echo ok"
    t.history.begin(command)
    w.cards()
    QTest.qWait(120)
    btn = w.cardbox.findChild(h.CommandButton)
    QTest.mouseMove(btn, btn.rect().center())
    QTest.qWait(500)
    assert btn.popup and btn.popup.isVisible()
    assert btn.popup.toPlainText() == command
    QTest.mouseMove(w.docs)
    QTest.qWait(50)
    assert btn.popup is None
    for i, link, title in [
        (1, "USER-GUIDE-de.md", "Einstellungen"),
        (2, "USER-GUIDE.md", "Settings"),
    ]:
        w.apply_language(i)
        app.processEvents()
        assert w.tabs.currentWidget() is t and t.history.active.command == command
        assert link in w.docs.text() and any(
            title == widget.text() for widget, _, _ in w.translated
        )
    print("Hover, language change and localized guide passed")

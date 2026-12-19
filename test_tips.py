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
        assert len(widget.tips) == 12
        for i in range(24):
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
    assert len(b.text()) > len(short) and "&lt;example&gt;" in b.toolTip()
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

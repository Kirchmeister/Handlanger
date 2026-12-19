import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from pathlib import Path
from tempfile import TemporaryDirectory
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer, QEvent
import handlanger as h
from blocks import History

app = QApplication([])
with TemporaryDirectory() as tmp:
    w = h.Window(Path(tmp) / "config.json")
    w.show()
    for lang in (True, False):
        h.de = lang
        cfg = dict(
            upload="C:/private/Upload",
            download="C:/private/Download",
            pins={"secret": "hidden"},
        )
        assert "private/" not in h.profile_text(cfg)
        assert "hidden" not in h.profile_text(cfg, True)
        assert "@DOWNLOAD = " + h.QDir.toNativeSeparators(
            cfg["download"]
        ) in h.profile_text(cfg, True)
        compact = h.profile_text(cfg, False, True)
        assert (
            len(compact) < len(h.profile_text(cfg))
            and h.VERSION in compact
            and "AI-INSTRUCTIONS.md" in compact
        )
        assert "private" not in compact.split("@DOWNLOAD/file")[-1]

        def preview():
            dialog = app.activeModalWidget()
            dialog.findChild(h.QCheckBox).setChecked(True)
            dialog.accept()

        w.cfg.update(cfg)
        QTimer.singleShot(60, preview)
        w.profile_dialog()
        assert app.clipboard().text() == h.profile_text(cfg, True)
        w.clear()
        labels = []

        def question():
            box = app.activeModalWidget()
            labels.append(box.defaultButton().text())
            from PySide6.QtTest import QTest

            QTest.keyClick(box, h.K.Key_Left)
            labels.append(box.defaultButton().text())
            QTest.keyClick(box, h.K.Key_Right)
            QTest.keyClick(box, h.K.Key_Return)

        QTimer.singleShot(60, question)
        assert not h.ask(w, "Test?")
        assert labels == [h.tr("Nein", "No"), h.tr("Ja", "Yes")]
        d, f, b = w.form("Test")
        assert b.button(h.QDialogButtonBox.Cancel).text() == h.tr("Abbrechen", "Cancel")
        d.deleteLater()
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

    def save_options():
        dialog = app.activeModalWidget()
        dialog.findChild(h.QCheckBox).setChecked(True)
        dialog.accept()

    for _ in range(3):
        QTimer.singleShot(60, save_options)
        w.settings()
    assert h.json.loads(w.path.read_text())["verify"]
    h.QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    assert not any(
        d.windowTitle() in ("Settings", "Einstellungen")
        for d in w.findChildren(h.QDialog)
    )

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

    t.proc = object()
    orig = h.ask
    warnings = []
    w.warning = warnings.append
    h.ask = lambda *_: False
    active = t.history.active
    assert active
    w.script(True)
    assert t.history.active is active
    h.ask = lambda *_: True

    def cancel_editor():
        box = app.activeModalWidget()
        box.reject()

    QTimer.singleShot(60, cancel_editor)
    w.script(True)
    assert active.state == "stopped" and not t.history.active
    t.history.begin("example")
    active = t.history.active
    t.locked = True
    w.script(True)
    assert not t.history.active and warnings and active.state == "stopped"
    t.locked = False
    h.ask = orig
    w.record_transfer(("upload", "example", True), "cancel")
    assert w.cfg["transfers"][0]["result"] == "cancel" and "Upload" in w.message.text()
    QTimer.singleShot(60, lambda: app.activeModalWidget().reject())
    w.transfer_history()
    t.proc = None
    print("Capture question, password guard, compact profile and history passed")

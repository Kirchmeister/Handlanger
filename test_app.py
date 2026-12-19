import asyncio
import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from pathlib import Path
import tempfile
import asyncssh
from PySide6.QtWidgets import QApplication, QInputDialog
from PySide6.QtCore import Qt, QPoint
from PySide6.QtTest import QTest
from qasync import QEventLoop
import handlanger as h


class Server(asyncssh.SSHServer):
    def password_auth_supported(self):
        return True

    def validate_password(self, user, password):
        return user == "pi" and password == "test-only"


async def shell(process):
    process.stdout.write("Ready $ ")
    while True:
        try:
            line = await process.stdin.readline()
        except asyncssh.TerminalSizeChanged:
            continue
        if not line:
            return
        process.stdout.write("received: " + line)


async def test():
    with tempfile.TemporaryDirectory() as tmp:
        key = asyncssh.generate_private_key("ssh-ed25519")
        path = Path(tmp) / "id_ed25519"
        key.write_private_key(path, "openssh", passphrase="test-only")

        class KeyServer(Server):
            def public_key_auth_supported(self):
                return True

            def validate_public_key(self, user, public):
                return user == "keyuser" and public == key.convert_to_public()

        listener = await asyncssh.create_server(
            KeyServer,
            "127.0.0.1",
            0,
            server_host_keys=[asyncssh.generate_private_key("ssh-ed25519")],
            process_factory=shell,
            sftp_factory=lambda chan: asyncssh.SFTPServer(chan, chroot=tmp),
        )
        w = h.Window(Path(tmp) / "config.json")
        p = dict(
            name="Local", user="pi", host="127.0.0.1", port=listener.get_port(), key=""
        )
        w.profiles.append(p)
        w.build()
        h.ask = lambda *_: True

        async def answer(term, box):
            if isinstance(box, QInputDialog):
                box.setTextValue("test-only")
                return 1
            if box.icon() == h.QMessageBox.Question:
                return h.QMessageBox.Yes
            raise RuntimeError(box.text())

        real_dialog = h.Terminal.dialog
        h.Terminal.dialog = answer
        w.show()
        w.open(p)
        t = w.tabs.currentWidget()
        await asyncio.sleep(0.6)
        if t.task.done():
            await t.task
        assert "Ready" in "".join(t.screen.display)
        QTest.keyClicks(t, "hello")
        QTest.keyClick(t, Qt.Key_Return)
        await asyncio.sleep(0.3)
        assert "received: hello" in "".join(t.screen.display)
        assert "test-only" not in w.path.read_text()
        start = QPoint(11, 10)
        end = QPoint(11 + 4 * t.cw, 10)
        QTest.mousePress(t, Qt.LeftButton, pos=start)
        QTest.mouseMove(t, end)
        QTest.mouseRelease(t, Qt.LeftButton, pos=end)
        assert t.selection
        writes = []
        send = t.send

        def record(data):
            writes.append(data)
            send(data)

        t.send = record
        QTest.keyClick(t, Qt.Key_C, Qt.ControlModifier)
        assert not writes, writes
        assert QApplication.clipboard().text() == "Ready"
        t.selection = None
        QTest.keyClick(t, Qt.Key_C, Qt.ControlModifier)
        assert not writes
        t.send = writes.append
        QTest.keyClick(t, Qt.Key_C, Qt.ControlModifier | Qt.ShiftModifier)
        assert writes == [chr(3)], writes
        t.history.begin("example")
        marker = t.history.prefix
        t.receive(marker + "B\x1f\r\n[sudo] password for pi: ")
        assert t.locked
        QApplication.clipboard().setText("dummy-secret")
        QTest.keyClick(t, Qt.Key_V, Qt.ControlModifier)
        assert t.stamp and "🔒" in w.protection.text()
        h.ask = lambda *_: False
        QTest.keyClick(t, Qt.Key_V, Qt.ControlModifier)
        assert writes.count("dummy-secret") == 1
        h.ask = lambda *_: True
        QTest.keyClick(t, Qt.Key_Return)
        assert not t.stamp
        t.receive("dummy-secret" + marker + "0\x1f\r\nReady $ ")
        assert "dummy-secret" not in t.history.items[0].text()
        t.history.clear()
        QTest.keyClick(t, Qt.Key_P, Qt.ControlModifier | Qt.ShiftModifier)
        assert t.locked and writes[-1] == "dummy-secret"
        QTest.keyClick(t, Qt.Key_Return)
        assert not t.locked
        print(
            "Protected input, paste timestamp, duplicate prompt and block suppression passed"
        )
        folder = Path(tmp) / "transfer"
        folder.mkdir()
        (folder / "sample").write_bytes(b"demo")
        w.cfg.update(upload=str(folder), download=str(folder))
        for args in [(True, "sample", "@HOME/"), (False, "received", "@HOME/sample")]:
            h.QTimer.singleShot(60, lambda: app.activeModalWidget().accept())
            started = asyncio.get_running_loop().create_future()

            def launch():
                w.transfer(*args)
                started.set_result(True)

            h.QTimer.singleShot(0, launch)
            await asyncio.wait_for(started, 5)
            assert w.job
            await w.job
            await asyncio.sleep(0.05)
            assert w.job is None
        assert (folder / "received").read_bytes() == b"demo"
        assert [x["direction"] for x in w.cfg["transfers"]] == ["Download", "Upload"]
        assert all(x["result"] == "done" for x in w.cfg["transfers"])
        w.cfg["remember"] = False
        w.record_transfer(("upload", "ignored", False), "cancel")
        assert len(w.cfg["transfers"]) == 2
        auth = Path(tmp) / ".ssh" / "authorized_keys"
        auth.parent.mkdir()
        original = key.export_public_key()
        auth.write_bytes(original)

        async def server_answer(term, box):
            if isinstance(box, h.QMessageBox):
                return h.QMessageBox.No
            table = box.findChild(h.QTableWidget)
            assert (
                table.rowCount() == 1
                and table.item(0, 2).text() == key.get_fingerprint()
            )

            def select():
                table.selectRow(0)
                box.accept()

            h.QTimer.singleShot(50, select)
            return await real_dialog(term, box)

        h.Terminal.dialog = server_answer
        w.server_keys()
        await asyncio.wait_for(w.job, 10)
        await asyncio.sleep(0.1)
        assert auth.read_bytes() == original and w.job is None
        h.Terminal.dialog = answer
        print("SFTP GUI, history and declined remote key removal passed")
        t.send = send
        w.shot()
        assert QApplication.clipboard().image().width() >= t.width()
        w.clear()
        w.copy("a")
        QApplication.clipboard().setText("b")
        w.clear()
        assert QApplication.clipboard().text() == "b"
        w.copy("c")
        w.clear()
        assert not QApplication.clipboard().text()
        w.cfg["pins"][h.connection_key(p)] = "wrong"
        try:
            await h.verified(p, w.cfg["pins"], None, None, None)
        except ValueError as exc:
            assert "SHA256" in str(exc)
        else:
            raise AssertionError
        w.cfg["pins"].clear()
        w.open(dict(p, user="keyuser", key=str(path), test_key=True))
        second = w.tabs.currentWidget()
        for _ in range(100):
            if second.task.done() or "Ready" in "".join(second.screen.display):
                break
            await asyncio.sleep(0.05)
        if second.task.done():
            await second.task
        assert "Ready" in "".join(second.screen.display)
        assert not t.task.done()
        print("Encrypted Ed25519 login in second tab passed")
        w.split(2, Qt.Horizontal)
        await asyncio.sleep(0.1)
        assert t.isVisible() and second.isVisible()
        w.activateWindow()
        t.setFocus()
        await asyncio.sleep(0.1)
        assert w.tabs.currentWidget() is t
        t.history.begin("example")
        marker = t.history.prefix
        t.receive(marker + "B\x1fQuestion?")
        original = (t.proc, second.proc)
        for lang in (1, 2):
            w.apply_language(lang)
            await asyncio.sleep(0.1)
            assert (t.proc, second.proc) == original and all(original)
            assert t.history.active and not t.task.done() and not second.task.done()
        print("Language switch with two SSH processes and live history passed")
        w.cards()
        w.copy_output(t.history.active)
        assert QApplication.clipboard().text() == "Question?"
        t.receive("answer" + marker + "0\x1f")
        assert t.history.items[0].text() == "Question?answer"
        assert not second.history.items
        for session in (t, second):
            session.send("language-check\r")
        await asyncio.sleep(0.2)
        for session in (t, second):
            assert "received: language-check" in "".join(session.screen.display)
        w.split(2, Qt.Vertical)
        await asyncio.sleep(0.1)
        assert t.isVisible() and second.isVisible()
        w.tabs.setCurrentIndex(1)
        assert not w.cardbox.isVisible()
        w.split(0, Qt.Horizontal)
        assert not t.isVisible()
        w.close_tab(1)
        w.close_tab(0)
        w.clear()
        w.close()
        await asyncio.sleep(0.1)
        listener.close()
        await listener.wait_closed()
        print("SSH, host key rejection, clipboard, screenshot and teardown passed")


if __name__ == "__main__":
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    with QEventLoop(app) as loop:
        asyncio.set_event_loop(loop)
        loop.run_until_complete(test())

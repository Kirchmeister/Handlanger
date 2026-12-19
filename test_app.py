import asyncio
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
    async for line in process.stdin:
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
        w.open(dict(p, user="keyuser", key=str(path)))
        second = w.tabs.currentWidget()
        for _ in range(100):
            if second.task.done() or "Ready" in "".join(second.screen.display):
                break
            await asyncio.sleep(.05)
        if second.task.done():
            await second.task
        assert "Ready" in "".join(second.screen.display)
        assert not t.task.done()
        print("Encrypted Ed25519 login in second tab passed")
        w.close_tab(1)
        w.close_tab(0)
        await asyncio.sleep(0.1)
        listener.close()
        await listener.wait_closed()
        print("SSH, host key rejection, clipboard, screenshot and teardown passed")


if __name__ == "__main__":
    app = QApplication([])
    with QEventLoop(app) as loop:
        asyncio.set_event_loop(loop)
        loop.run_until_complete(test())

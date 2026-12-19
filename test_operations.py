"""Loopback SFTP only. No user keys or external servers."""

import asyncio
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import asyncssh
import operations as ops


class Local(asyncssh.SSHServer):
    def begin_auth(self, user):
        return False


async def check(root):
    remote = root / "server"
    remote.mkdir()
    key = ops.generate(root / "keys", "example", "temporary")
    pub = ops.public(key)
    base = ops.available_name(root / "keys")
    (root / "keys" / base).touch()
    (root / "keys" / (base + "_2.pub")).touch()
    assert ops.available_name(root / "keys") == base + "_3"
    assert asyncssh.read_private_key(key, "temporary").convert_to_public() == pub
    try:
        ops.generate(root / "keys", "example", "")
        assert False
    except FileExistsError:
        pass
    assert ops.parse_action('@upload "@UPLOAD/a b" @HOME/') == (True, "a b", "@HOME/")
    assert ops.parse_action("@download /file @DOWNLOAD/out") == (False, "out", "/file")
    assert ops.remote_path("@HOME/", "/home/pi", True, "a") == "/home/pi/a"
    assert ops.remote_path("@TEMP/x", "/home/pi", False, "x") == "/tmp/x"
    assert ops.parse_action("echo @upload") is None
    for bad in ["../bad", "..\\bad", "/bad", "C:ads", "con.txt", "bad.", "x\n"]:
        try:
            ops.local_path(root, bad)
            assert False, bad
        except ValueError:
            pass
    data = os.urandom(180000)
    (root / "in").write_bytes(data)
    if os.name != "nt":
        (root / "link").symlink_to(root / "in")
        try:
            ops.local_path(root, "link")
            assert False
        except ValueError:
            pass
    host = asyncssh.generate_private_key("ssh-ed25519")
    async with asyncssh.listen(
        "127.0.0.1",
        0,
        server_factory=Local,
        server_host_keys=[host],
        sftp_factory=lambda chan: asyncssh.SFTPServer(chan, chroot=str(remote)),
    ) as listener:
        async with asyncssh.connect(
            "127.0.0.1",
            listener.get_port(),
            config=None,
            client_keys=None,
            agent_path=None,
            known_hosts=([host.convert_to_public()], [], []),
        ) as conn:
            async with conn.start_sftp_client() as sftp:

                async def no(dest):
                    return False

                async def yes(dest):
                    return True

                def cancel(*args):
                    raise asyncio.CancelledError

                def progress(done, total):
                    assert 0 < done <= total

                assert await ops.transfer(sftp, True, root, "in", "/file", no, progress)
                assert await ops.transfer(
                    sftp, False, root, "out", "/file", no, progress
                )
                assert (root / "out").read_bytes() == data
                for up in (True, False):
                    name = "in" if up else "out"
                    args = (sftp, up, root, name, "/file")
                    assert not await ops.transfer(*args, no, progress)
                    try:
                        await ops.transfer(*args, yes, cancel)
                        assert False
                    except asyncio.CancelledError:
                        pass
                    assert not list((remote if up else root).glob(".handlanger-*"))
                    assert (
                        (remote / "file").read_bytes()
                        == (root / "out").read_bytes()
                        == data
                    )
                    checks = []
                    assert await ops.transfer(
                        *args,
                        yes,
                        progress,
                        True,
                        lambda done, total: checks.append(done)
                    )
                    assert checks[0] == 0 and checks[-1] == len(data)

                    def corrupt(done, total):
                        if not done:
                            stage = next((remote if up else root).glob(".handlanger-*"))
                            stage.write_bytes(b"!" * total)

                    try:
                        await ops.transfer(*args, yes, progress, True, corrupt)
                        assert False
                    except IOError as exc:
                        assert "SHA-256" in str(exc)
                    assert (
                        (remote / "file").read_bytes()
                        == (root / "out").read_bytes()
                        == data
                    )
                    assert not list((remote if up else root).glob(".handlanger-*"))
                assert await ops.install_public(sftp, pub, "test_2026")
                auth = remote / ".ssh" / "authorized_keys"
                assert asyncssh.import_public_key(auth.read_bytes()) == pub
                assert auth.read_bytes().endswith(b" Handlanger-test_2026\n")
                auth.write_bytes(b"# keep me")
                assert await ops.install_public(sftp, pub, "test_2026")
                assert not await ops.install_public(sftp, pub, "test_2026")
                assert auth.read_bytes().startswith(b"# keep me\nssh-ed25519 ")
                assert len(auth.read_bytes().splitlines()) == 2
    print(
        "SFTP round trip, overwrite, cancellation, path checks and Ed25519 installation passed"
    )


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        asyncio.run(check(Path(tmp)))

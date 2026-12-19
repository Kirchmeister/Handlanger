"""User-initiated file and key operations. Never execute server output."""

import os
import hashlib
import asyncio
import re
import secrets
import shlex
import stat
from contextlib import suppress
from pathlib import Path, PureWindowsPath
import asyncssh


class Mismatch(IOError):
    pass


CHUNK = 65536
PRIVATE = asyncssh.SFTPAttrs(permissions=0o600)


def file_name(value):
    if (
        not value
        or value in (".", "..")
        or value != value.strip()
        or value.endswith(".")
        or not value.isprintable()
        or re.search(r'[<>:"/\\|?*]', value)
        or PureWindowsPath(value).is_reserved()
    ):
        raise ValueError("Invalid file name / Ungültiger Dateiname")
    return value


def local_path(folder, name):
    root = Path(folder)
    if (
        not root.is_absolute()
        or not root.is_dir()
        or ".." in root.parts
        or str(root).startswith(("\\\\", "//"))
    ):
        raise ValueError("Select a local folder / Lokalen Ordner wählen")
    path = root / file_name(name)
    for part in [*reversed(root.parents), root, path]:
        try:
            info = part.lstat()
        except FileNotFoundError:
            if part == path:
                break
            raise
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("Link blocked / Verknüpfung blockiert")
        if part == path and (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1):
            raise ValueError("Single regular files only / Nur reguläre Einzeldateien")
    return path


def available_name(folder):
    base = "handlanger_ed25519"
    n = 1
    while True:
        name = base if n == 1 else f"{base}_{n}"
        if not any(
            os.path.lexists(folder / (name + suffix)) for suffix in ("", ".pub")
        ):
            return name
        n += 1


def generate(folder, name, passphrase):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", name):
        raise ValueError("Name: A-Z, a-z, 0-9, _ -")
    file_name(name)
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = local_path(folder, name)
    pub = local_path(folder, name + ".pub")
    if path.exists() or pub.exists():
        raise FileExistsError(name)
    key = asyncssh.generate_private_key("ssh-ed25519", comment=name)
    private = key.export_private_key("openssh", passphrase=passphrase or None)
    created = []
    try:
        for target, content in [(path, private), (pub, key.export_public_key())]:
            fd = os.open(
                target,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0),
                0o600,
            )
            created.append(target)
            with os.fdopen(fd, "wb") as out:
                out.write(content)
    except BaseException:
        for target in created:
            target.unlink(missing_ok=True)
        raise
    return path


def public(path):
    return asyncssh.read_public_key(str(path) + ".pub")


def parse_action(text):
    if not re.match(r"^@(upload|download)(?:\s|$)", text.strip()):
        return None
    if "\n" in text.strip() or "\r" in text.strip():
        raise ValueError("Only one transfer / Nur eine Übertragung")
    args = shlex.split(text)
    if args[0] == "@upload" and len(args) == 3:
        return True, file_name(args[1].removeprefix("@UPLOAD/")), args[2]
    if args[0] == "@download" and len(args) in (2, 3):
        return (
            False,
            file_name(
                args[2].removeprefix("@DOWNLOAD/")
                if len(args) == 3
                else args[1].split("/")[-1]
            ),
            args[1],
        )
    raise ValueError("@upload file @HOME/   |   @download @HOME/file")


def remote_path(value, home, upload, name):
    for token, base in [("@HOME", home), ("@TEMP", "/tmp"), ("~", home)]:
        if value == token or value.startswith(token + "/"):
            value = base.rstrip("/") + (value[len(token) :] or "/")
            break
    if upload and value.endswith("/"):
        value += name
    if (
        not value.startswith("/")
        or not value.isprintable()
        or value.endswith("/")
        or any(p in (".", "..") for p in value.split("/"))
    ):
        raise ValueError("Use /path, @HOME/ or @TEMP/ · Linux-Pfad prüfen")
    return value


async def remote_stat(sftp, path, kind=stat.S_ISREG):
    try:
        info = await sftp.lstat(path)
    except (asyncssh.SFTPNoSuchFile, asyncssh.SFTPNoSuchPath):
        return None
    if not kind(info.permissions or 0):
        raise ValueError("Unexpected type or link / Dateityp oder Link abgelehnt")
    return info


async def verify_stage(sftp, upload, stage, source, progress, total):
    check = hashlib.sha256()
    done = 0
    progress(done, total)
    if upload:
        async with sftp.open(stage, "rb") as stream:
            while chunk := await stream.read(CHUNK):
                check.update(chunk)
                done += len(chunk)
                progress(done, total)
                if done > total:
                    break
    else:
        local_path(stage.parent, stage.name)
        with stage.open("rb") as stream:
            while chunk := stream.read(CHUNK):
                check.update(chunk)
                done += len(chunk)
                progress(done, total)
                if done > total:
                    break
                await asyncio.sleep(0)
    if done != total or source.digest() != check.digest():
        raise Mismatch("SHA-256 mismatch / Prüfsummen verschieden")


async def transfer(
    sftp, upload, folder, name, remote, confirm, progress, verify=False, checking=None
):
    digest = hashlib.sha256() if verify else None
    path = local_path(folder, name)
    info = await remote_stat(sftp, remote)
    suffix = ".handlanger-" + secrets.token_hex(10)
    if upload:
        if info and not await confirm(remote):
            return False
        stage = remote.rsplit("/", 1)[0] + "/" + suffix
        local_path(folder, name)
        with path.open("rb") as src:
            if not os.path.samestat(path.lstat(), os.fstat(src.fileno())):
                raise ValueError("File changed / Datei geändert")
            total = os.fstat(src.fileno()).st_size
            done = 0
            created = False
            try:
                async with sftp.open(stage, "xb", attrs=PRIVATE) as out:
                    created = True
                    while chunk := src.read(CHUNK):
                        await out.write(chunk)
                        if verify:
                            digest.update(chunk)
                        done += len(chunk)
                        progress(done, total)
                if done != total:
                    raise IOError("File size changed / Dateigröße geändert")
                if verify:
                    await verify_stage(
                        sftp, True, stage, digest, checking or progress, done
                    )
                if info:
                    await sftp.posix_rename(stage, remote)
                else:
                    await sftp.rename(stage, remote)
                created = False
            finally:
                if created:
                    with suppress(Exception):
                        await sftp.remove(stage)
    else:
        if not info:
            raise FileNotFoundError(remote)
        replace = path.exists()
        if replace and not await confirm(str(path)):
            return False
        local_path(folder, name)
        stage = path.with_name(suffix)
        created = False
        try:
            async with sftp.open(remote, "rb") as src:
                with stage.open("xb") as out:
                    created = True
                    done = 0
                    while chunk := await src.read(CHUNK):
                        out.write(chunk)
                        if verify:
                            digest.update(chunk)
                        done += len(chunk)
                        progress(done, info.size or 0)
                    if info.size is not None and done != info.size:
                        raise IOError("File size changed / Dateigröße geändert")
            if verify:
                await verify_stage(
                    sftp, False, stage, digest, checking or progress, done
                )
            local_path(folder, name)
            if replace:
                stage.replace(path)
            elif os.name == "nt":
                stage.rename(path)
            else:
                os.link(stage, path)
        finally:
            if created:
                stage.unlink(missing_ok=True)
    return True


async def install_public(sftp, key, name):
    comment = ("Handlanger-" + file_name(name)).encode("utf-8")
    home = await sftp.realpath(".")
    directory = home.rstrip("/") + "/.ssh"
    if not await remote_stat(sftp, directory, stat.S_ISDIR):
        await sftp.mkdir(directory, asyncssh.SFTPAttrs(permissions=0o700))
    path = directory + "/authorized_keys"
    info = await remote_stat(sftp, path)
    old = b""
    if info:
        async with sftp.open(path, "rb") as src:
            old = await src.read(4 * 1024 * 1024 + 1)
        if len(old) > 4 * 1024 * 1024:
            raise ValueError("authorized_keys > 4 MiB")
    fields = key.export_public_key("openssh").split()[:2]
    if any(
        fields[1] in line.split()
        for line in old.splitlines()
        if not line.lstrip().startswith(b"#")
    ):
        return False
    async with sftp.open(path, "ab" if info else "xb", attrs=PRIVATE) as out:
        await out.write(
            (b"\n" if old and not old.endswith(b"\n") else b"")
            + b" ".join(fields)
            + b" "
            + comment
            + b"\n"
        )
    return True


def profile_data(profiles):
    """Allowlist portable fields, never load paths or trust material."""
    if type(profiles) is not list or len(profiles) > 1000:
        raise ValueError("Invalid profiles / Ungültige Profile")
    clean = []
    for p in profiles:
        if type(p) is not dict:
            raise ValueError("Invalid profile / Ungültiges Profil")
        item = {k: p.get(k, "") for k in ("name", "user", "host", "group")}
        if any(
            type(v) is not str or len(v) > 512 or not v.isprintable()
            for v in item.values()
        ) or not all(item[k].strip() for k in ("name", "host", "user")):
            raise ValueError(
                "Check name, host and user / Name, Host und Benutzer prüfen"
            )
        port = p.get("port")
        color = p.get("color", "#41b798")
        if (
            type(port) is not int
            or not 1 <= port <= 65535
            or not isinstance(color, str)
            or not re.fullmatch("#[0-9a-fA-F]{6}", color)
        ):
            raise ValueError("Invalid port or color / Port oder Farbe ungültig")
        clean.append(dict(item, port=port, color=color))
    return clean


def import_profiles(data, existing):
    import json

    doc = json.loads(data)
    if type(doc) is not dict or doc.get("format") != "Handlanger-profiles-1":
        raise ValueError("Invalid profile file / Ungültige Profildatei")
    names = {p["name"].casefold() for p in existing}
    items = profile_data(doc.get("profiles"))
    for item in items:
        base = item["name"]
        n = 1
        while item["name"].casefold() in names:
            n += 1
            suffix = f" ({n})"
            item["name"] = base[: 512 - len(suffix)] + suffix
        names.add(item["name"].casefold())
        item["key"] = ""
    return items


def export_profiles(profiles):
    import json

    return json.dumps(
        dict(format="Handlanger-profiles-1", profiles=profile_data(profiles)),
        indent=2,
        ensure_ascii=False,
    )


def version_tuple(text):
    if not re.fullmatch(r"[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}", text):
        raise ValueError("Invalid version / Ungültige Version")
    return tuple(map(int, text.split(".")))


def github_version():
    import urllib.request

    url = "https://raw.githubusercontent.com/Kirchmeister/Handlanger/main/README.md"
    with urllib.request.urlopen(url, timeout=10) as response:
        header = response.read(4096).decode("utf-8")
    match = re.search(r"^# Handlanger ([0-9.]+) ", header, re.M)
    version = match[1] if match else ""
    version_tuple(version)
    return version


async def key_file(sftp):
    home = await sftp.realpath(".")
    folder = home.rstrip("/") + "/.ssh"
    path = folder + "/authorized_keys"
    if not await remote_stat(sftp, folder, stat.S_ISDIR) or not await remote_stat(
        sftp, path
    ):
        return path, b""
    async with sftp.open(path, "rb") as src:
        data = await src.read(4 * 1024 * 1024 + 1)
    if len(data) > 4 * 1024 * 1024:
        raise ValueError("authorized_keys > 4 MiB")
    return path, data


def key_rows(data):
    """Keep original byte offsets by line number. Skip unknown lines."""
    rows = []
    for index, line in enumerate(data.split(b"\n")):
        line = line.lstrip(b" \t")
        if not line or line.startswith(b"#"):
            continue
        # The optional options field can contain quoted spaces.
        quoted = escaped = False
        for i, c in enumerate(line):
            if escaped:
                escaped = False
            elif c == 92 and quoted:
                escaped = True
            elif c == 34:
                quoted = not quoted
            elif not quoted and c in (9, 32):
                break
        else:
            continue
        for candidate in (line, line[i:].lstrip(b" \t")):
            fields = candidate.split(None, 2)
            if len(fields) < 2:
                continue
            try:
                key = asyncssh.import_public_key(b" ".join(fields[:2]))
                if key.export_public_key().split()[:2] != fields[:2]:
                    continue
            except (ValueError, asyncssh.KeyImportError):
                continue
            note = fields[2].decode("utf8", "replace") if len(fields) > 2 else ""
            note = "".join(c for c in note if c.isprintable())
            rows.append((index, key.get_fingerprint(), note))
            break
    return rows


async def remove_key(sftp, path, original, row):
    if row not in key_rows(original) or await key_file(sftp) != (path, original):
        raise ValueError(
            "File changed. Reload keys / Datei geändert. Schlüssel neu laden"
        )
    lines = original.split(b"\n")
    del lines[row[0]]
    updated = b"\n".join(lines)
    stage = path + ".handlanger-" + secrets.token_hex(12)
    created = False
    try:
        async with sftp.open(stage, "xb", attrs=PRIVATE) as out:
            created = True
            await out.write(updated)
        async with sftp.open(stage, "rb") as src:
            if await src.read(len(updated) + 1) != updated:
                raise IOError("Verification failed / Prüfung fehlgeschlagen")
        if await key_file(sftp) != (path, original):
            raise ValueError("File changed / Datei geändert")
        await sftp.posix_rename(stage, path)
        created = False
    finally:
        if created:
            with suppress(Exception):
                await sftp.remove(stage)

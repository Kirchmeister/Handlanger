[English](INSTALLATION.md) · [Deutsch](INSTALLATION-de.md)

# Windows setup

1. Use Windows x64. If a Windows preview artifact is available under GitHub Actions, extract it and keep the _internal folder beside Handlanger.exe. No Python installation is needed for this build.
2. Alternatively install [Python 3.12 x64](https://www.python.org/downloads/windows/) with the py launcher. Extract the source ZIP to a writable folder and double-click Start-Windows.cmd. The first launch downloads dependencies into .venv. Later launches reuse them.
3. For a local build run Build-Windows.cmd from a command prompt. The test starts a temporary loopback SSH server. Find the bundle under dist/Handlanger.
4. The remote machine needs SSH. No extension is installed there. To remove the app, delete its folder. Remove settings.json separately only if you intend to lose profiles and trusted fingerprints.

[English](INSTALLATION.md) · [Deutsch](INSTALLATION-de.md)

# Installation unter Windows

1. Für Windows x64 kannst du, sofern verfügbar, das Paket aus GitHub Actions unter Windows preview herunterladen. Entpacke alles. Der Ordner _internal muss neben Handlanger.exe bleiben. Dieser Build benötigt kein installiertes Python.
2. Alternativ installierst du [Python 3.12 x64](https://www.python.org/downloads/windows/) mit dem py-Launcher. Entpacke das Quellpaket in einen beschreibbaren Ordner. Doppelklick auf Start-Windows.cmd lädt beim ersten Mal die Abhängigkeiten nach .venv und verwendet sie danach erneut.
3. Zum eigenen Bauen führst du Build-Windows.cmd in der Eingabeaufforderung aus. Der Test startet vorübergehend einen lokalen SSH-Server. Das Paket liegt danach unter dist/Handlanger.
4. Auf dem Zielrechner genügt SSH. Dort wird keine Erweiterung installiert. Zur Deinstallation löschst du den Programmordner. Lösche settings.json separat nur dann, wenn du auch Profile und vertraute Fingerabdrücke entfernen willst.

[English](SECURITY.md) · [Deutsch](SECURITY-de.md)

# Sicherheit

Profile, Schlüsselpfade und SHA-256-Fingerabdrücke liegen im Windows-Benutzerverzeichnis (%LOCALAPPDATA%/Handlanger/settings.json). Die App speichert keine Passwörter absichtlich. Sie prüft den Serverschlüssel vor der Anmeldung und verlangt beim Verbinden denselben Schlüssel. Bei Abweichung blockiert sie den Zugriff. Prüfe einen Schlüsselwechsel unabhängig, bevor du den zugehörigen Eintrag unter pins bei geschlossener App aktualisierst.

Terminal und Scrollverlauf können Geheimnisse enthalten. Die Löschfrist beträgt zehn Sekunden, 0 deaktiviert sie. Das Löschen kann scheitern und entfernt keine bereits von anderen Programmen übernommenen Inhalte. Veröffentliche keine Zugangsdaten, Profile oder vertraulichen Screenshots. Melde Schwachstellen dem Betreiber vertraulich ohne Geheimnisse.
Erfasste Befehle können im Bash-Verlauf des Servers erscheinen. Markierungen grenzen Text ab und belegen keine Herkunft. Verwende für Passwörter die direkte geschützte Eingabe.

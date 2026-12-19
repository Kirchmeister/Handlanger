[English](SECURITY.md) · [Deutsch](SECURITY-de.md)

# Sicherheit

Profile, Schlüsselpfade und SHA-256-Fingerabdrücke liegen im Windows-Benutzerverzeichnis (%LOCALAPPDATA%/Handlanger/settings.json). Die App speichert keine Passwörter absichtlich. Sie prüft den Serverschlüssel vor der Anmeldung und verlangt beim Verbinden denselben Schlüssel. Bei Abweichung blockiert sie den Zugriff. Prüfe einen Schlüsselwechsel unabhängig, bevor du den zugehörigen Eintrag unter pins bei geschlossener App aktualisierst.

Terminal und Scrollverlauf können Geheimnisse enthalten. Die Löschfrist beträgt zehn Sekunden, 0 deaktiviert sie. Das Löschen kann scheitern und entfernt keine bereits von anderen Programmen übernommenen Inhalte. Veröffentliche keine Zugangsdaten, Profile oder vertraulichen Screenshots. Melde Schwachstellen dem Betreiber vertraulich ohne Geheimnisse.
Erfasste Befehle können im Bash-Verlauf des Servers erscheinen. Markierungen grenzen Text ab und belegen keine Herkunft. Verwende für Passwörter die direkte geschützte Eingabe.

Die Erkennung nutzt den sichtbaren Prompt. SSH meldet den Echozustand des entfernten Terminals hier nicht zuverlässig. Auch ein Schloss verhindert keine Anzeige oder Protokollierung durch den Server. Verwende Strg+Umschalt+P nur bei tatsächlich verdeckter Eingabe. Handlanger setzt Ausschlussmarkierungen für Windows-Verlauf und Cloud. Fremde Zwischenablageprogramme können Inhalte dennoch lesen.

Wähle eigene lokale Transferordner ohne fremde Schreibrechte. Kein Hintergrundscan. Die App prüft lokale Pfade und lehnt Links ab. Die Prüfung schützt nicht vor gleichzeitigen Manipulationen durch lokale Prozesse. Nutze für Schlüssel einen getrennten privaten Ordner mit eingeschränkten Windows-Berechtigungen. Bei Verbindungsverlust können temporäre Dateien verbleiben. Das Ersetzen per Upload erzeugt eine neue Datei mit neuen Rechten und benötigt POSIX-Rename auf dem Server. Prüfe vor dem Schlüsselimport, dass das SFTP-Startverzeichnis dem Benutzer-Home entspricht.

Der KI-Profiltext enthält standardmäßig keine lokalen Pfade. Prüfe den Text vor der Weitergabe. SHA-256 vergleicht den Datenstrom mit der temporären Datei und belegt weder die Herkunft noch die Vertrauenswürdigkeit einer Datei.

## Daten und Serverzugänge in 0.7.0

Die lokale Konfiguration enthält standardmäßig bis zu 100 Transfermetadaten einschließlich Dateinamen. Du kannst diese unter Extras löschen und die Speicherung abschalten. Die JSON-Profildatei enthält Namen, Hosts, Ports, Benutzer, Farben und Gruppen im Klartext. Sie enthält keine Schlüsselpfade, privaten Schlüssel, Passwörter, Server-Fingerabdrücke oder Verläufe. Importiere nur vertrauenswürdige Ziele. Die Versionsprüfung ruft bei Bedarf das öffentliche README über HTTPS von raw.githubusercontent.com ab.

Die Schlüsselverwaltung zeigt nur erkannte öffentliche Schlüssel. Unbekannte Zeilen bleiben erhalten. Vor dem Entfernen liest Handlanger die Datei erneut und prüft auf Änderungen. Es gibt keine serverübergreifende Dateisperre. Vermeide parallele Änderungen, sichere die Datei vorher und teste einen zweiten Zugang. Die neue Datei wird mit Modus 600 angefordert. Das Ersetzen benötigt POSIX-Rename und kann besondere Dateimetadaten verändern. Verwende die Funktion nur für selbst verwaltete Dateien. Bereits laufende SSH-Sitzungen bleiben bestehen.

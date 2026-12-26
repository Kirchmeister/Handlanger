[English](USER-GUIDE.md) · [Deutsch](USER-GUIDE-de.md)

# Erste Sitzung

Klicke auf **Neue Verbindung**. Gib Name, Host, Benutzer und Port (meist 22) ein. Für Passwortanmeldung bleibt der private Schlüssel leer. Alternativ wählst du einen privaten OpenSSH-Schlüssel. Bestätige mit OK und klicke links auf den Server. Vergleiche den Fingerabdruck vor dem Bestätigen mit einer vertrauenswürdigen Quelle. Ein weiterer Klick öffnet eine eigene Sitzung. Der Stift bearbeitet das Profil. Doppelklick benennt den Tab um.

- Rechtsklick oder Strg+V fügt eine Zeile ohne Enter ein. Vor erneutem Einfügen fragt Handlanger nach, auch bei geändertem Text. Füge Geheimnisse nur bei verdeckter Abfrage ein.
- **Befehl / Skript …** öffnet einen sichtbaren Editor für vertrauenswürdige Befehle am Shell-Prompt. Prüfe jede Zeile. Ausführen sendet den Text an die interaktive Shell. Vermeide interaktive Skripte, Tabulatoren und unbekannten Code.
- Markiere mit der Maus und kopiere mit Strg+C. Ohne Markierung zeigt Strg+C nur einen Hinweis. Zum Unterbrechen drücke Strg+Umschalt+C. Das Mausrad blättert.
- **Screenshot** kopiert nur die sichtbare Terminalfläche. Füge das Bild vor Fristablauf am Ziel ein. Unter Einstellungen änderst du die Frist und die Sprache. Die Sprache wechselt direkt nach OK. Die Sonne wechselt das Design.
- Bei aktiven Sitzungen fragt Handlanger vor dem Schließen nach. Getrennte Sitzungen kannst du im Tab neu verbinden. Entfernte Prozesse können nach der Trennung weiterlaufen.

## Befehlsverlauf testen

1. Warte auf einen leeren Bash-Prompt. Kopiere `uname -a && uptime && free -h && df -h /`. Öffne mit **Strg+Umschalt+V** die Vorschau. Alternativ öffne **Befehl / Skript …** mit derselben Zwischenablage.
2. Prüfe Zielserver und Inhalt. Lass **Bash · als Block erfassen** aktiv und klicke **Ausführen**. Der Block läuft in der aktuellen Bash. Handlanger blendet die interne Bash-Zeile mit printf und eval bei erkannter Startmarkierung aus und zeigt dein Skript. Im Verlauf der entfernten Shell kann die interne Zeile weiterhin auftauchen. Die Steuermarkierungen trennen Ausgabe und Prompt. Keine Installation auf dem Server.
3. Klicke oben auf den Befehl für den ursprünglichen Editorinhalt oder auf **Ausgabe** für den aktuellen Text. Die Zahl gibt die erfassten Zeichen inklusive Formatierung an. **Strg+Alt+C** kopiert die jüngste Ausgabe. Das funktioniert auch während einer Rückfrage. Prüfe vor dem Weitergeben, ob die Ausgabe vertrauliche Daten enthält.
4. Jeder Tab hält zehn Blöcke im Speicher. Die Pfeile verschieben die Ansicht. Das × entfernt eine Hälfte, **Leeren** alle Karten des Tabs. Terminal, Zwischenablage und serverseitiger Verlauf sind davon unabhängig.
5. Bei fehlender Endmarkierung, etwa nach Strg+Umschalt+C, klicke **Erfassung beenden**. Das beendet nur die Aufzeichnung. In anderen Shells schalte die Bash-Option vor dem Ausführen aus.

Nur am leeren Prompt benutzen, niemals für Passwörter oder bei offenen Rückfragen. Direkte Eingaben, Rechtsklick und Strg+V erzeugen keine Karten. Der Verlauf erfasst alle sichtbaren Rückmeldungen zwischen den Markierungen, auch gleichzeitige Hintergrundausgaben. Je Ausgabe werden höchstens 2 Millionen Zeichen übernommen. Vollbildanwendungen und laufend überschriebene Zeilen können im kopierten Text abweichen.

## Sitzungen organisieren

Über den Stift kannst du Gruppe und Farbe festlegen oder das Profil duplizieren. Klicke auf eine Gruppenüberschrift zum Einklappen. Mit **Duplizieren** öffnest du eine weitere Sitzung. **Teilen** ordnet zwei bis vier offene Sitzungen neben- oder übereinander an. Ziehe die Trennlinie zum Ändern der Größe. Ein Klick in ein Terminal aktiviert dessen Verlauf und Screenshot. **Teilen → Einzelansicht** lässt die übrigen Tabs offen. Rechtsklick auf einen Tab öffnet sein Menü.

## Mehrstufige Anmeldung

Öffne das Profil wie gewohnt. Für Passwort und Einmalcode lasse das Schlüsselfeld leer. Wenn der Server keyboard-interactive nutzt, erscheinen seine Fragen einzeln und verdeckt. Gib den aktuellen Authenticator-Code erst bei der entsprechenden Frage ein. Eine Schlüsselpassphrase entsperrt nur den lokalen Schlüssel. Die App speichert die Antworten nicht. Brich unerwartete Abfragen ab.

## Aktive Sitzung erkennen

Der blaue Tab und der blaue Rahmen zeigen das Ziel deiner Eingaben. Bei geteilter Ansicht steht zusätzlich AKTIV in der Kopfzeile. Ein Klick in die Kopfzeile oder ins Terminal wechselt die Sitzung. Die farbige Nummer bleibt beim Verschieben erhalten und kann nach dem Schließen wieder vergeben werden. Der kleine Punkt zeigt den Verbindungsstatus. Screenshots enthalten nur die Terminalfläche.

## Tipps und Vorschau

Das Fragezeichen öffnet die 13 Tipps jederzeit. „Weiter“ zeigt die Schritte zum aktuellen Tipp. Deaktiviere „Tipps beim Start anzeigen“, um das Fenster beim Start auszublenden. Ein Update kann einen neuen Tipp zuerst anzeigen.

Halte die Maus über einen Befehl, um den vollständigen Text zu sehen. Grün bedeutet Erfolg, Blau laufende Erfassung, Orange gestoppte Erfassung und Rot einen Fehler. Die Zahl nach Exit ist der Rückgabewert.

Die Vorschau erscheint nach etwa 0,4 Sekunden. Ein Rechtsklick auf den Eingabebutton öffnet den vollständigen Text zum Scrollen. Der ausgeschriebene GitHub-Link unten und im Tippfenster führt zum Handbuch in der aktuellen Sprache.

## Geschützt einfügen

Bei erkannten Passwortfragen erscheint ein Schloss. Nutze **Strg+Umschalt+P** auch bei unbekannten verdeckten Eingabefeldern. Ein blauer Cursor und die Uhrzeit bestätigen das Einfügen bis Enter. Ein zweiter Versuch fragt nach. Die Bestätigung sagt nichts über die Annahme durch den Server aus. Handlanger unterdrückt während der geschützten Eingabe mögliche Echos bis zum ersten Zeilenvorschub nach Enter. Prüfe die Ausgabe vor dem Teilen, da ein Server vertrauliche Daten später erneut ausgeben kann. **Ablage leeren** entfernt nur den noch aktuellen Handlanger-Inhalt.

## SSH-Schlüssel

1. Öffne **Schlüssel → Erzeugen**. Wähle einen neuen Namen und möglichst eine Passphrase. Handlanger legt ein Ed25519-Paar unter %USERPROFILE%\.ssh an. Die Liste zeigt Fingerabdrücke der öffentlichen Dateien und zugehörige Profile.
2. Lass die bisherige Sitzung offen. Wähle den Schlüssel, klicke **Öffentlichen Schlüssel übertragen** und prüfe Benutzer, Server und Fingerabdruck. Nur der öffentliche Anteil wird per SFTP an .ssh/authorized_keys im SFTP-Startverzeichnis angehängt. Dieses muss das Home-Verzeichnis des Benutzers sein.
3. **Test im neuen Tab** prüft ausschließlich die Schlüsselanmeldung. Server mit zusätzlicher MFA brauchen stattdessen ein dupliziertes Profil mit Schlüssel. Prüfe nach erfolgreichem Test das gewünschte Profil über den Stift und wähle dort den privaten Schlüssel ohne .pub. Der Test ändert keine Profile.

## Einzeldateien übertragen

Wähle unter **Einstellungen** zwei eigene lokale Ordner für **@UPLOAD** und **@DOWNLOAD**. Verbinde dich, wähle **Upload** oder **Download** und prüfe Quelle und Ziel. Beim Upload öffnet … die Dateiliste. Ein Serverordner endet mit /. Beim Download darf der lokale Dateiname leer bleiben. Bestätige das Überschreiben separat. Unten siehst du die übertragenen Bytes und kannst abbrechen.

Alternativ füge jeweils eine der folgenden Zeilen einzeln über **Strg+Umschalt+V** ein und klicke **Ausführen**. Handlanger öffnet den Dialog. Diese Angaben gehören nicht in die Shell. Namen mit Leerzeichen in doppelte Anführungszeichen setzen.

- `@upload @UPLOAD/update.zip @HOME/`
- `@download @HOME/update.zip @DOWNLOAD/kopie.zip`

@HOME steht für das SFTP-Startverzeichnis, @TEMP für /tmp auf dem Server. Lokale Unterordner sind ausgeschlossen. SFTP muss auf dem Server verfügbar sein.

## Profiltext für KI-Chats

Öffne **KI-Profil** und lies die Vorschau. Die Platzhalter @UPLOAD und @DOWNLOAD bleiben auch nach einem Ordnerwechsel gültig. Nur auf Wunsch erscheinen zusätzlich deine lokalen Ordnerpfade. Sie können deinen Windows-Benutzernamen enthalten. **Profiltext kopieren** verwendet den eingestellten Zwischenablage-Timer. Füge den Text selbst in die persönlichen Anweisungen deines Chats ein. Handlanger stellt keine Verbindung zum KI-Dienst her.

## SHA-256 beim Transfer

Aktiviere **Übertragungen mit SHA-256 prüfen** in den Einstellungen oder **SHA-256 prüfen** für einen einzelnen Transfer. Die Vorgabe ist aus. Beim Upload liest Handlanger die temporäre Datei zusätzlich über SFTP zurück. Der Server muss das Lesen erlauben. Beim Download liest Handlanger die lokale Kopie erneut. Stimmen die Prüfsummen der übertragenen Daten und der temporären Datei überein, schließt Handlanger die Übertragung mit einem Häkchen ab. Bei Abweichungen bleibt das bisherige Ziel erhalten.

## Schlüsselnamen

Ist ein Name belegt, schlägt Handlanger beim Erzeugen eine freie Nummer vor. Prüfe beim Übertragen Dateiname, Fingerabdruck und Ziel. Neue Einträge erhalten den Kommentar Handlanger- gefolgt vom Dateinamen. Vorhandene Einträge bleiben unverändert.

## Neuerungen in 0.7.0

### KI-Profil und Einstellungen

**KI-Profil** zeigt die installierte Version, den Ablauf für Bash und SFTP sowie die Adresse der aktuellen Anleitung. Wähle **Kompaktversion** für kurze Profilfelder. Lokale Pfade bleiben in beiden Varianten optional. Nach einem Update kannst du den Text neu kopieren. Handlanger ändert keine Chat-Einstellungen.

Unter **Einstellungen** zeigt Windows Ordner mit Backslashes an. **Öffnen** ruft den markierten Ordner im Explorer auf, auch wenn du die Auswahl noch nicht gespeichert hast. Mit **Abbrechen** verwirfst du die Änderungen.

### Rückfragen und laufende Erfassung

Bei Ja/Nein-Fragen ist zuerst **Nein** blau. Tab und Pfeiltasten wechseln die Auswahl. Enter bestätigt die markierte Antwort, Esc lehnt ab. Bei einer laufenden Erfassung fragen Strg+Umschalt+V und **Befehl / Skript** vor dem Wechsel nach. Nein erhält die Erfassung. Ja behält die bisherige Ausgabe und öffnet die Vorschau. Der Serverprozess läuft weiter. Warte vor dem Senden auf den freien Shell-Prompt. Bei erkannter Passworteingabe bleibt der Editor gesperrt. Beantworte zuerst die Anfrage im Terminal.

### Extras

- **Übertragungsverlauf** zeigt bis zu 100 Vorgänge mit lokaler Uhrzeit, Richtung, lokalem Dateinamen, Status und Ergebnis der Prüfsummenprüfung. Ein Strich bedeutet, dass kein Ergebnis vorliegt. Die Speicherung ist anfangs aktiv. Entferne den Haken und bestätige mit OK, um weitere Aufzeichnungen zu stoppen. **Verlauf leeren** löscht die Liste nach Bestätigung sofort. Abgelehnte Übertragungen erscheinen als abgebrochen in der Statusleiste.
- **Autorisierte SSH-Schlüssel** liest .ssh/authorized_keys im SFTP-Startverzeichnis der aktiven Sitzung. Prüfe, dass es das Benutzer-Home ist. Wähle eine Zeile anhand des Fingerabdrucks. Prüfe vor dem Entfernen einen alternativen Zugang in einer zweiten Sitzung und lass diese geöffnet. Bestätige erst nach Kontrolle von Konto, Pfad, Zeile und Fingerabdruck. Nur der ausgewählte Eintrag wird entfernt. Der private Schlüssel bleibt lokal. Mehrfache Einträge oder andere Anmeldeverfahren können weiter Zugriff erlauben.
- **Profile exportieren** schreibt Verbindungsdaten in eine neue JSON-Datei. **Profile importieren** zeigt die Ziele zur Prüfung an. Mit OK fügst du sie hinzu. Namenskonflikte erhalten eine Nummer. Weise private Schlüssel anschließend über den Profilstift neu zu. Prüfe unbekannte Server-Fingerabdrücke unabhängig.
- **Auf Updates prüfen** vergleicht auf Klick die lokale Version mit der Versionsangabe im README auf GitHub im Zweig main. Über den Link zu Actions erreichst du die Windows-Builds. Eine neue Versionsangabe kann vor dem fertigen Paket erscheinen. Es erfolgt keine automatische Installation.

## 0.7.1

Nach einer geschützten Eingabe setzt Handlanger die Ausgabe ab dem ersten Zeilenwechsel nach Enter fort. Jede Sitzung hat rechts eine eigene Bildlaufleiste. Ziehe die Markierung über den oberen oder unteren Rand hinaus, um weiterzuscrollen. Je größer der Abstand, desto schneller scrollt das Terminal. **Befehl / Skript** übernimmt wie **Strg+Umschalt+V** die Zwischenablage. Prüfe den Text vor dem Bestätigen. Der Fokus liegt auf **Ausführen**. Enter bestätigt den Dialog. Klicke zum Bearbeiten in den Text.

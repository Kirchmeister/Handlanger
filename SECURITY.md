[English](SECURITY.md) · [Deutsch](SECURITY-de.md)

# Security notes

Profiles, key paths and SHA-256 fingerprints reside in the Windows user configuration directory (%LOCALAPPDATA%/Handlanger/settings.json). Passwords are never intentionally saved. The client probes the host key before authentication, then requires this key. A mismatch blocks access. Verify a rotation independently before updating the corresponding pins entry with the app closed.

Screen contents and scrollback can contain secrets. Clipboard expiry defaults to 10 seconds, 0 disables it. It is best effort and cannot recall data already copied by other software. Never publish credentials, profiles or sensitive screenshots. Report vulnerabilities privately to the maintainer, without secrets.
Captured commands may appear in remote Bash history. Output markers only delimit text and cannot verify its source. Use direct protected paste for passwords.

Detection relies on visible prompts. Remote terminal echo state is not reliably available here. Even a lock cannot prevent the server from displaying or logging input. Use Ctrl+Shift+P only at a genuinely hidden prompt. Handlanger requests exclusion from Windows history and cloud sync. Other clipboard software can still read data.

Choose dedicated local transfer folders without untrusted writers. No background scan runs. Local path checks reject links but cannot protect against concurrent manipulation by local processes. Keep keys separate with restricted Windows permissions. Disconnects may leave temporary files. Replacing uploaded files creates a new file with new permissions and requires server POSIX rename. Verify the SFTP start directory is the account home before installing a key.

The AI profile omits local paths by default. Review before sharing. SHA-256 compares the data stream with the staged file and does not establish file origin or trustworthiness.

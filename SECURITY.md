[English](SECURITY.md) · [Deutsch](SECURITY-de.md)

# Security notes

Profiles, key paths and SHA-256 fingerprints reside in the Windows user configuration directory (%LOCALAPPDATA%/Handlanger/settings.json). Passwords are never intentionally saved. The client probes the host key before authentication, then requires this key. A mismatch blocks access. Verify a rotation independently before updating the corresponding pins entry with the app closed.

Screen contents and scrollback can contain secrets. Clipboard expiry defaults to 10 seconds, 0 disables it. It is best effort and cannot recall data already copied by other software. Never publish credentials, profiles or sensitive screenshots. Report vulnerabilities privately to the maintainer, without secrets.
Captured commands may appear in remote Bash history. Output markers only delimit text and cannot verify its source. Use direct protected paste for passwords.

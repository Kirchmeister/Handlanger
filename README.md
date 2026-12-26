[English](README.md) · [Deutsch](README-de.md)

# Handlanger 0.7.1 · Windows preview

A desktop SSH client for people who want to run commands themselves. Open up to ten sessions, review scripts and copy text or a screenshot of the current terminal. There is no AI integration.

After protected input, capture resumes at the first line feed following Enter. Each terminal has a scrollbar. Drag a selection above or below the pane to scroll faster with increasing distance. **Command / script** loads the clipboard like **Ctrl+Shift+V**. Review the text before confirming. **Execute** has focus and Enter confirms. Click the text to edit it.

[Install](INSTALLATION.md) · [Guide](USER-GUIDE.md) · [Security](SECURITY.md) · [Roadmap](ROADMAP.md) · [Changes](CHANGELOG.md)

Extract the source ZIP and run **Start-Windows.cmd** with Python 3.12 installed. For a packaged build, extract the complete Windows artifact and run **Handlanger.exe**. This early build has a limited terminal emulator. Use test hosts first.
Use Ctrl+Shift+V at a Bash prompt to review and capture a command. Split up to four sessions and copy live output independently.

Protected paste with Ctrl+Shift+P, lock, timestamp and manual clipboard clearing. Generate Ed25519 keys, install public keys and test in a second tab. Transfer single files via SFTP with folder restrictions, progress, cancellation and overwrite confirmation.

Copyable AI profile instructions and optional SHA-256 verification before replacing files. Wider settings, localized buttons and one paste indicator. Available key names, clearer collision warnings and filenames in key confirmations and comments.

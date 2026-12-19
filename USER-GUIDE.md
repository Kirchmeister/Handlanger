[English](USER-GUIDE.md) · [Deutsch](USER-GUIDE-de.md)

# First session

Click **New connection**. Enter a name, host, user and port (usually 22). Leave the private key field empty for password login or choose an OpenSSH private key. Click OK, then the server. Compare the fingerprint with a trusted source before accepting. A second click opens an independent session. Edit with the pencil. Double-click a tab to rename it.

- Right-click or Ctrl+V pastes a single line without pressing Enter. A repeat before Enter asks for confirmation even if the text changed. Never paste secrets into visible prompts.
- **Script** opens a visible editor for trusted commands at a shell prompt. Review every line. Execute sends the text to the interactive shell. Avoid interactive scripts, tabs or untrusted code.
- Drag to select and press Ctrl+C to copy. Without selection Ctrl+C sends an interrupt character. Ctrl+Shift+C always sends it. Scroll with the wheel.
- **Screenshot** copies only the visible terminal. Paste into your destination before the timeout. Settings controls expiry and the language after restart. The sun toggles the theme.
- The close confirmation covers active sessions. A lost session can reconnect in place. A remote command may continue after disconnect.

[English](USER-GUIDE.md) · [Deutsch](USER-GUIDE-de.md)

# First session

Click **New connection**. Enter a name, host, user and port (usually 22). Leave the private key field empty for password login or choose an OpenSSH private key. Click OK, then the server. Compare the fingerprint with a trusted source before accepting. A second click opens an independent session. Edit with the pencil. Double-click a tab to rename it.

- Right-click or Ctrl+V pastes a single line without pressing Enter. A repeat before Enter asks for confirmation even if the text changed. Never paste secrets into visible prompts.
- **Command / script …** opens a visible editor for trusted commands at a shell prompt. Review every line. Execute sends the text to the interactive shell. Avoid interactive scripts, tabs or untrusted code.
- Drag to select and press Ctrl+C to copy. Without a selection Ctrl+C only shows a hint. Use Ctrl+Shift+C to interrupt. Scroll with the wheel.
- **Screenshot** copies only the visible terminal. Paste into your destination before the timeout. Settings controls expiry and language. The language changes when you click OK. The sun toggles the theme.
- The close confirmation covers active sessions. A lost session can reconnect in place. A remote command may continue after disconnect.

## Test command history

1. At an empty Bash prompt, copy `uname -a && uptime && free -h && df -h /`. Press **Ctrl+Shift+V** for a preview or click **Command / script …** for the same preview.
2. Verify the destination and text. Keep **Bash · capture as block** enabled and click **Execute**. Handlanger shows the original script when it recognizes the start marker. The internal printf and eval line may still appear in remote shell history. Nothing is installed on the server.
3. Click the command for the original editor text or **Output** for the current result. The number counts characters including formatting. **Ctrl+Alt+C** copies the newest output, including while a question is pending. Check for secrets before sharing.
4. Each tab holds ten blocks in memory. Arrows navigate them. × removes one half and **Clear** removes all cards in that tab. Terminal contents, clipboard and remote history are independent.
5. If the end marker is lost after an interrupt, use **Stop capture**. It only ends recording. Disable the Bash option for other shells.

Never use the editor for passwords or at an input request. Direct typing, right-click and Ctrl+V do not create cards. Concurrent output can be included. Capture is limited to two million characters per result. Full-screen tools and overwritten lines can differ from the displayed image.

## Organize sessions

Use the pencil to set a group and color or duplicate a profile. Click group headings to collapse them. **Duplicate** opens another session. **Split** arranges two to four open sessions horizontally or vertically. Drag the divider to resize. Click a pane to select its history and screenshot target. **Split → Single pane** keeps the other tabs open. Right-click a tab for its menu.

## Multi-factor login

Connect normally. Leave the key field empty for password plus code. SSH keyboard-interactive questions appear separately with masked input. Enter the current authenticator code only when requested. A key passphrase unlocks the local key only. Answers are not saved. Cancel unexpected prompts.

## Active session

The blue tab and border mark the input target. In split view the header also says ACTIVE. Click a header or terminal to switch. Colored session numbers remain stable when moving tabs and may be reused after closing. The dot shows connection status. Screenshots include only the terminal area.

## Tips and previews

Use ? to browse 13 tips. Next shows the steps for each tip. Uncheck Show tips at startup to disable the window on launch. Updates can feature a new tip first.

Hover over a command to view its text. Green means success, blue means running, orange means capture stopped and red indicates an error. Exit shows the return code.

The preview appears after about 0.4 seconds. Right-click a command to scroll its full text. The footer and tip window show the full GitHub address for the guide in the current language.

## Protected paste

Recognized password prompts show a lock. Press **Ctrl+Shift+P** for other hidden inputs. A blue cursor flash and a timestamp confirm a paste locally. The time stays until Enter. Pasting twice requires confirmation. This does not confirm server acceptance. Possible echo is suppressed until the first line feed after Enter. Review output before sharing as a server can print sensitive data later. **Clear clipboard** removes only the current Handlanger copy.

## SSH keys

1. Choose **Keys → Generate**. Pick a new name and preferably a passphrase. The Ed25519 pair is stored under %USERPROFILE%\.ssh. The list shows public fingerprints and associated profiles.
2. Keep the existing session open. Select the key, choose **Install public key** and check the account, server and fingerprint. Only the public part is appended to .ssh/authorized_keys via SFTP. The SFTP starting directory must be the account home.
3. **Test in new tab** tries key-only authentication. For servers requiring additional MFA, duplicate the profile and select the key there instead. After success use the profile pencil to select the private key without .pub. Testing leaves saved profiles unchanged.

## Transfer single files

In **Settings** choose dedicated local **@UPLOAD** and **@DOWNLOAD** folders. Connect, choose **Upload** or **Download** and verify both paths. Use … to list upload files. End a remote destination directory with /. Leave the download name empty to keep the server filename. Replacement requires separate approval. The footer shows bytes transferred and a cancel button.

Alternatively paste one line at a time with **Ctrl+Shift+V** and click **Execute** to open the transfer dialog. These are local directives. Never type them into the shell. Use double quotes around names with spaces.

- `@upload @UPLOAD/update.zip @HOME/`
- `@download @HOME/update.zip @DOWNLOAD/copy.zip`

@HOME denotes the SFTP starting directory and @TEMP denotes server /tmp. Local subdirectories are excluded. The server must support SFTP.

## Profile instructions for AI chats

Open **AI profile** and review the preview. @UPLOAD and @DOWNLOAD remain valid after changing folders. Including actual folder paths is optional and may reveal your Windows username. **Copy profile text** uses your clipboard expiry setting. Paste the result into your chat's custom instructions yourself. Handlanger makes no connection to the AI service.

## SHA-256 transfer verification

Enable **Verify transfers with SHA-256** in Settings or **Verify SHA-256** for one transfer. Verification defaults to off. Upload verification reads the temporary file back over SFTP and requires read access. Download verification rereads the local copy. A check mark confirms that the transferred bytes matched the staged file and the transfer completed. A mismatch leaves the previous destination intact.

## Key names

When a name is taken, generation suggests an available numbered name. Check filename, fingerprint and destination when installing a public key. New entries use Handlanger- followed by the filename as the comment. Existing entries stay unchanged.

## Changes in 0.7.0

### AI profile and settings

**AI profile** includes the installed version, Bash and SFTP workflow and the address of the latest guide. Choose **Compact version** for shorter profile fields. Local paths are optional in both formats. Copy the text again after updating. Handlanger never changes your chat settings.

Windows folder fields in **Settings** use backslashes. **Open** opens the selected folder in Explorer even before you save it. **Cancel** discards your changes.

### Confirmation and active capture

Yes/no prompts start with **No** highlighted in blue. Tab and arrow keys change the selection. Enter confirms the highlighted answer and Esc declines. During capture, Ctrl+Shift+V and **Command / script** ask before switching. No preserves the capture. Yes retains previous output and opens the preview. The remote process continues. Wait for a free shell prompt before sending. A recognized password prompt blocks the editor. Answer it in the terminal first.

### Tools

- **Transfer history** shows up to 100 operations with local time, direction, local filename, status and verification outcome. A dash means no result was available. Recording starts enabled. Uncheck the option and confirm with OK to stop new entries. **Clear history** clears existing entries immediately after confirmation. The status bar reports declined transfers as cancelled.
- **Authorized SSH keys** reads .ssh/authorized_keys in the active SFTP starting directory. Verify this is the account home. Select a row by fingerprint. Before removal, test alternative access in a second session and keep it open. Check the account, path, line and fingerprint before confirming. Only the selected entry is removed. Local private keys stay intact. Other entries or login methods may still grant access.
- **Export profiles** writes connection details to a new JSON file. **Import profiles** previews the destinations. Click OK to append them. Duplicate names receive a number. Reassign private keys with the profile pencil. Independently verify unknown host fingerprints.
- **Check for updates** compares your local version to the GitHub main branch README on request. The Actions link leads to Windows builds. A version may appear before its package is ready. No automatic installation takes place.

## 0.7.1

After protected input, capture resumes at the first line feed following Enter. Each terminal has a scrollbar. Drag a selection above or below the pane to scroll faster with increasing distance. **Command / script** loads the clipboard like **Ctrl+Shift+V**. Review the text before confirming. **Execute** has focus and Enter confirms. Click the text to edit it.

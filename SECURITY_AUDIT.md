# ULTRON AI Security Audit

## Controls

- API keys remain in `.env`, excluded by `.gitignore`.
- Application execution uses `subprocess.Popen` with argument lists and `shell=False`.
- Application launch paths are restricted to an allowlist.
- Browser URLs allow only HTTP and HTTPS.
- Calculator expressions use a restricted AST parser.
- File tools restrict access to approved directories and reject traversal.
- Tool arguments are validated before execution.
- Sensitive tools require explicit confirmation.
- SQLite operations use parameterized queries.
- Packaged database, memory and temporary TTS paths are intended for user-writable platform directories.

## Remaining Risks

- A key pasted into chat or environment files must be revoked and replaced.
- Web search and Edge TTS send text over the network.
- Ollama and local memory operate on the local machine and remain subject to OS account controls.
- Antivirus or endpoint protection may block subprocess launches.
- Full acoustic echo cancellation is not implemented.
- Third-party model and service availability can change.

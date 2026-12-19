# Security Policy

## Secret Management
- **Never commit `.env` files, API keys, or pairing tokens.** `backend/.env` is excluded via `.gitignore`.
- Always use `backend/.env.example` as a template with empty placeholders.
- For remote mobile access, set `NOVA_ENV=production` and a strong random `NOVA_REMOTE_TOKEN`.

## Safe OS Automation
- File cleanup tools move files to the OS **Trash / Recycle Bin** rather than permanently unlinking them.
- Sensitive actions (`quit_application`, `type_text_in_active_window`, `move_files_to_trash`) support confirmation gates via `NOVA_REQUIRE_CONFIRMATION=true`.

## Reporting a Vulnerability
If you discover a security issue, please open a private security advisory on GitHub instead of a public issue.

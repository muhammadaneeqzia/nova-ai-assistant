# Contributing to Nova

Thank you for helping improve **Nova**!

## Development Workflow
1. Fork the repository and create a feature branch (`git checkout -b feat/your-feature`).
2. Keep macOS (`macos.py`) and Windows (`windows.py`) drivers in sync when adding new `OSBridge` capabilities.
3. Never commit secrets, `.env`, `.venv/`, `node_modules/`, or build artifacts.
4. Run checks before opening a Pull Request:
   ```bash
   cd backend && .venv/bin/python -m pytest -v
   cd apps/desktop && npm run build
   cd apps/mobile-pwa && npm run build
   ```
5. Open a Pull Request with a clear summary of your changes.

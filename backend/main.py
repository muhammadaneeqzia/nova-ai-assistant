"""Entrypoint for running the Nova backend server."""

import os
import uvicorn

from nova_core.config import settings


def main() -> None:
    reload_enabled = os.getenv("NOVA_RELOAD", "false").lower() == "true"
    uvicorn.run(
        "nova_core.server.app:app",
        host=settings.nova_host,
        port=settings.nova_port,
        reload=reload_enabled,
        workers=1,
    )


if __name__ == "__main__":
    main()

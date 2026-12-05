"""Entry point for starting the backend manually: ``tripkit-server``."""

import uvicorn

from tripkit import config
from tripkit.api.app import create_app


def main() -> None:
    uvicorn.run(create_app(), host=config.server_host(), port=config.server_port())

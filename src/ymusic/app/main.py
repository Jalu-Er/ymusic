"""Entry point for launching the ymusic application."""

import asyncio
import logging
import sys

from ymusic.app.application import Application

logger = logging.getLogger("ymusic")


def main() -> int:
    """Bootstrap and run the application.

    Returns:
        int: Exit status code (0 for success, non-zero for errors).
    """
    app = Application()
    try:
        asyncio.run(app.run())
        return 0
    except KeyboardInterrupt:
        # Fallback for keyboard interrupts before/outside the async event loop
        logger.info("Keyboard interrupt received outside loop. Exiting.")
        return 0
    except Exception as e:
        logger.exception("Fatal error during application execution: %s", e)
        return 1


if __name__ == "__main__":
    sys.exit(main())

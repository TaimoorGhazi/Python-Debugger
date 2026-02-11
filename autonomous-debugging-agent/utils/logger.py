from __future__ import annotations

import os

from loguru import logger


def get_logger():
    level = os.getenv("LOG_LEVEL", "INFO")
    logger.remove()
    logger.add(lambda msg: print(msg, end=""), level=level)
    return logger

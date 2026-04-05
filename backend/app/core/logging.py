"""Logging setup — module-level logger factory.

Centralizes logger creation so all modules use a consistent format.
"""

import logging


def get_logger(name: str) -> logging.Logger:
    """Return a named logger. Pass __name__ to get the module logger."""
    return logging.getLogger(name)

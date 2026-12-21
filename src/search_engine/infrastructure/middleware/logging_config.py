from __future__ import annotations

import logging
import sys

_LEVEL_ABBREV = {
    "DEBUG": "DBG",
    "INFO": "INF",
    "WARNING": "WRN",
    "ERROR": "ERR",
    "CRITICAL": "FTL",
}


class ConsoleLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        ts = self.formatTime(record, "%H:%M:%S")
        lvl = _LEVEL_ABBREV.get(record.levelname, record.levelname[:3].upper())
        msg = record.getMessage()
        formatted = f"[{ts} {lvl}] {msg}"
        if record.exc_info:
            formatted = f"{formatted}\n{self.formatException(record.exc_info)}"
        return formatted


def configure_logging(level: str = "INFO") -> logging.Logger:
    logger = logging.getLogger("search_engine")
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(ConsoleLogFormatter())
        logger.addHandler(handler)
    numeric = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(numeric)
    logger.propagate = False
    return logger

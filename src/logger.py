from __future__ import annotations

import logging
import os
import sys
from logging.handlers import RotatingFileHandler


def get_logger(name: str) -> logging.Logger:
    """
    Returns a configured Logger instance.
    Logs are written to both standard output and to a rolling file 'logs/app.log'.
    Includes protection against duplicate handlers during Streamlit application reruns.
    """
    logger = logging.getLogger(name)

    # If the logger already has handlers, return it immediately to avoid duplicates
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    # Prevent duplicate logging to root handlers
    logger.propagate = False

    # Standardized log format
    formatter = logging.Formatter(
        fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console Handler (writes to stdout)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # Rotating File Handler (writes to logs/app.log)
    try:
        log_dir = "logs"
        os.makedirs(log_dir, exist_ok=True)
        log_file = os.path.join(log_dir, "app.log")
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=10 * 1024 * 1024,  # 10 MB per file
            backupCount=5,
            encoding="utf-8",
        )
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError as exc:
        # Fallback check in case directories are read-only in production deployment
        print(f"Warning: Could not configure file logger: {exc}", file=sys.stderr)

    return logger

import logging
import json
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

from src.config import LOGS_DIR


def setup_logger(name: str, log_file: str = None) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)

    if not logger.handlers:
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )

        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

        if log_file:
            file_path = LOGS_DIR / log_file
            file_handler = RotatingFileHandler(
                file_path, maxBytes=5 * 1024 * 1024, backupCount=5, encoding='utf-8'
            )
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)

    return logger


def save_json(data: dict, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return path


def load_json(path: Path) -> dict:
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def ensure_directories() -> None:
    from src.config import (
        INPUT_DIR,
        TRANSCRIPTIONS_DIR,
        EDITED_CLIPS_DIR,
        LOGS_DIR,
    )

    for directory in [INPUT_DIR, TRANSCRIPTIONS_DIR, EDITED_CLIPS_DIR, LOGS_DIR]:
        directory.mkdir(parents=True, exist_ok=True)

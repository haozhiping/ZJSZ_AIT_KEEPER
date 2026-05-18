import sys
import inspect
from pathlib import Path
import os
from loguru import logger

# Project Root
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE_PATH = LOG_DIR / "ait_keeper_{time:YYYYMMDD}.log"

LOG_FORMAT = (
    "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
    "<level>{level: <8}</level> | "
    "<cyan>{name: <20}</cyan>:<cyan>{function: <15}</cyan>:<cyan>{line: <4}</cyan> - "
    "<level>{message}</level>"
)

def init_logger():
    logger.remove()
    
    # Console
    logger.add(
        sink=sys.stdout,
        level="INFO",
        format=LOG_FORMAT,
        colorize=True,
        enqueue=True
    )

    # File
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logger.add(
        sink=LOG_FILE_PATH,
        level="INFO",
        format=LOG_FORMAT,
        rotation="00:00",
        retention="7 days",
        encoding="utf-8",
        enqueue=True,
        backtrace=True,
        diagnose=True
    )
    return logger

def fix_log_position(record):
    for frame in inspect.stack():
        if ("_logger.py" in frame.filename or frame.function == "_log") or "logger.py" in frame.filename:
            continue
        record.update(
            name=frame.filename.split("/")[-1].split("\\")[-1],
            function=frame.function,
            line=frame.lineno
        )
        break

base_logger = init_logger()
logger = base_logger.patch(fix_log_position)

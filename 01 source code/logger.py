import logging
from logging.handlers import TimedRotatingFileHandler
import os

def setup_logger(logger_name="datawatcher"):
    log_dir = "./log_file"
    print(f"Find the output log files in folder: {log_dir}")

    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, "error_log.txt")

    # TimedRotatingFileHandler to create a new log file at midnight and keep 10 backup files
    handler = TimedRotatingFileHandler(
        log_path,
        when="midnight",
        backupCount=10,
        encoding="utf-8"
    )
    handler.setLevel(logging.INFO)

    # StreamHandler for console output
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.ERROR)

    formatter = logging.Formatter(
        "%(asctime)s %(levelname)s [%(module)s]: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    logger = logging.getLogger(logger_name)
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    logger.addHandler(console_handler)
    return logger
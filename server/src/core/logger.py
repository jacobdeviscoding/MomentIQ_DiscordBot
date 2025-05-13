import os
import sys

from loguru import logger

# A slightly customized default loguru format which includes the process id.
loguru_format = (
    f"<magenta>{os.getpid()}|</magenta>"
    "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green>|"
    "<level>{level}</level>|"
    "<cyan>{name}</cyan>:"
    "<cyan>{function}</cyan>:"
    "<cyan>{line}</cyan> - "
    "<level>{message}</level>"
)


def console_logger():
    # Remove the default loguru stderr sink
    logger.remove()
    # Replace it with our format, loguru recommends sending application logs to stderr.
    logger.add(sys.stderr, format=loguru_format, level="DEBUG")
    logger.info("Logger setup.")


def file_logger():
    # Remove the default loguru stderr sink
    logger.remove()
    # Replace it with our format, loguru recommends sending application logs to stderr.
    logger.add(
        "app.log",
        rotation="1 week",
        format=loguru_format,
        level="DEBUG",
    )


log_configurations = {"console": console_logger, "file": file_logger}


def setup_logger():
    log_type = "console"
    log_configurations.get(log_type, file_logger)()


setup_logger()

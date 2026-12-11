
import logging
import sys

class ColoredFormatter(logging.Formatter):

    COLORS = {
        "DEBUG": "\033[94m",     # Blue
        "INFO": "\033[92m",      # Green
        "WARNING": "\033[93m",   # Yellow
        "ERROR": "\033[91m",     # Red
        "CRITICAL": "\033[95m",  # Purple
    }

    RESET = "\033[0m"

    def format(self, record):
        color = self.COLORS.get(record.levelname, self.RESET)

        original_levelname = record.levelname
        record.levelname = f"{color}{original_levelname}{self.RESET}"

        formatted_message = super().format(record)

        record.levelname = original_levelname

        return formatted_message


def setup_logging():

    logger = logging.getLogger("bank_etl")
    logger.setLevel(logging.DEBUG)

    if logger.handlers:
        return logger

    # Console handler with colours
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG)

    console_format = ColoredFormatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    )

    console_handler.setFormatter(console_format)

    # File handler without colours
    file_handler = logging.FileHandler("configerror.log")
    file_handler.setLevel(logging.DEBUG)

    file_format = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    )

    file_handler.setFormatter(file_format)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger

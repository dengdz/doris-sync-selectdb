import logging
import traceback


def get_logger():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s"
    )

    return logging.getLogger("doris_migrate")


def log_exception(logger, msg, exc=None):
    logger.error(f"{msg}\n{traceback.format_exc()}")

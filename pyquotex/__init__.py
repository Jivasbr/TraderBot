"""A python wrapper for Quotex API."""
import logging

# Exporta a classe Quotex corretamente
from .stable_api import Quotex


def _prepare_logging():
    """Prepare logger for module Quotex API."""
    logger = logging.getLogger(__name__)
    logger.addHandler(logging.NullHandler())

    websocket_logger = logging.getLogger("websocket")
    websocket_logger.setLevel(logging.DEBUG)
    websocket_logger.addHandler(logging.NullHandler())


_prepare_logging()

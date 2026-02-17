"""
Centralized logging service for the application.

This module provides a reusable logging configuration that can be used
throughout the project. It supports console and file logging with
customizable formats and levels.

Usage:
    from app.services.log import get_logger

    logger = get_logger(__name__)
    logger.info("This is an info message")
    logger.error("This is an error message")
"""

import logging
import os
import sys
from pathlib import Path
from typing import Optional


class LogService:
    """Centralized logging service with configurable output and formatting."""

    _instance = None
    _loggers = {}
    _initialized = False

    def __new__(cls):
        """Singleton pattern to ensure only one logging configuration."""
        if cls._instance is None:
            cls._instance = super(LogService, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize the logging service (only once)."""
        if not self._initialized:
            self._setup_logging()
            LogService._initialized = True

    def _setup_logging(self):
        """Configure the base logging settings."""
        # Get log level from environment or default to INFO
        log_level_name = os.getenv("LOG_LEVEL", "INFO").upper()
        self.log_level = getattr(logging, log_level_name, logging.INFO)

        # Get log directory from environment or default to 'logs'
        log_dir = os.getenv("LOG_DIR", "logs")
        self.log_dir = Path(log_dir)

        # Create log directory if it doesn't exist
        if not self.log_dir.exists():
            self.log_dir.mkdir(parents=True, exist_ok=True)

        # Configure log format
        self.console_format = os.getenv(
            "LOG_FORMAT",
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        self.file_format = os.getenv(
            "LOG_FILE_FORMAT",
            "%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s"
        )
        self.date_format = "%Y-%m-%d %H:%M:%S"

    def get_logger(
        self,
        name: str,
        level: Optional[int] = None,
        log_to_file: bool = True,
        log_to_console: bool = True,
    ) -> logging.Logger:
        """
        Get or create a logger with the specified name.

        Args:
            name: Logger name (typically __name__ of the calling module)
            level: Logging level (defaults to configured level)
            log_to_file: Whether to log to a file
            log_to_console: Whether to log to console

        Returns:
            Configured logger instance

        Example:
            >>> logger = log_service.get_logger(__name__)
            >>> logger.info("Application started")
        """
        # Return existing logger if already created
        if name in self._loggers:
            return self._loggers[name]

        # Create new logger
        logger = logging.getLogger(name)
        logger.setLevel(level or self.log_level)
        logger.propagate = False

        # Remove existing handlers to avoid duplicates
        logger.handlers.clear()

        # Add console handler
        if log_to_console:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(level or self.log_level)
            console_formatter = logging.Formatter(
                self.console_format,
                datefmt=self.date_format
            )
            console_handler.setFormatter(console_formatter)
            logger.addHandler(console_handler)

        # Add file handler
        if log_to_file:
            log_file = self.log_dir / f"{name.replace('.', '_')}.log"
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setLevel(level or self.log_level)
            file_formatter = logging.Formatter(
                self.file_format,
                datefmt=self.date_format
            )
            file_handler.setFormatter(file_formatter)
            logger.addHandler(file_handler)

        # Store logger
        self._loggers[name] = logger
        return logger

    def get_app_logger(
        self,
        log_to_file: bool = True,
        log_to_console: bool = True
    ) -> logging.Logger:
        """
        Get the main application logger.

        Args:
            log_to_file: Whether to log to a file
            log_to_console: Whether to log to console

        Returns:
            Main application logger
        """
        return self.get_logger(
            "app",
            log_to_file=log_to_file,
            log_to_console=log_to_console
        )

    def set_level(self, level: int):
        """
        Set the logging level for all existing loggers.

        Args:
            level: New logging level (e.g., logging.DEBUG, logging.INFO)
        """
        self.log_level = level
        for logger in self._loggers.values():
            logger.setLevel(level)
            for handler in logger.handlers:
                handler.setLevel(level)

    def disable_file_logging(self):
        """Disable file logging for all loggers."""
        for logger in self._loggers.values():
            for handler in logger.handlers[:]:
                if isinstance(handler, logging.FileHandler):
                    logger.removeHandler(handler)
                    handler.close()

    def disable_console_logging(self):
        """Disable console logging for all loggers."""
        for logger in self._loggers.values():
            for handler in logger.handlers[:]:
                if isinstance(handler, logging.StreamHandler):
                    logger.removeHandler(handler)
                    handler.close()


# Global instance
_log_service = LogService()


def get_logger(
    name: str,
    level: Optional[int] = None,
    log_to_file: bool = True,
    log_to_console: bool = True,
) -> logging.Logger:
    """
    Get a logger instance with the specified name.

    This is the main function to use for getting loggers throughout the application.

    Args:
        name: Logger name (use __name__ for automatic module naming)
        level: Optional logging level override
        log_to_file: Whether to log to files (default: True)
        log_to_console: Whether to log to console (default: True)

    Returns:
        Configured logger instance

    Example:
        >>> from app.services.log import get_logger
        >>> logger = get_logger(__name__)
        >>> logger.info("Started processing")
        >>> logger.warning("Low memory")
        >>> logger.error("Failed to connect", exc_info=True)
    """
    return _log_service.get_logger(
        name,
        level=level,
        log_to_file=log_to_file,
        log_to_console=log_to_console
    )


def get_app_logger() -> logging.Logger:
    """
    Get the main application logger.

    Returns:
        Main application logger

    Example:
        >>> from app.services.log import get_app_logger
        >>> logger = get_app_logger()
        >>> logger.info("Application started")
    """
    return _log_service.get_app_logger()


def set_log_level(level: int):
    """
    Set the logging level for all loggers.

    Args:
        level: Logging level (logging.DEBUG, logging.INFO, etc.)

    Example:
        >>> from app.services.log import set_log_level
        >>> import logging
        >>> set_log_level(logging.DEBUG)
    """
    _log_service.set_level(level)


def disable_file_logging():
    """
    Disable file logging for all loggers.

    Example:
        >>> from app.services.log import disable_file_logging
        >>> disable_file_logging()
    """
    _log_service.disable_file_logging()


def disable_console_logging():
    """
    Disable console logging for all loggers.

    Example:
        >>> from app.services.log import disable_console_logging
        >>> disable_console_logging()
    """
    _log_service.disable_console_logging()


# Convenience logger for quick usage
logger = get_logger("app.services.log")

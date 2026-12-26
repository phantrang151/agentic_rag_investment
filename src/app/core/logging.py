import logging

from app.core.context import current_context


class AppLogFormatter(logging.Formatter):
    """The one log format of the application: adds the IDs of the current request."""

    def __init__(self) -> None:
        super().__init__(
            fmt="%(asctime)s %(levelname)s %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

    def formatMessage(self, record: logging.LogRecord) -> str:
        line = super().formatMessage(record)
        ids = [f"{name}={value}" for name, value in vars(current_context()).items() if value]
        return f"{line} [{' '.join(ids)}]" if ids else line


def configure_logging(level: str) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(AppLogFormatter())
    logging.basicConfig(level=level, handlers=[handler], force=True)

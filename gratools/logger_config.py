import logging
import logging.config
import queue
import threading
from pathlib import Path
from rich.logging import RichHandler
from rich.traceback import install
import sys
from rich.console import Console

# Create a shared console and use it in RichHandler
shared_console = Console(record=True)

# Define colors for different log levels
available_colors = ['black', 'red', 'green', 'yellow', 'blue', 'magenta', 'cyan', 'white',
                     'bright_black', 'bright_red', 'bright_green', 'bright_yellow', 'bright_blue', 'bright_magenta', 'bright_cyan', 'bright_white']

class MyRichLogHandler(RichHandler):
    """
    Custom RichHandler for logging with enhanced features.

    This handler processes log records in a separate thread to avoid blocking the main thread.
    It also stops the program if an ERROR or higher level log record is encountered.

    Attributes
    ----------
    running : bool
        Flag to indicate if the handler is running.
    queue : queue.Queue
        Queue to hold log records.
    worker : threading.Thread
        Thread to process log records from the queue.
    """
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.running = True
        self.queue = queue.Queue()
        self.worker = threading.Thread(target=self.handle_records)
        self.worker.daemon = True
        self.worker.start()

    def _handle_queue(self):
        """
        Handle log records from the queue.

        This method tries to get a log record from the queue and emits it using the superclass's emit method.
        If the queue is empty, it returns False.

        Returns
        -------
        bool
            True if a log record was handled, False otherwise.
        """
        try:
            record = self.queue.get(True, 0.05)
            super().emit(record)
            self.queue.task_done()
            return True
        except queue.Empty:
            return False

    def handle_records(self):
        """
        Continuously handle log records from the queue.

        This method runs in a separate thread and continuously processes log records from the queue
        until the handler is stopped.
        """
        while self.running:
            self._handle_queue()

        while self._handle_queue():
            pass

    def emit(self, record: logging.LogRecord) -> None:
        """
        Emit a log record.

        This method puts the log record into the queue. If the log level is ERROR or higher,
        it stops the program.

        Parameters
        ----------
        record : logging.LogRecord
            The log record to emit.
        """
        self.queue.put(record)
        # If the log level is ERROR or higher, stop the program
        if record.levelno >= logging.ERROR:
            sys.exit(1)

    def close(self) -> None:
        """
        Close the handler.

        This method stops the worker thread and waits for it to finish processing any remaining log records.
        """
        self.running = False
        self.worker.join()
        return super().close()

def configure_logger(name, log_path, verbosity):
    """
    Configure the logger with the specified name, log path, and verbosity level.

    Parameters
    ----------
    name : str
        The name of the logger.
    log_path : str
        The path where the log files will be stored.
    verbosity : str
        The verbosity level of the logger (e.g., 'DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL').

    Returns
    -------
    logging.Logger
        The configured logger.
    """
    # Define the base path for log files
    basenameLog = Path(log_path).joinpath(f"{name}_log")
    verbosity = verbosity.upper()
    debug = False
    if verbosity == 'DEBUG':
        debug = True
        # Install rich.traceback to enhance exceptions if necessary
        install(show_locals=True)

    # Standard formatter for log files
    standard_formatter = logging.Formatter(
        fmt=f'%(asctime)s | {"%(name)-8s | %(funcName)-22s |" if debug else ""} %(levelname)-8s | %(message)s',
        datefmt='%m-%d %H:%M'
    )

    # Create a custom RichHandler
    rich_handler = MyRichLogHandler(
        rich_tracebacks=True if debug else False,
        markup=True,
        show_time=False,
        show_level=False,
        show_path=True if debug else False,
        console=shared_console
    )
    # Minimal formatter for RichHandler (Rich handles the rest)
    rich_handler.setFormatter(standard_formatter)

    # Configure other handlers
    log_file_handler = logging.FileHandler(f"{basenameLog}.o", mode='w')
    log_file_handler.setFormatter(standard_formatter)
    log_file_handler.setLevel(verbosity)

    error_file_handler = logging.FileHandler(f"{basenameLog}.e", mode='w')
    error_file_handler.setFormatter(standard_formatter)
    error_file_handler.setLevel('WARNING')

    # Configure the main logger
    logger = logging.getLogger(name)
    logger.setLevel(verbosity)
    logger.addHandler(rich_handler)
    logger.addHandler(log_file_handler)
    logger.addHandler(error_file_handler)

    return logger

def update_logger_file_paths(logger, new_log_path, name):
    """
    Update the file paths for the logger's file handlers.

    Parameters
    ----------
    logger : logging.Logger
        The logger whose file handlers need to be updated.
    new_log_path : str
        The new path where the log files will be stored.
    name : str
        The name of the logger.
    """
    basenameLog = Path(new_log_path).joinpath(f"{name}_log")

    # Replace existing file handlers with new ones
    for handler in logger.handlers:
        if isinstance(handler, logging.FileHandler):
            if handler.level == logging.WARNING:
                new_handler = logging.FileHandler(f"{basenameLog}.e", mode='w')
            else:
                new_handler = logging.FileHandler(f"{basenameLog}.o", mode='w')
            new_handler.setFormatter(handler.formatter)
            new_handler.setLevel(handler.level)
            logger.removeHandler(handler)
            logger.addHandler(new_handler)

# Example usage
if __name__ == "__main__":
    logger = configure_logger('my_logger', '.', 'DEBUG')
    logger.info("Hello, world!")
    logger.debug("This is a debug message")
    try:
        # Code that may generate an exception
        1 / 0
    except Exception as e:
        logger.error("An error occurred", exc_info=True)

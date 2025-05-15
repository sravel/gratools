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
available_colors = [
    'black', 'red', 'green', 'yellow', 'blue', 'magenta', 'cyan', 'white',
    'bright_black', 'bright_red', 'bright_green', 'bright_yellow', 'bright_blue',
    'bright_magenta', 'bright_cyan', 'bright_white'
]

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
        self.critical_error_occurred = False

    def _handle_queue(self) -> bool:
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

    def handle_records(self) -> None:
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
            self.critical_error_occurred = True
            self.stop_processing()
            sys.exit(1)

    def stop_processing(self) -> None:
        """Stop the log processing thread."""
        self.running = False
        self.worker.join()

    def close(self) -> None:
        """
        Close the handler.

        This method stops the worker thread and waits for it to finish processing any remaining log records.
        """
        self.stop_processing()
        super().close()

def configure_logger(name: str, log_path: str, verbosity: str, suffix: str = "") -> logging.Logger:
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
    suffix : str, optional
        An optional suffix to add to the log file name.

    Returns
    -------
    logging.Logger
        The configured logger.
    """
    # Define the base path for log files
    basename_log = Path(log_path) / f"{name}{suffix}_log"
    verbosity = verbosity.upper()
    debug = verbosity == 'DEBUG'

    if debug:
        # Install rich.traceback to enhance exceptions if necessary
        install(show_locals=True)

    # Standard formatter for log files
    standard_formatter = logging.Formatter(
        fmt=f'%(asctime)s | {"%(name)-8s | %(funcName)-22s |" if debug else ""} %(levelname)-8s | %(message)s',
        datefmt='%m-%d %H:%M'
    )

    # Create a custom RichHandler
    rich_handler = MyRichLogHandler(
        rich_tracebacks=debug,
        markup=True,
        show_time=False,
        show_level=False,
        show_path=debug,
        console=shared_console
    )
    # Minimal formatter for RichHandler (Rich handles the rest)
    rich_handler.setFormatter(standard_formatter)

    # Configure other handlers
    log_file_handler = logging.FileHandler(f"{basename_log}.o", mode='w')
    log_file_handler.setFormatter(standard_formatter)
    log_file_handler.setLevel(verbosity)

    error_file_handler = logging.FileHandler(f"{basename_log}.e", mode='w')
    error_file_handler.setFormatter(standard_formatter)
    error_file_handler.setLevel('WARNING')

    # Configure the main logger
    logger = logging.getLogger(name)
    logger.setLevel(verbosity)
    logger.addHandler(log_file_handler)
    logger.addHandler(error_file_handler)
    logger.addHandler(rich_handler)
    logger.propagate = False  # Ensure no propagation

    return logger

def update_logger_suffix(logger: logging.Logger, new_suffix: str) -> logging.Logger:
    """
    Update the logger by replacing the existing FileHandler with a new one that
    writes to a file with the new suffix. Previous messages are copied to the new file.

    Parameters
    ----------
    logger : logging.Logger
        The logger whose FileHandler will be replaced.
    new_suffix : str
        The new suffix to add to the log file name.

    Returns
    -------
    logging.Logger
        The updated logger with the new FileHandler.
    """
    for handler in logger.handlers[:]:
        if isinstance(handler, logging.FileHandler):
            handler.flush()
            handler.close()
            old_log_file = Path(handler.baseFilename)

            parent_dir = old_log_file.parent
            base_name = old_log_file.stem
            extension = old_log_file.suffix
            new_log_file = parent_dir / f"{base_name}{new_suffix}{extension}"

            if old_log_file.exists():
                with open(old_log_file, 'r', encoding='utf-8') as src:
                    content = src.read()
                with open(new_log_file, 'w', encoding='utf-8') as dst:
                    dst.write(content)

            logger.removeHandler(handler)

            new_handler = logging.FileHandler(new_log_file, mode='a', encoding='utf-8')
            new_handler.setFormatter(handler.formatter)
            new_handler.setLevel(handler.level)
            logger.addHandler(new_handler)

            old_log_file.unlink(missing_ok=True)

    return logger

# Example usage
if __name__ == "__main__":
    logger = configure_logger("GraTools", "/shared/ifbstor1/projects/glp701/sandbox/gratools/nina/", "DEBUG")
    logger.info("Output files were written to: /shared/ifbstor1/projects/glp701/sandbox/gratools/nina/GraTools-output_all_test")
    logger.debug("TEST debug")
    logger.warning("TEST warning")
    logger.error("TEST error")
    logger.critical("TEST critical")

import logging
import logging.config
import queue
import threading
from dataclasses import dataclass
from pathlib import Path
from rich.logging import RichHandler
from rich.traceback import install
import sys
from rich.console import Console

# Create a shared console and use it in RichHandler
shared_console = Console(record=True)

# Définir des couleurs pour les différents niveaux de log
available_colors = ['black', 'red', 'green', 'yellow', 'blue', 'magenta', 'cyan', 'white',
                    'bright_black', 'bright_red', 'bright_green', 'bright_yellow', 'bright_blue', 'bright_magenta', 'bright_cyan', 'bright_white']


class MyRichLogHandler(RichHandler):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.running = True
        self.queue = queue.Queue()
        self.worker = threading.Thread(target=self.handle_records)
        self.worker.daemon = True
        self.worker.start()

    def _handle_queue(self):
        try:
            record = self.queue.get(True, 0.05)
            super().emit(record)
            self.queue.task_done()
            return True
        except queue.Empty:
            return False

    def handle_records(self):
        while self.running:
            self._handle_queue()

        while self._handle_queue():
            pass

    def emit(self, record: logging.LogRecord) -> None:
        self.queue.put(record)
        # Si le niveau de log est ERROR ou supérieur, arrêter le programme
        if record.levelno >= logging.ERROR:
            sys.exit(1)

    def close(self) -> None:
        self.running = False
        self.worker.join()
        return super().close()


def configure_logger(name, log_path, verbosity):
    # Définir le chemin de base pour les fichiers de log
    basenameLog = Path(log_path).joinpath(f"{name}_log")
    verbosity = verbosity.upper()
    debug = False
    if verbosity == 'DEBUG':
        debug = True
        # Installer rich.traceback pour enrichir les exceptions si nécessaire
        install(show_locals=True)

    # Formatter standard pour les fichiers de log
    standard_formatter = logging.Formatter(
        fmt=f'%(asctime)s | {"%(name)-8s | %(funcName)-22s |" if debug else ""} %(levelname)-8s | %(message)s',
        datefmt='%m-%d %H:%M'
    )

    # Créer un RichHandler personnalisé
    rich_handler = MyRichLogHandler(
        rich_tracebacks=True if debug else False,
        markup=True,
        show_time=False,
        show_level=False,
        show_path=True if debug else False,
        console = shared_console
    )
    # Formatter minimal pour RichHandler (Rich gère le reste)
    rich_handler.setFormatter(standard_formatter)

    # Configurer les autres gestionnaires
    log_file_handler = logging.FileHandler(f"{basenameLog}.o", mode='w')
    log_file_handler.setFormatter(standard_formatter)
    log_file_handler.setLevel(verbosity)

    error_file_handler = logging.FileHandler(f"{basenameLog}.e", mode='w')
    error_file_handler.setFormatter(standard_formatter)
    error_file_handler.setLevel('WARNING')

    # Configurer le logger principal
    logger = logging.getLogger(name)
    logger.setLevel(verbosity)
    logger.addHandler(rich_handler)
    logger.addHandler(log_file_handler)
    logger.addHandler(error_file_handler)

    return logger


def update_logger_file_paths(lqogger, new_log_path, name):
    basenameLog = Path(new_log_path).joinpath(f"{name}_log")

    # Remplacer les gestionnaires de fichiers existants par de nouveaux gestionnaires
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


# Exemple d'utilisation
if __name__ == "__main__":
    logger = configure_logger('my_logger', '.', 'DEBUG')
    logger.info("Hello, world!")
    logger.debug("This is a debug message")
    try:
        # Code qui peut générer une exception
        1 / 0
    except Exception as e:
        logger.error("An error occurred", exc_info=True)

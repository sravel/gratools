from functools import wraps
from cloup import option_group, option
import click
from pathlib import Path

LOG_LEVELS = ['DEBUG', 'INFO', 'ERROR']

# warning suffix need keep on end option
option_GFA = [    option('--gfa', '-g', type=click.Path(exists=True, readable=True, resolve_path=True, path_type=Path),
                         required=True, help='Path to the GFA file (gfa or .gfa.gz).'),
                  option('--outdir', '-o', type=click.Path(writable=True, resolve_path=True), default=None,
                         required=False, help='The path to create Gratools output directory call GraTools-output_{gfa_name}. Defaults to gfa_path'),
                  option('--suffix', '-su', default='', type=str,
                         required=False, help='Suffix added to output filename.'),
                  ]

def common_options_decorator(func):
    """A decorator to apply all common option groups."""
    @option_group("Performance Options",
                  option('--threads', '-t', type=int, default=1,
                         required=False, help='Number of threads to use.'),
                  )
    @option_group("Logging Options",
                  option('--verbosity', '-vv', default='INFO', type=click.Choice(LOG_LEVELS, case_sensitive=False),
                         required=False, help='Log verbosity level.'),
                  option('--log-path', '-log', default=None, type=click.Path(writable=True, resolve_path=True),
                         required=False, help='Directory path of log files.'),
                  )
    @wraps(func)
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)

    return wrapper
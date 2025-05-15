from functools import wraps
from pathlib import Path
import click
from cloup import option_group, option

LOG_LEVELS = ['DEBUG', 'INFO', 'ERROR']

# Define common options for the GFA command-line interface
option_GFA = [
    option(
        '--gfa', '-g',
        type=click.Path(exists=True, readable=True, resolve_path=True, path_type=Path),
        required=True,
        help='Path to the GFA file (gfa or .gfa.gz).'
    ),
    option(
        '--outdir', '-o',
        type=click.Path(writable=True, resolve_path=True),
        default=None,
        required=False,
        help='The path to create Gratools output directory called GraTools-output_{gfa_name}. Defaults to gfa_path.'
    ),
    option(
        '--suffix', '-su',
        default='',
        type=str,
        required=False,
        help='Suffix added to output filename.'
    ), # need to keep on the end
]

def common_options_decorator(func) -> callable:
    """
    A decorator to apply all common option groups to a command-line function.

    Args:
        func (callable): The function to decorate.

    Returns:
        callable: The decorated function with added options.
    """
    @option_group("Performance Options",
                  option('--threads', '-t', type=int, default=1,
                         required=False, help='Number of threads to use.'))
    @option_group("Logging Options",
                  option('--verbosity', '-vv', default='INFO',
                         type=click.Choice(LOG_LEVELS, case_sensitive=False),
                         required=False, help='Log verbosity level.'),
                  option('--log-path', '-l', default=None,
                         type=click.Path(writable=True, resolve_path=True),
                         required=False, help='Directory path of log files.'))
    @wraps(func)
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)

    return wrapper
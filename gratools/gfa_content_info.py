from cloup import command, option_group, option
from .common_decorators import option_GFA, common_options_decorator
from .Gratools import Gratools
import click
from .useful_function import CustomCommand

@command(
    "list_samples",
    cls=CustomCommand,
    short_help="Lists samples available in a GFA file",
    help="""
    Lists samples available in a GFA file.
    For more details, see the full documentation:
    https://gratools.readthedocs.io/en/latest/commands/list_samples.html
    """,
    no_args_is_help=True
)
@option_group(
    "List samples Options",
    *option_GFA[:-1],
    option(
        '--save/--no-save',
        is_flag=True,
        default=False,
        show_default=True,
        help='Save the sample list to a file.'
    )
)
@common_options_decorator
@click.pass_context
def list_samples(ctx, **kwargs) -> None:
    """
    Command to list samples available in a GFA file.

    Args:
        ctx: Click context containing command-line arguments.
        **kwargs: Additional keyword arguments.
    """
    gratools = Gratools(
        gfa_path=kwargs.get('gfa'),
        threads=kwargs.get('threads'),
        outdir=kwargs.get('outdir'),
        meta=kwargs
    )
    gratools.display_sample_names()
    if kwargs.get('save'):
        gratools.save_samples()

@command(
    "list_chr",
    cls=CustomCommand,
    short_help="List chromosomes in a GFA",
    help="""
    List all chromosomes present in the specified GFA file,
    optionally with details about their start and end positions within the graph.
    For more details, see the full documentation:
    https://gratools.readthedocs.io/en/latest/commands/list_chr.html
    """,
    no_args_is_help=True
)
@option_group(
    "Chromosome Listing Options",
    *option_GFA[:-1],
    option(
        '--full/--no-full',
        is_flag=True,
        default=False,
        show_default=True,
        help="Display detailed chromosome information (start/end positions)."
    ),
    option(
        '--save/--no-save',
        is_flag=True,
        default=False,
        show_default=True,
        help='Save the chromosome list to a file.'
    )
)
@common_options_decorator
@click.pass_context
def list_chr(ctx, **kwargs) -> None:
    """
    Command to list chromosomes in a GFA file.

    Args:
        ctx: Click context containing command-line arguments.
        **kwargs: Additional keyword arguments.
    """
    gratools = Gratools(
        gfa_path=kwargs.get('gfa'),
        threads=kwargs.get('threads'),
        outdir=kwargs.get('outdir'),
        meta=kwargs
    )
    if kwargs.get('full'):
        gratools.display_full_chromosome_data()
        if kwargs.get('save'):
            gratools.save_full_chromosome_by_sample()
    else:
        gratools.display_chromosome_names()
        if kwargs.get('save'):
            gratools.save_chromosome_by_sample()

# ==========================
# STATS COMMAND
# ==========================
@command(
    "stats",
    cls=CustomCommand,
    short_help="Read GFA file and calculate some statistics",
    help="""
    Generate stats for a GFA file.
    For more details, see the full documentation:
    https://gratools.readthedocs.io/en/latest/commands/stats.html
    """,
    no_args_is_help=True
)
@option_group(
    "Stats Options",
    *option_GFA[:-2],
    option(
        '--split',
        is_flag=True,
        default=False,
        show_default=True,
        help='Splits categories into separate tables instead of consolidating them into one large table.'
    )
)
@common_options_decorator
@click.pass_context
def stats(ctx, **kwargs) -> None:
    """Command to calculate statistics for a GFA file."""
    gfa = Gratools(
        gfa_path=kwargs.get('gfa'),
        threads=kwargs.get('threads'),
        index_links=kwargs.get('index_links'),
        meta=kwargs
    )
    if kwargs.get('split'):
        gfa.display_stats_by_categories()
    else:
        gfa.display_stats()

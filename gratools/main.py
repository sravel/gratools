import click
from cloup import group, command, option_group
from .gfa_content_info import list_samples, list_chr, stats
from .gfa_extract import extract_sub_graph, get_fasta
from .gfa_analysis import core_dispensable_ratio, depth_node_stat, specific_and_shared_segments, get_segment_by_depth
from .others_cmd import shell_completion, secret_command
from .__init__ import __version__
from .useful_function import CustomGroup, CustomCommand
from .common_decorators import option_GFA, common_options_decorator
from .Gratools import Gratools

# ==========================
# MAIN COMMAND GROUP
# ==========================
@group(
    name="gratools",
    cls=CustomGroup,
    help="A tool for analyzing and manipulating pangenome graphs",
    invoke_without_command=True,
    no_args_is_help=True
)
@click.version_option(__version__, "-v", "--version", message="%(prog)s, version %(version)s")
@click.pass_context
def main_command(ctx) -> None:
    """Main command group for Gratools."""
    pass

# ==========================
# INDEX COMMAND
# ==========================
@command(
    "index",
    cls=CustomCommand,
    short_help="Read GFA file and convert to files for Gratools request",
    help="""
    Generate BAM, BED files index to reduce time request of GraTools command.
    For more details, see the full documentation:
    https://gratools.readthedocs.io/en/latest/commands/index.html
    """,
    no_args_is_help=True
)
@option_group("Index Options", *option_GFA[:-2])
@common_options_decorator
@click.pass_context
def index(ctx, **kwargs) -> None:
    """Command to index GFA files for Gratools."""
    Gratools(
        gfa_path=kwargs.get('gfa'),
        threads=kwargs.get('threads'),
        meta=kwargs
    )


# ==========================
# SECTIONS AND REGISTRY
# ==========================
main_command.section('GFA content info', list_samples, list_chr, stats)
main_command.section('GFA extract', extract_sub_graph, get_fasta)
main_command.section('GFA analysis', core_dispensable_ratio, depth_node_stat, specific_and_shared_segments, get_segment_by_depth)
main_command.add_command(index)
main_command.add_command(shell_completion)
main_command.add_command(secret_command)

if __name__ == "__main__":
    main_command()

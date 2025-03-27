import click
from cloup import group
from .gfa_content_info import list_samples, list_chr
from .gfa_extract import extract_sub_graph, get_fasta
from .gfa_analysis import core_dispensable_ratio, depth_node_stat, specific_and_shared_segments, get_segment_by_depth
from .others_cmd import shell_completion, secret_command
from .__init__ import __version__
from .useful_function import CustomGroup


# ==========================
# MAIN COMMAND GROUP
# ==========================
@group(name="gratools", cls=CustomGroup, help="A tool for analyzing and manipulating pangenome graphs",
       invoke_without_command=True, no_args_is_help=True)
@click.version_option(__version__, "-v", "--version", message="%(prog)s, version %(version)s")
@click.pass_context
def main_command(ctx):
    pass

# ==========================
# SECTIONS AND REGISTRY
# ==========================
main_command.section('GFA content info', list_samples, list_chr)
main_command.section('GFA extract', extract_sub_graph, get_fasta)
main_command.section('GFA analysis', core_dispensable_ratio, depth_node_stat, specific_and_shared_segments, get_segment_by_depth)
main_command.add_command(shell_completion)
main_command.add_command(secret_command)

if __name__ == "__main__":
    main_command()

from cloup import command, option_group, option
from cloup.constraints import ErrorFmt, RequireAtLeast
from .common_decorators import option_GFA, common_options_decorator
from .Gratools import Gratools
import click
from .useful_function import CustomCommand
from pathlib import Path
from functools import wraps

mutually_exclusive_fasta = RequireAtLeast(0).rephrased(
    help="""The get_fasta command cannot be used with both '--samples_list' and '--all_samples' at the same time.
            If neither option is provided, the command will extract sequences only for the sample specified with '--sample.'""",
    error=f'The following parameters are mutually exclusive:\n{ErrorFmt.param_list}'
)

def common_extract_decorator(func):
    """A decorator to apply all common option groups."""

    @option_group("Extraction Options",
                  *option_GFA,
                  option('--sample', '-sn', type=str, required=True, help='Name of the sample to extract.'),
                  option('--chr', '-c', type=str, required=True, help='Name of the chromosome to extract.'),
                  option('--start', '-s', type=click.IntRange(0, None), default=0, show_default=True,
                         help='Start position on the chromosome.'),
                  option('--end', '-e', type=click.IntRange(1, None), help='End position on the chromosome.(default=length of chromosome)'),
                  option('--merge', '-d', type=click.IntRange(-1, None), default=-1,
                         help='Controlling how close two regions must be in order to merge. if -1 use 10% of len. cf https://bedtools.readthedocs.io/en/latest/content/tools/merge.html#d-controlling-how-close-two-features-must-be-in-order-to-merge'),
                  mutually_exclusive_fasta(
                      option('--samples_list', '-l',
                             type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True,
                                             path_type=Path),
                             help='Path to a file with a list of samples (one sample per line). This option is mutually exclusive with --all_samples.'),
                      option('--all_samples', is_flag=True, default=False, show_default=True,
                             help='Use all samples in the graph. This option is mutually exclusive with --samples_list.')
                  )
                  )
    @wraps(func)
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)

    return wrapper


@command("extract_sub_graph", cls=CustomCommand,
         short_help="Extract a subgraph from a GFA",
         help="""Extract a specific region of the graph based on sample, chromosome, and start/end coordinates.
                 The extracted subgraph can be saved as a new GFA file, and optionally a corresponding FASTA file can be generated.
                 For more details, see the full documentation:
                 https://gratools.readthedocs.io/en/latest/commands/extract_sub_graph.html""",
         no_args_is_help=True)
@common_extract_decorator
@option_group("Subgraph Extraction Options",
              option('--build_fasta/--no-build_fasta', is_flag=True, default=False, show_default=True,
                     help='Generate a FASTA file from the extracted subgraph.'))
@common_options_decorator
@click.pass_context
def extract_sub_graph(ctx, **kwargs):
    gratools = Gratools(gfa_path=kwargs.get('gfa'),
                        threads=kwargs.get('threads'),
                        outdir=kwargs.get('outdir'),
                        suffix=kwargs.get('suffix'),
                        sample_name_query=kwargs.get('sample'),
                        chromosome_query=kwargs.get('chr'),
                        start_query=kwargs.get('start'),
                        stop_query=kwargs.get('end'),
                        merge=kwargs.get('merge'),
                        meta=kwargs
                        )
    gratools.extract_sub_graph(samples_list_path=kwargs.get('samples_list'), build_fasta=kwargs.get('build_fasta'), all_samples=kwargs.get('all_samples'))
    if kwargs.get('build_fasta'):
        gratools.generate_fasta()

@command("get_fasta", cls=CustomCommand,
         short_help="Extracts a specific sequence region (fasta format)",
         help="""Extracts a specific sequence region across all individuals in a graph based on coordinates provided for a linear genome (included in the graph).
                 For more details, see the full documentation:
                 https://gratools.readthedocs.io/en/latest/commands/get_fasta.html""",
         no_args_is_help=True,
         show_constraints=True)
@common_extract_decorator
@common_options_decorator
@click.pass_context
def get_fasta(ctx, **kwargs):
    gratools = Gratools(gfa_path=kwargs.get('gfa'),
                        threads=kwargs.get('threads'),
                        outdir=kwargs.get('outdir'),
                        sample_name_query=kwargs.get('sample'),
                        chromosome_query=kwargs.get('chr'),
                        start_query=kwargs.get('start'),
                        stop_query=kwargs.get('end'),
                        merge=kwargs.get('merge'),
                        meta=kwargs
                        )
    gratools.extract_sub_graph(samples_list_path=kwargs.get('samples_list'), build_fasta=True, all_samples=kwargs.get('all_samples'))
    gratools.generate_fasta()

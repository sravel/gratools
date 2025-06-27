from cloup import command, option_group, option
from .common_decorators import option_GFA, common_options_decorator
from .Gratools import Gratools
import click
from .useful_function import CustomCommand
from pathlib import Path
from .useful_function import validate_percentage_or_int

@command("core_dispensable_ratio", cls=CustomCommand,
         short_help="Displays the ratio of core and dispensable segments",
         help="""Give the ratio information about the core segments (shared by a large proportion of individuals)
                 and the dispensable segments (specific to individuals).
                 For more details, see the full documentation:
                 https://gratools.readthedocs.io/en/latest/commands/core_dispensable_ratio.html""",
         no_args_is_help=True)
@option_group("Core_dispensable_ratio Options",
              *option_GFA,
              option('--input_as_number/--input_as_percentage', is_flag=True, required=True, help='Select input mode for shared min and specific max'),
              option('--shared_samples_min', '-sh', callback=validate_percentage_or_int, default=None, required=True,
                     show_default=True, help='Minimum number or percentage of samples sharing a segment (determines the core).'),
              option('--specific_samples_max', '-sp', callback=validate_percentage_or_int, default=None, required=True,
                     show_default=True, help='Maximum number or percentage of samples sharing a segment (determines the dispensable).'),
              option('--filter_len', '-f', type=int, default=0, show_default=True, help='Minimum segment length'))
@common_options_decorator
@click.pass_context
def core_dispensable_ratio(ctx, **kwargs):
    gratools = Gratools(gfa_path=kwargs.get('gfa'),
                        threads=kwargs.get('threads'),
                        outdir=kwargs.get('outdir'),
                        meta=kwargs
                        )
    gratools.core_dispensable_ratio(input_as_number=kwargs.get('input_as_number') ,shared_min=kwargs.get('shared_samples_min'), specific_max=kwargs.get('specific_samples_max'),
                           filter_len=kwargs.get('filter_len'))

@command("depth_nodes_stat", cls=CustomCommand,
         short_help="Display statistics about the node depth",
         help="""Analyzes node sharing across samples by returning a table with the number of nodes
                 by their depth in the graph. Two columns display the same information but only on the nodes
                 that are longer than the length filter (-f).
                 For more details, see the full documentation:
                 https://gratools.readthedocs.io/en/latest/commands/depth_nodes_stat.html""",
         no_args_is_help=True)
@option_group("Depth_nodes_stat Options",
              *option_GFA,
              option('--filter_len', '-f', type=int, default=0, show_default=True, help='Minimum node length'))
@common_options_decorator
@click.pass_context
def depth_node_stat(ctx, **kwargs):
    gratools = Gratools(gfa_path=kwargs.get('gfa'),
                        threads=kwargs.get('threads'),
                        outdir=kwargs.get('outdir'),
                        meta=kwargs
                        )
    gratools.depth_nodes_stat(filter_len=kwargs.get('filter_len'))

@command("specific_groups_sample", cls=CustomCommand,
         short_help="Shared and specific nodes",
         help="""Compares segments between two groups of samples.
                 Identifies shared and specific segments for each group.
                 For more details, see the full documentation:
                 https://gratools.readthedocs.io/en/latest/commands/specific_groups_sample.html""",
         no_args_is_help=True)
@option_group("specific_groups_sample Options",
              *option_GFA[:-1],
              option('--sample_list_a_path', '-sa',
                     type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True, path_type=Path),
                     required=True, help='File with samples list for group A'),
              option('--sample_list_b_path', '-sb',
                     type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True, path_type=Path),
                     help='File with samples list for group B'),
              option('--filter_len', '-f', type=int, default=0, show_default=True, help='Minimum segment length'),
              option('--output_csv', '-csv', is_flag=True, default=False, help='Save the specific and shared segments in a csv file.'),
              option('--suffix', '-su', default='', type=str,
                     required=True, help='Suffix added to output filename.'),
              )
@common_options_decorator
@click.pass_context
def specific_groups_sample(ctx, **kwargs):
    gratools = Gratools(gfa_path=kwargs.get('gfa'),
                        threads=kwargs.get('threads'),
                        outdir=kwargs.get('outdir'),
                        meta=kwargs,
                        suffix=kwargs.get('suffix')
                        )
    gratools.get_specific_groups_sample(sample_list_a_path=kwargs.get('sample_list_a_path'),
                                          sample_list_b_path=kwargs.get('sample_list_b_path'),
                                          filter_len=kwargs.get('filter_len'),
                                          output_csv=kwargs.get('output_csv'))

@command("get_segment_by_depth",
         short_help="List nodes shared between percentages or numbers of individuals",
         help=""" Generate a list of nodes shared between a lower and a upper percentage or number of individuals.
                  For exemple : select --input_as_percentage -low 90 -up 100 will generate the list of the core node in the graph. (all nodes shared between 90% and 100% of individuals)
                  Or --input_as_number -low 0 -up 2 will generate the list of node shared between 0, 1 and 2 individuals.
                  For more details, see the full documentation:
                    https://gratools.readthedocs.io/en/latest/commands/get_segment_by_depth.html""",
         no_args_is_help=True)
@option_group("Recovery by depth Options",
              *option_GFA,
              option('--input_as_number/--input_as_percentage', is_flag=True, required=True, help='Select input mode for the interval'),
              option('--lower_bound', '-low', callback=validate_percentage_or_int, required=True, help='Lower bound of the individual interval'),
              option('--upper_bound', '-up', callback=validate_percentage_or_int, required=True, help='Upper bound of the individual interval'),
              option('--filter_len', '-f', type=int, default=0, show_default=True, help='Minimum node length'))
@common_options_decorator
@click.pass_context
def get_segment_by_depth(ctx, **kwargs):
    gratools = Gratools(gfa_path=kwargs.get('gfa'), threads=kwargs.get('threads'),outdir=kwargs.get('outdir'),meta=kwargs)
    gratools.display_segment_by_depth(kwargs.get('input_as_number'),lower_bound=kwargs.get('lower_bound'), upper_bound=kwargs.get('upper_bound'), filter_len=kwargs.get('filter_len'))

import click
from cloup import group, command, constraint, option, option_group, Style, Context, HelpFormatter, HelpTheme, OptionGroup
from cloup.constraints import mutually_exclusive, ErrorFmt, RequireExactly
from subprocess import check_output
from pathlib import Path
from .__init__ import header_tool, __version__
from .Gratools import Gratools
from .useful_function import validate_percentage_or_int, CustomGroup, CustomCommand
from .logger_config import configure_logger, shared_console

LOG_LEVELS = ['DEBUG', 'INFO']
# Thème pour le formatage d'aide

CONTEXT_SETTINGS = Context.settings(
    help_option_names=('-h', '--help'),
    ignore_unknown_options=True,
    # parameters of Command:
    align_option_groups=True,
    align_sections=True,
    show_constraints=False,
    # parameters of HelpFormatter:
    formatter_settings=HelpFormatter.settings(
        max_width=100,
        col1_max_width=25,
        col2_min_width=60,
        indent_increment=2,
        col_spacing=1,
        row_sep=None,  # no empty line between definitions
        theme=HelpTheme.dark().with_(
            invoked_command=Style(fg='bright_yellow'),
            command_help=Style(fg='bright_cyan'),
            heading=Style(fg='green', bold=True),
            constraint=Style(fg='magenta'),
            section_help=Style(fg='red'),
            col1=Style(fg='bright_cyan'),
            col2=Style(fg='white'),
            epilog=Style(fg="bright_white", italic=True)
        )
    )
)


def common_options_decorator(func):
    """Un décorateur pour appliquer tous les groupes d'options communes."""
    return (
        option_group(
            "GFA Options",
            option('--gfa', '-g',
                   type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True, path_type=Path),
                   required=True, help='Path to the GFA file (gfa or .gfa.gz)'),
            option('--prefix', '-p', default='', type=str, show_default=True, required=False,
                   help='Prefix added to output filename'),
        )(
            option_group(
                "Performance Options",
                option('--threads', '-t', type=int, default=1, show_default=True, help='Number of threads to use'),
            )(
                option_group(
                    "Logging Options",
                    option('--verbosity', '-vv', default='INFO', type=click.Choice(LOG_LEVELS, case_sensitive=False),
                           show_default=True, help='Log verbosity level'),
                    option('--log-path', '-l', default='.',
                           type=click.Path(exists=True, file_okay=False, writable=True, resolve_path=True,
                                           path_type=Path),
                           show_default=True, help='Directory path of log files'),
                )(func)
            )
        )
    )

# Décorateur pour appliquer la configuration du logger
def configure_logging(func):
    def wrapper(ctx, *args, **kwargs):
        verbosity = ctx.params.get('verbosity', 'INFO').upper()
        log_path = ctx.params.get('log_path', Path(".").resolve())
        threads = ctx.params.get('threads', 1)
        logger = configure_logger('GraTools', log_path, verbosity)
        logger.info(f'\n{header_tool}\n\n')
        logger.info(f'Verbosity: {verbosity}')
        logger.info(f'Number of threads: {threads}')
        logger.info(f'Log file path: {log_path}')
        return func(ctx, *args, **kwargs)

    return wrapper


@group(name="gratools", cls=CustomGroup, help="A tool for analyzing and manipulating pangenome graphs",
       context_settings=CONTEXT_SETTINGS,
       invoke_without_command=True, no_args_is_help=True)
@click.version_option(__version__, "-v", "--version", message="%(prog)s, version %(version)s")
@click.pass_context
def main_command(ctx):
    pass
    # if ctx.invoked_subcommand is None:
    #     click.secho(description_tools, fg='cyan')
    #     click.echo(ctx.get_help())


@command("list_samples", cls=CustomCommand,
         short_help="Lists samples available in a GFA file ",
         help="""Lists samples available in a GFA file. 
                 For more details, see the full documentation: 
                 https://gratools.readthedocs.io/en/latest/commands/list_samples.html""",
         context_settings=CONTEXT_SETTINGS,
         no_args_is_help=True)
@common_options_decorator
@click.pass_context
@configure_logging
def list_samples(ctx, gfa, verbosity, threads, log_path, suffix):
    Gratools(gfa_path=gfa, threads=threads).display_sample_names()


@command("list_chr", cls=CustomCommand,
         short_help="List chromosomes in a GFA",
         help="""List all chromosomes present in the specified GFA file, 
         optionally with details about their start and end positions within the graph.
         For more details, see the full documentation: 
         https://gratools.readthedocs.io/en/latest/commands/list_chr.html""",
         context_settings=CONTEXT_SETTINGS)
@option_group("Chromosome Listing Options",
              option('--full/--no-full', is_flag=True, default=False, show_default=True,
                     help="Display detailed chromosome information (start/end positions)."),
              option('--save/--no-save', is_flag=True, default=False, show_default=True,
                     help='Save the chromosome list to a file.'))
@common_options_decorator
@click.pass_context
@configure_logging
def list_chr(ctx, gfa, verbosity, threads, log_path, suffix, full, save):
    gratools = Gratools(gfa_path=gfa, threads=threads)
    if full:
        gratools.display_full_chromosome_data()
        if save:
            gratools.save_full_chromosome_by_sample()
    else:
        gratools.display_chromosome_names()
        if save:
            gratools.save_chromosome_by_sample()


@command("extract_sub_graph", cls=CustomCommand,
         short_help="Extract a subgraph from a GFA",
         help="""Extract a specific region of the graph based on sample, chromosome, and start/end coordinates.
                 The extracted subgraph can be saved as a new GFA file, and optionally a corresponding FASTA file can be generated.
                 For more details, see the full documentation: 
                 https://gratools.readthedocs.io/en/latest/commands/extract_sub_graph.html""",
         context_settings=CONTEXT_SETTINGS)
@option_group("Subgraph Extraction Options",
              option('--sample', '-sn', type=str, required=True, help='Name of the sample to extract.'),
              option('--chr', '-c', type=str, required=True, help='Name of the chromosome to extract.'),
              option('--start', '-s', type=int, default=0, show_default=True, help='Start position on the chromosome.'),
              option('--end', '-e', type=int, help='End position on the chromosome.'),
              option('--samples_list', '-l',
                     type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True, path_type=Path),
                     help='Path to a file listing samples to include in the subgraph (one sample per line).'),
              option('--build_fasta/--no-build_fasta', is_flag=True, default=False, show_default=True,
                     help='Generate a FASTA file from the extracted subgraph.'))  # Grouped options here
@common_options_decorator
@click.pass_context
@configure_logging
def extract_sub_graph(ctx, gfa, verbosity, threads, log_path, suffix, sample, chr, start, end, samples_list,
                      build_fasta):
    gratools = Gratools(gfa_path=gfa, threads=threads)
    gratools.extract_sub_graph(sample_name=sample, chromosome=chr, start=start, stop=end,
                               samples_list_path=samples_list, build_fasta=build_fasta)
    gratools.concat_generate_sub_graph(suffix=suffix)
    if build_fasta:
        gratools.generate_fasta()


mutually_exclusive_fasta = RequireExactly(1).rephrased(
    help='Cannot be used with both --samples_list and --all is implicit and should not be provided if you only want sequences from one sample.',
    error=f'the following parameters are mutually exclusive:\n'
          f'{ErrorFmt.param_list}'
)


@command("get_fasta", cls=CustomCommand,
         short_help="Extracts a specific sequence region (fasta format)",
         help="""Extracts a specific sequence region across all individuals in a graph based on coordinates provided for a linear genome (included in the graph)
                 For more details, see the full documentation: 
                 https://gratools.readthedocs.io/en/latest/commands/get_fasta.html""",
         context_settings=CONTEXT_SETTINGS,
         no_args_is_help=True,
         show_constraints=True)
@option_group("Get_Fasta Options",
              option('--sample', '-sn', type=str, required=True,
                     help='Linear genome used to locate the specific sequence on the graph (eg. the corresponding nodes)'),
              option('--chr', '-c', type=str, required=True,
                     help='Name of the chromosome in the graph for the specified sample (walk)'),
              option('--start', '-s', type=int, default=0, show_default=True,
                     help='Start position on the chromosome for the specified sample'),
              option('--end', '-e', type=int,
                     help='End position on the chromosome for the specified sample. Defaults to the end of the chromosome'),
              mutually_exclusive_fasta(
                  option('--samples_list', '-l',
                         type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True, path_type=Path),
                         help='Path to a file with a list of samples (one sample per line). Mutually exclusive with --all'),
                  option('--all', is_flag=True, default=False, show_default=True,
                         help='Use all samples in the graph.')
              )
)
@common_options_decorator
@click.pass_context
@configure_logging
def get_fasta(ctx, gfa, verbosity, threads, log_path, suffix, sample, chr, start, end, samples_list, all):
    gratools = Gratools(gfa_path=gfa, threads=threads)

    if all:
        gratools.extract_sub_graph(sample_name=sample, chromosome=chr, start=start, stop=end,
                                   samples_list_path=None, build_fasta=True)
    elif samples_list is not None:
        gratools.extract_sub_graph(sample_name=sample, chromosome=chr, start=start, stop=end,
                                   samples_list_path=samples_list, build_fasta=True)
    else:
        samples_list = Path(gratools.gfa_path.parent.joinpath(f'sample.tmp').as_posix())
        with open(samples_list, 'w') as file_sample:
            file_sample.write(sample + '\n')
        gratools.extract_sub_graph(sample_name=sample, chromosome=chr, start=start, stop=end,
                                   samples_list_path=samples_list, build_fasta=True)
    gratools.generate_fasta(suffix)


@command("segments_info", cls=CustomCommand,
         short_help="Analyze segment sharing",
         help="""Analyzes segment sharing across samples.
                 Identifies shared and specific segments based on minimum and maximum sample thresholds.
                 For more details, see the full documentation: 
                 https://gratools.readthedocs.io/en/latest/commands/segments_info.html""",
         context_settings=CONTEXT_SETTINGS,
         no_args_is_help=True)
@option_group("segments_info Options",
              option('--shared_samples_min', '-sh', callback=validate_percentage_or_int, default=None, required=True,
                     show_default=True, help='Minimum number or percentage of samples sharing a segment.'),
              option('--specific_samples_max', '-sp', callback=validate_percentage_or_int, default=None, required=True,
                     show_default=True, help='Maximum number or percentage of samples sharing a specific segment.'),
              option('--filter_len', '-f', type=int, default=0, show_default=True, help='Minimum segments length'))
@common_options_decorator
@click.pass_context
@configure_logging
def segments_info(ctx, gfa, verbosity, threads, log_path, suffix, shared_samples_min, specific_samples_max, filter_len):
    gratools = Gratools(gfa_path=gfa, threads=threads)
    gratools.segments_info(shared_min=shared_samples_min, specific_max=specific_samples_max,
                           filter_len=filter_len)

@command("specific_and_shared_segments", cls=CustomCommand,
         short_help="Shared and specific nodes",
         help="""Compares segments between two groups of samples.
                 Identifies shared and specific segments for each group.
                 For more details, see the full documentation: 
                 https://gratools.readthedocs.io/en/latest/commands/specific_and_shared_segments.html""",
         context_settings=CONTEXT_SETTINGS, no_args_is_help=True)
@option_group("specific_and_shared_segments Options",
              option('--sample_list_a_path', '-s',
                     type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True, path_type=Path),
                     required=True, help='Minimum samples or percentage'),
              option('--sample_list_b_path', '-sp',
                     type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True, path_type=Path),
                     help='Maximum samples or percentage'),
              option('--filter_len', '-f', type=int, default=0, show_default=True, help='Minimum segments length'))
@common_options_decorator
@click.pass_context
@configure_logging
def specific_and_shared_segments(ctx, gfa, verbosity, threads, log_path, suffix, sample_list_a_path, sample_list_b_path,
                                 filter_len):
    gratools = Gratools(gfa_path=gfa, threads=ctx.obj['threads'])
    gratools.specific_and_shared_segments(sample_list_a_path=sample_list_a_path,
                                          sample_list_b_path=sample_list_b_path,
                                          filter_len=filter_len)

@command("recovery_by_depth", short_help="List nodes shared by a percentage of individuals", context_settings=CONTEXT_SETTINGS, no_args_is_help=True)
@option_group("Recovery by depth Options",
              option('--percent_min', '-min', callback=validate_percentage_or_int, default=1, required=False, show_default=True, help='Minimum percentage'),
              option('--percent_max', '-max', callback=validate_percentage_or_int, default=100, required=False, show_default=True, help='Maximum percentage'),
              option('--saved_file/--no_saved_file', is_flag=True, default=True, show_default=True, required=False, help='Save result to a file'))
@common_options_decorator
@click.pass_context
@configure_logging
def recovery_by_depth(ctx, gfa, verbosity, threads, log_path, suffix, percent_min, percent_max, saved_file):
    gratools = Gratools(gfa_path=gfa, threads=threads)
    gratools.display_recovery_by_depth(min_percent=percent_min, max_percent=percent_max, output_dir=saved_file)




@command("shell_completion", cls=CustomCommand,
         short_help="Generate shell completion scripts.",
         help="""Generate shell completion scripts for Bash, Zsh, or Fish. 
              This allows you to use tab completion for gratools commands and options in your shell.
              For more details, see the full documentation: 
              https://gratools.readthedocs.io/en/latest/commands/shell_completion.html""",
         context_settings=CONTEXT_SETTINGS, no_args_is_help=True)
@option('--shell', type=click.Choice(['bash', 'zsh', 'fish']), required=True,
        help='The type of shell for which to generate the completion script (bash, zsh, or fish).')
@option('--output', type=click.Path(writable=True, resolve_path=True),
        help='The output path to save the completion script. If not specified, the script will use current directory.')
def shell_completion(shell, output):
    """Generate shell completion scripts."""
    filename = Path(f'gratools-completion.{shell}')
    if output:
        filename = Path(output) / filename.name
    completion_script = check_output(f"_GRATOOLS_COMPLETE={shell}_source gratools", shell=True, text=True)

    with filename.open('w') as f:
        f.write(completion_script)

    click.echo(f"Completion script for {shell} generated: {filename}")
    click.echo(f"To enable completion, add the following line to your {shell} configuration file:")
    if shell in ['bash', 'zsh']:
        click.echo(fr"""
# Add completion for gratools
if [ -f "{filename.resolve()}" ]; then
    . "{filename.resolve()}"
fi
Then re-source your .bashrc or .zshrc
        """)
    elif shell == 'fish':
        fish_completion_path = Path.home() / '.config/fish/completions/gratools.fish'
        fish_completion_path.parent.mkdir(parents=True, exist_ok=True)
        with fish_completion_path.open('w') as f:
            f.write(completion_script)
        click.echo(f"""
        # Add completion for gratools
        The completion script has been saved to {fish_completion_path}
        """)


main_command.section(
    'GFA content info',
    list_samples,
    list_chr
)
main_command.section(
    'GFA extract',
    extract_sub_graph,
    get_fasta
)
main_command.section(
    'GFA analysis',
    segments_info,
    specific_and_shared_segments,
    recovery_by_depth
)

# Subcommands that are not assigned to a specific section
# populate the "default section"
main_command.add_command(shell_completion)

def gratools_command(ctx, func):
    try:
        func
    except Exception as e:
        ctx.obj['logger'].error(f"Error: {e}", exc_info=True)

if __name__ == "__main__":
    main_command()

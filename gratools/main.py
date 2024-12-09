import click
from cloup import group, command, option, option_group, Style, Context, HelpFormatter, HelpTheme

from subprocess import check_output
from pathlib import Path
from gratools import description_tools, Gratools, __version__
from .useful_function import validate_percentage_or_int, CustomGroup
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
        max_width=150,
        col1_max_width=35,
        col2_min_width=100,
        indent_increment=3,
        col_spacing=3,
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
            option('--suffix', '-su', default='', type=str, show_default=True, required=False,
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
        logger.info(description_tools)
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


@main_command.command("show_samples", short_help="Lists samples available in a GFA file ",
                      help="""Lists samples available in a GFA file. 
                      For more details, see the full documentation: 
                      https://gratools.readthedocs.io/en/latest/commands/show_samples.html""",
                      context_settings=CONTEXT_SETTINGS,
                      no_args_is_help=True)
@common_options_decorator
@click.pass_context
@configure_logging
def show_samples(ctx, gfa, verbosity, threads, log_path, suffix):
    Gratools(gfa_path=gfa, threads=threads).display_sample_names()


@main_command.command("show_chr", short_help="Lists chromosomes (and samples) in a GFA file",
                      help="Lists the chromosomes per samples in a GFA file",
                      context_settings=CONTEXT_SETTINGS, no_args_is_help=True)
@common_options_decorator
@click.option('--full/--no-full', is_flag=True, default=False, show_default=True,
              help='Provides detailed information, including chromosome start and end positions')
@click.option('--save/--no-save', is_flag=True, default=False, show_default=True,
              help='save to file')
@click.pass_context
@configure_logging
def show_chr(ctx, gfa, verbosity, threads, log_path, suffix, full, save):
    gratools = Gratools(gfa_path=gfa, threads=threads)
    if full:
        gratools.display_full_chromosome_data()
        if save:
            gratools.save_full_chromosome_by_sample()
    else:
        gratools.display_chromosome_names()
        if save:
            gratools.save_chromosome_by_sample()


@main_command.command("extract_sub_graph", short_help="Extract sub GFA files", context_settings=CONTEXT_SETTINGS,
                      no_args_is_help=True)
@common_options_decorator
@click.option('--sample', '-sn', type=str, required=True, help='Sample')
@click.option('--chr', '-c', type=str, required=True, help='Chromosome')
@click.option('--start', '-s', type=int, default=0, show_default=True, help='Start')
@click.option('--end', '-e', type=int, help='End')
@click.option('--samples_list', '-l',
              type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True, path_type=Path),
              help='Path to file with samples list (one per line)')
@click.option('--build_fasta/--no-build_fasta', is_flag=True, default=False, show_default=True,
              help='Build fasta file of sub graph')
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


@main_command.command("get_fasta", short_help="Extracts a specific sequence region (fasta format)",
                      help="Extracts a specific sequence region from a sample within a GFA file and saves it in a FASTA file",
                      context_settings=CONTEXT_SETTINGS,
                      no_args_is_help=True)
@common_options_decorator
@click.option('--sample', '-sn', type=str, required=True, help='Sample name used as reference genome')
@click.option('--chr', '-c', type=str, required=True, help='Chromosome name')
@click.option('--start', '-s', type=int, default=0, show_default=True, help='Start position on the reference genome')
@click.option('--end', '-e', type=int, help='End position on the reference genome')
@click.option('--samples_list', '-l',
              type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True, path_type=Path),
              help='Path to a file with a list of samples (one per line)')
@click.pass_context
@configure_logging
def get_fasta(ctx, gfa, verbosity, threads, log_path, suffix, sample, chr, start, end, samples_list):
    gratools = Gratools(gfa_path=gfa, threads=threads)
    gratools.extract_sub_graph(sample_name=sample, chromosome=chr, start=start, stop=end,
                               samples_list_path=samples_list, build_fasta=True)
    gratools.generate_fasta(suffix)


@main_command.command("segments_info", short_help="Shared and specific nodes", context_settings=CONTEXT_SETTINGS,
                      no_args_is_help=True)
@common_options_decorator
@click.option('--shared_samples_min', '-sh', callback=validate_percentage_or_int, default=None, required=True,
              show_default=True, help='Minimum samples or percentage')
@click.option('--specific_samples_max', '-sp', callback=validate_percentage_or_int, default=None, required=True,
              show_default=True, help='Maximum samples or percentage')
@click.option('--filter_len', '-f', type=int, default=0, show_default=True, help='Minimum segments length')
@click.pass_context
@configure_logging
def segments_info(ctx, gfa, verbosity, threads, log_path, suffix, shared_samples_min, specific_samples_max, filter_len):
    gratools = Gratools(gfa_path=gfa, threads=threads)
    gratools.segments_info(shared_min=shared_samples_min, specific_max=specific_samples_max,
                           filter_len=filter_len)


@main_command.command("specific_and_shared_segments", short_help="Shared and specific nodes",
                      context_settings=CONTEXT_SETTINGS, no_args_is_help=True)
@common_options_decorator
@click.option('--sample_list_a_path', '-s',
              type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True, path_type=Path),
              required=True, help='Minimum samples or percentage')
@click.option('--sample_list_b_path', '-sp',
              type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True, path_type=Path),
              help='Maximum samples or percentage')
@click.option('--filter_len', '-f', type=int, default=0, show_default=True, help='Minimum segments length')
@click.pass_context
@configure_logging
def specific_and_shared_segments(ctx, gfa, verbosity, threads, log_path, suffix, sample_list_a_path, sample_list_b_path,
                                 filter_len):
    gratools = Gratools(gfa_path=gfa, threads=ctx.obj['threads'])
    gratools.specific_and_shared_segments(sample_list_a_path=sample_list_a_path,
                                          sample_list_b_path=sample_list_b_path,
                                          filter_len=filter_len)


@main_command.command("shell_completion", short_help="Generate shell completion scripts.",
                      help="Generate shell completion scripts for Bash, Zsh, or Fish.")
@click.option('--shell', type=click.Choice(['bash', 'zsh', 'fish']), required=True,
              help='The shell to generate completion for.')
@click.option('--output', type=click.Path(writable=True, resolve_path=True),
              help='The path to save the completion script.')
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


if __name__ == "__main__":
    main_command()

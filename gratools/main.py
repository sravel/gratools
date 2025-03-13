from functools import wraps
import click
from cloup import group, command, constraint, option, option_group, Style, Context, HelpFormatter, HelpTheme, OptionGroup
from cloup.constraints import mutually_exclusive, ErrorFmt, RequireExactly, RequireAtLeast
from subprocess import check_output
from pathlib import Path
from .__init__ import header_tool, __version__
from .Gratools import Gratools
from .useful_function import validate_percentage_or_int, CustomGroup, CustomCommand
from .logger_config import configure_logger, shared_console

LOG_LEVELS = ['DEBUG', 'INFO', 'ERROR']

# ===========================
# CONTEXT & FORMATTING
# ===========================
CONTEXT_SETTINGS = Context.settings(
    help_option_names=('-h', '--help'),
    ignore_unknown_options=False,
    # Parameters of Command:
    align_option_groups=True,
    align_sections=True,
    show_constraints=True,
    # Parameters of HelpFormatter:
    formatter_settings=HelpFormatter.settings(
        max_width=100,
        col1_max_width=25,
        col2_min_width=60,
        indent_increment=2,
        col_spacing=1,
        row_sep=None,  # No empty line between definitions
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

# ==================
# COMMON DECORATORS
# ==================
def common_options_decorator(func):
    """A decorator to apply all common option groups."""

    @option_group("GFA Options",
                  option('--gfa', '-g', type=click.Path(exists=True, readable=True, resolve_path=True, path_type=Path),
                         required=True, help='Path to the GFA file (gfa or .gfa.gz).'),
                  option('--suffix', '-sf', default='', type=str,
                         required=False, help='Suffix added to output filename.'),
                  option('--outdir', '-o', type=click.Path(writable=True, resolve_path=True), default=None,
                         required=False, help='Output directory to write all gratools output files.'),
                  )
    @option_group("Performance Options",
                  option('--threads', '-t', type=int, default=1,
                         required=False, help='Number of threads to use.'),
                  )
    @option_group("Logging Options",
                  option('--verbosity', '-vv', default='INFO', type=click.Choice(LOG_LEVELS, case_sensitive=False),
                         required=False, help='Log verbosity level.'),
                  option('--log-path', '-l', default='.', type=click.Path(writable=True, resolve_path=True),
                         required=False, help='Directory path of log files.'),
                  )
    @wraps(func)
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)

    return wrapper

# Decorator to apply logger configuration
def configure_logging(func):
    @wraps(func)
    def wrapper(ctx, *args, **kwargs):
        verbosity = ctx.params.get('verbosity', 'INFO').upper()
        log_path = ctx.params.get('log_path', Path(".").resolve())
        threads = ctx.params.get('threads', 1)
        logger = configure_logger('GraTools', log_path, verbosity)
        shared_console.print(f'\n{header_tool}\n')
        logger.info(f'Verbosity: "{verbosity}"')
        logger.info(f'Number of threads: {threads}')
        logger.info(f'Log file path: {log_path}')
        return func(ctx, *args, **kwargs)

    return wrapper

# ==========================
# MAIN COMMAND GROUP
# ==========================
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

# ==========================
# COMMANDS CONTENT INFO
# ==========================
@command("list_samples", cls=CustomCommand,
         short_help="Lists samples available in a GFA file",
         help="""Lists samples available in a GFA file.
                 For more details, see the full documentation:
                 https://gratools.readthedocs.io/en/latest/commands/list_samples.html""",
         context_settings=CONTEXT_SETTINGS,
         no_args_is_help=True)
@common_options_decorator
@click.pass_context
@configure_logging
def list_samples(ctx, **kwargs):
    Gratools(gfa_path=kwargs.get('gfa'),
             threads=kwargs.get('threads'),
             outdir = kwargs.get('outdir')
             ).display_sample_names()

@command("list_chr", cls=CustomCommand,
         short_help="List chromosomes in a GFA",
         help="""List all chromosomes present in the specified GFA file,
         optionally with details about their start and end positions within the graph.
         For more details, see the full documentation:
         https://gratools.readthedocs.io/en/latest/commands/list_chr.html""",
         context_settings=CONTEXT_SETTINGS,
         no_args_is_help=True)
@option_group("Chromosome Listing Options",
              option('--full/--no-full', is_flag=True, default=False, show_default=True,
                     help="Display detailed chromosome information (start/end positions)."),
              option('--save/--no-save', is_flag=True, default=False, show_default=True,
                     help='Save the chromosome list to a file.'))
@common_options_decorator
@click.pass_context
@configure_logging
def list_chr(ctx, **kwargs):
    gratools = Gratools(gfa_path=kwargs.get('gfa'),
                        threads=kwargs.get('threads'),
                        outdir=kwargs.get('outdir')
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
# COMMANDS EXTRACT
# ==========================
@command("extract_sub_graph", cls=CustomCommand,
         short_help="Extract a subgraph from a GFA",
         help="""Extract a specific region of the graph based on sample, chromosome, and start/end coordinates.
                 The extracted subgraph can be saved as a new GFA file, and optionally a corresponding FASTA file can be generated.
                 For more details, see the full documentation:
                 https://gratools.readthedocs.io/en/latest/commands/extract_sub_graph.html""",
         context_settings=CONTEXT_SETTINGS,
         no_args_is_help=True)
@option_group("Subgraph Extraction Options",
              option('--sample', '-sn', type=str, required=True, help='Name of the sample to extract.'),
              option('--chr', '-c', type=str, required=True, help='Name of the chromosome to extract.'),
              option('--start', '-s', type=click.IntRange(0, None), default=0, show_default=True, help='Start position on the chromosome.'),
              option('--end', '-e', type=click.IntRange(1, None), help='End position on the chromosome.'),
              option('--merge', '-d', type=click.IntRange(-1, None), default=-1, help='Controlling how close two features must be in order to merge. if -1 use 90% of len. cf https://bedtools.readthedocs.io/en/latest/content/tools/merge.html#d-controlling-how-close-two-features-must-be-in-order-to-merge'),
              option('--samples_list', '-l',
                     type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True, path_type=Path),
                     help='Path to a file listing samples to include in the subgraph (one sample per line).'),
              option('--build_fasta/--no-build_fasta', is_flag=True, default=False, show_default=True,
                     help='Generate a FASTA file from the extracted subgraph.'))  # Grouped options here
@common_options_decorator
@click.pass_context
@configure_logging
def extract_sub_graph(ctx, **kwargs):
    gratools = Gratools(gfa_path=kwargs.get('gfa'),
                        threads=kwargs.get('threads'),
                        outdir=kwargs.get('outdir'),
                        suffix=kwargs.get('suffix'),
                        sample_name_query=kwargs.get('sample'),
                        chromosome_query=kwargs.get('chr'),
                        start_query=kwargs.get('start'),
                        stop_query=kwargs.get('end'),
                        merge=kwargs.get('merge')
                        )
    gratools.extract_sub_graph(samples_list_path=kwargs.get('samples_list'), build_fasta=kwargs.get('build_fasta'), all=True)
    if kwargs.get('build_fasta'):
        gratools.generate_fasta()

mutually_exclusive_fasta = RequireAtLeast(0).rephrased(
    help="""The get_fasta command cannot be used with both '--samples_list' and '--all' at the same time.
            If neither option is provided, the command will extract sequences only for the sample specified with '--sample.'""",
    error=f'The following parameters are mutually exclusive:\n{ErrorFmt.param_list}'
)

@command("get_fasta", cls=CustomCommand,
         short_help="Extracts a specific sequence region (fasta format)",
         help="""Extracts a specific sequence region across all individuals in a graph based on coordinates provided for a linear genome (included in the graph).
                 For more details, see the full documentation:
                 https://gratools.readthedocs.io/en/latest/commands/get_fasta.html""",
         context_settings=CONTEXT_SETTINGS,
         no_args_is_help=True,
         show_constraints=True)
@option_group("Get_Fasta Options",
              option('--sample', '-sn', type=str, required=True,
                     help='Linear genome used to locate the specific sequence on the graph (e.g., the corresponding nodes)'),
              option('--chr', '-c', type=str, required=True, help='Name of the chromosome to extract.'),
              option('--start', '-s', type=click.IntRange(0, None), default=0, show_default=True,
                     help='Start position on the chromosome.'),
              option('--end', '-e', type=click.IntRange(1, None), help='End position on the chromosome.'),
              option('--merge', '-d', type=click.IntRange(-1, None), default=-1,
                     help='Controlling how close two features must be in order to merge. if -1 use 90% of len. cf https://bedtools.readthedocs.io/en/latest/content/tools/merge.html#d-controlling-how-close-two-features-must-be-in-order-to-merge'),
              mutually_exclusive_fasta(
                  option('--samples_list', '-l',
                         type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True, path_type=Path),
                         help='Path to a file with a list of samples (one sample per line). This option is mutually exclusive with --all.'),
                  option('--all', is_flag=True, default=False, show_default=True,
                         help='Use all samples in the graph. This option is mutually exclusive with --samples_list.')
              )
)
@common_options_decorator
@click.pass_context
@configure_logging
def get_fasta(ctx, **kwargs):
    gratools = Gratools(gfa_path=kwargs.get('gfa'),
                        threads=kwargs.get('threads'),
                        outdir=kwargs.get('outdir'),
                        sample_name_query=kwargs.get('sample'),
                        chromosome_query=kwargs.get('chr'),
                        start_query=kwargs.get('start'),
                        stop_query=kwargs.get('end'),
                        merge=kwargs.get('merge')
                        )
    gratools.extract_sub_graph(samples_list_path=kwargs.get('samples_list'), build_fasta=True, all=all)
    gratools.generate_fasta()

# ==========================
# COMMANDS GFA ANALYSIS
# ==========================
@command("core_dispensable_ratio", cls=CustomCommand,
         short_help="Displays the ratio of core and dispensable segments",
         help="""Give the ratio information about the core segments (shared by a large proportion of individuals) 
                 and the dispensable segments (specific to individuals).
                 For more details, see the full documentation:
                 https://gratools.readthedocs.io/en/latest/commands/core_dispensable_ratio.html""",
         context_settings=CONTEXT_SETTINGS,
         no_args_is_help=True)
@option_group("core_dispensable_ratio Options",
              option('--input_as_number/--input_as_percentage', is_flag=True, required=True, help='Select input mode for shared min and specific max'),
              option('--shared_samples_min', '-sh', callback=validate_percentage_or_int, default=None, required=True,
                     show_default=True, help='Minimum number or percentage of samples sharing a segment (determines the core).'),
              option('--specific_samples_max', '-sp', callback=validate_percentage_or_int, default=None, required=True,
                     show_default=True, help='Maximum number or percentage of samples sharing a segment (determines the dispensable).'),
              option('--filter_len', '-f', type=int, default=0, show_default=True, help='Minimum segment length'))
@common_options_decorator
@click.pass_context
@configure_logging
def core_dispensable_ratio(ctx, **kwargs):
    gratools = Gratools(gfa_path=kwargs.get('gfa'),
                        threads=kwargs.get('threads'),
                        outdir=kwargs.get('outdir')
                        )
    gratools.core_dispensable_ratio(input_as_number=kwargs.get('input_as_number') ,shared_min=kwargs.get('shared_samples_min'), specific_max=kwargs.get('specific_samples_max'),
                           filter_len=kwargs.get('filter_len'))

@command("depth_nodes_stat", cls=CustomCommand,
         short_help="Display statistics about the node detph",
         help="""Analyzes node sharing across samples by returning a table with the number of nodes 
                 by their depth in the graph. Two columns display the same information but only on the nodes 
                 that are longer than the length filter (-f).
                 For more details, see the full documentation:
                 https://gratools.readthedocs.io/en/latest/commands/depth_nodes_stat.html""",
         context_settings=CONTEXT_SETTINGS,
         no_args_is_help=True)
@option_group("depth_nodes_stat Options",
              option('--filter_len', '-f', type=int, default=0, show_default=True, help='Minimum node length'))
@common_options_decorator
@click.pass_context
@configure_logging
def depth_node_stat(ctx, **kwargs):
    gratools = Gratools(gfa_path=kwargs.get('gfa'),
                        threads=kwargs.get('threads'),
                        outdir=kwargs.get('outdir')
                        )
    gratools.depth_nodes_stat(filter_len=kwargs.get('filter_len'))

@command("specific_and_shared_segments", cls=CustomCommand,
         short_help="Shared and specific nodes",
         help="""Compares segments between two groups of samples.
                 Identifies shared and specific segments for each group.
                 For more details, see the full documentation:
                 https://gratools.readthedocs.io/en/latest/commands/specific_and_shared_segments.html""",
         context_settings=CONTEXT_SETTINGS,
         no_args_is_help=True)
@option_group("specific_and_shared_segments Options",
              option('--sample_list_a_path', '-s',
                     type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True, path_type=Path),
                     required=True, help='Minimum samples or percentage'),
              option('--sample_list_b_path', '-sp',
                     type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True, path_type=Path),
                     help='Maximum samples or percentage'),
              option('--filter_len', '-f', type=int, default=0, show_default=True, help='Minimum segment length'))
@common_options_decorator
@click.pass_context
@configure_logging
def specific_and_shared_segments(ctx, **kwargs):
    gratools = Gratools(gfa_path=kwargs.get('gfa'),
                        threads=kwargs.get('threads'),
                        outdir=kwargs.get('outdir')
                        )
    gratools.specific_and_shared_segments(sample_list_a_path=kwargs.get('sample_list_a_path'),
                                          sample_list_b_path=kwargs.get('sample_list_b_path'),
                                          filter_len=kwargs.get('filter_len'))

@command("get_segment_by_depth",
         short_help="List nodes shared between percentages or numbers of individuals",
         help=""" Generate a list of nodes shared between a lower and a upper percentage or number of individuals.
                  For exemple : select --input_as_percentage -low 90 -up 100 will generate the list of the core node in the graph. (all nodes shared between 90% and 100% of individuals)
                  Or --input_as_number -low 0 -up 2 will generate the list of node shared between 0, 1 and 2 individuals.
                  For more details, see the full documentation:
                    https://gratools.readthedocs.io/en/latest/commands/get_segment_by_depth.html""",
         context_settings=CONTEXT_SETTINGS, no_args_is_help=True)
@option_group("Recovery by depth Options",
              option('--input_as_number/--input_as_percentage', is_flag=True, required=True, help='Select input mode for the interval'),
              option('--lower_bound', '-low', callback=validate_percentage_or_int, required=True, help='Lower bound of the individual interval'),
              option('--upper_bound', '-up', callback=validate_percentage_or_int, required=True, help='Upper bound of the individual interval'),
              option('--filter_len', '-f', type=int, default=0, show_default=True, help='Minimum node length'),
              option('--saved_file/--terminal_output', is_flag=True, default=True, show_default=True, required=False, help='Save result to a file'))
@common_options_decorator
@click.pass_context
@configure_logging
def get_segment_by_depth(ctx, **kwargs):
    gratools = Gratools(gfa_path=kwargs.get('gfa'), threads=kwargs.get('threads'))
    gratools.display_segment_by_depth(kwargs.get('input_as_number'),lower_bound=kwargs.get('lower_bound'), upper_bound=kwargs.get('upper_bound'), filter_len=kwargs.get('filter_len'), output_file=kwargs.get('saved_file'))


# ==========================
# COMMANDS OTHERS
# ==========================
@command("shell_completion", cls=CustomCommand,
         short_help="Generate shell completion scripts",
         help="""Generate shell completion scripts to enable autocompletion for gratools commands and options in your
         terminal (Bash, Zsh, or Fish). Autocompletion allows you to type part of a command and press Tab to complete or
         display suggestions.
              For more details, see the full documentation:
              https://gratools.readthedocs.io/en/latest/commands/shell_completion.html""",
         context_settings=CONTEXT_SETTINGS,
         no_args_is_help=True)
@option('--shell', type=click.Choice(['bash', 'zsh', 'fish']), required=True,
        help='Specify the shell type you are using (bash, zsh, or fish)')
@option('--output', type=click.Path(writable=True, resolve_path=True),
        help='Set the path to save the generated completion script. If not specified, the script will be saved in the current directory')
def shell_completion(ctx, **kwargs):
    """Generate shell completion scripts."""
    filename = Path(f'gratools-completion.{kwargs.get('shell')}')
    if kwargs.get('output'):
        filename = Path(kwargs.get('output')) / filename.name
    completion_script = check_output(f"_GRATOOLS_COMPLETE={kwargs.get('shell')}_source gratools", shell=True, text=True)

    with filename.open('w') as f:
        f.write(completion_script)

    click.echo(f"Completion script for {kwargs.get('shell')} generated: {filename}")
    click.echo(f"To enable completion, add the following line to your {kwargs.get('shell')} configuration file (e.g., ~/.bashrc):")
    if kwargs.get('shell') in ['bash', 'zsh']:
        click.echo(fr"""
# Add completion for gratools
if [ -f "{filename.resolve()}" ]; then
    . "{filename.resolve()}"
fi
Then reload your .bashrc or .zshrc
        """)
    elif kwargs.get('shell') == 'fish':
        fish_completion_path = Path.home() / '.config/fish/completions/gratools.fish'
        fish_completion_path.parent.mkdir(parents=True, exist_ok=True)
        with fish_completion_path.open('w') as f:
            f.write(completion_script)
        click.echo(f"""
        # Add completion for gratools
        The completion script has been saved to {fish_completion_path}
        """)


# ==========================
# SECRET COMMAND
# ==========================
@main_command.command(name="secret", hidden=True)
def secret_command():
    """A secret command that displays an ASCII animation."""
    display_text = r"""
        ____                 __________               ____          
      6MMMMMb/               MMMMMMMMMM               `MM          
     8P    YM               /   MM     \               MM          
    6M      Y ___  __    ___    MM   _____     _____   MM   ____   
    MM        `MM 6MM  6MMMMb   MM  6MMMMMb   6MMMMMb  MM  6MMMMb\
    MM         MM69 " 8M'  `Mb  MM 6M'   `Mb 6M'   `Mb MM MM'    `
    MM     ___ MM'        ,oMM  MM MM     MM MM     MM MM YM.     
    MM     `M' MM     ,6MM9'MM  MM MM     MM MM     MM MM  YMMMMb 
    YM      M  MM     MM'   MM  MM MM     MM MM     MM MM      `Mb
     8b    d9  MM     MM.  ,MM  MM YM.   ,M9 YM.   ,M9 MM L    ,MM
      YMMMMM9  _MM_    `YMMM9'Yb_MM_ YMMMMM9   YMMMMM9 _MM_MYMMMM9
        \                                    /                /
        /''A''\          /''''''\           /     /''''A'''''\ 
   ..GC|       |..ATG...C...CG...T....TAG..'..GC|            |..
        \..C../      \.............../            \...TATA.../
        """
    from rich.live import Live
    from rich.panel import Panel
    from time import sleep
    from random import choice

    def random_color():
        colors = ["bright_red", "bright_green", "bright_blue", "bright_yellow", "bright_magenta", "bright_cyan", "bright_white"]
        return choice(colors)

    with Live(Panel(""), refresh_per_second=10, screen=True) as live:
        display_frame = ""
        frames = display_text.split('\n')
        for frame in frames:
            color = random_color()
            display_frame += f"[{color}] {frame.rstrip()} [/{color}]\n"
            live.update(Panel(display_frame, height=len(frames)+5))
            sleep(0.2)
        # Ajouter des emojis et faire clignoter le texte final
        final_message = f"{display_frame}\n🎉  🎊 Tu as trouvé l'easter egg !  🎈 🎁 \n"

        for _ in range(5):  # Faire clignoter 5 fois
            live.update(Panel(final_message, height=len(frames)+5))
            sleep(0.5)
            live.update(Panel( f"{display_frame}\n", height=len(frames)+5))
            sleep(0.5)
        # Afficher le message final sans clignotement
        live.update(Panel(final_message, height=len(frames)+5))
        sleep(1.5)

    shared_console.print(final_message)

# ==========================
# SECTIONS AND REGISTRY
# ==========================
main_command.section('GFA content info', list_samples, list_chr)
main_command.section('GFA extract', extract_sub_graph, get_fasta)
main_command.section('GFA analysis', core_dispensable_ratio, depth_node_stat, specific_and_shared_segments, get_segment_by_depth)

# Subcommands that are not assigned to a specific section
# Populate the "default section"
main_command.add_command(shell_completion)

if __name__ == "__main__":
    main_command()

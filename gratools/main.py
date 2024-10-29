import click
from pathlib import Path
from .Gratools import Gratools
from gratools import description_tools
from .logger_config import configure_logger

CONTEXT_SETTINGS = dict(ignore_unknown_options=True, max_content_width=800, help_option_names=('-h', '--help'))
LOG_LEVELS = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']

def validate_percentage_or_int(ctx, param, value):
    try:
        # Try to convert to float first
        float_value = float(value)
        if float_value.is_integer():
            # If the float is an integer, return it as an int
            return int(float_value)
        elif 0 <= float_value <= 1:
            # If the float is a valid percentage, return it as a float
            return float_value
        else:
            raise click.BadParameter(f"{value} is not a valid percentage (0-1).")
    except ValueError:
        raise click.BadParameter(f"{value} is not a valid integer or percentage.")

def validate_boolean(ctx, param, value):
    if isinstance(value, bool):
        return value
    if value.lower() in ['true', 't', 'yes', 'y', '1']:
        return True
    elif value.lower() in ['false', 'f', 'no', 'n', '0']:
        return False
    else:
        raise click.BadParameter('Must be a boolean value (true/false, yes/no, 1/0)')
def common_options(func):
    func = click.option('--gfa', '-g', type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True, path_type=Path),
                        required=True, help='GFA file')(func)
    return func

@click.group(name="gratools", help="", context_settings=CONTEXT_SETTINGS,
             invoke_without_command=True, no_args_is_help=True)
@click.version_option("1.0.0", "-v", "--version", message="%(prog)s, version %(version)s")
@click.option('--threads', '-t', type=int, default=1, show_default=True, help='Number of threads')
@click.option('--verbosity', '-vv', default='DEBUG',
              type=click.Choice(LOG_LEVELS, case_sensitive=False),
              show_default=True, help='Set the logging verbosity level.')
@click.option('--log-path', '-l', default='.', type=click.Path(exists=True, file_okay=False, writable=True, resolve_path=True, path_type=Path),
              show_default=True, help='Path to the log files.')
@click.pass_context
def main_command(ctx, threads, verbosity, log_path):
    if not ctx.resilient_parsing:                   # if not -h or --help on command line
        verbosity = verbosity.upper()
        logger = configure_logger('GraTools', log_path, verbosity)
        logger.info(description_tools)
        logger.info(f'Verbosity: {verbosity}')
        logger.info(f'Number of threads: {threads}')
        logger.info(f'Log file path: {log_path}')
        ctx.obj = {'threads': threads, 'logger': logger}
    # else:
    #     click.secho(description_tools, fg='cyan')

@main_command.command("show_samples", short_help="Show sample names on GFA files", context_settings=CONTEXT_SETTINGS)
@common_options
@click.pass_context
def show_samples(ctx, gfa):
    gratools_command(ctx, Gratools(gfa_path=gfa, threads=ctx.obj['threads'], logger=ctx.obj['logger']).display_sample_names())

@main_command.command("show_chr", short_help="Show sample names and chromosomes on GFA files", context_settings=CONTEXT_SETTINGS)
@common_options
@click.option('--full/--no-full', is_flag=True, default=False, show_default=True, help='Show all fragments of chromosomes')
@click.pass_context
def show_chr(ctx, gfa, full):
    gratools = Gratools(gfa_path=gfa, threads=ctx.obj['threads'], logger=ctx.obj['logger'])
    if full:
        gratools_command(ctx, gratools.display_full_chromosome_data())
    else:
        gratools_command(ctx, gratools.display_chromosome_names())

@main_command.command("extract_sub_graph", short_help="Extract sub GFA files", context_settings=CONTEXT_SETTINGS)
@common_options
@click.option('--sample', '-sn', type=str, required=True, help='Sample')
@click.option('--chr', '-c', type=str, required=True, help='Chromosome')
@click.option('--start', '-s', type=int, default=0, show_default=True, help='Start')
@click.option('--end', '-e', type=int, help='End')
@click.option('--samples_list', '-l', type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True, path_type=Path),
              help='Path to file with samples list (one per line)')
@click.option('--build_fasta/--no-build_fasta', is_flag=True, default=False, show_default=True, help='Build fasta file of sub graph')
@click.pass_context
def extract_sub_graph(ctx, gfa, sample, chr, start, end, samples_list, build_fasta):
    gratools = Gratools(gfa_path=gfa, threads=ctx.obj['threads'], logger=ctx.obj['logger'])
    gratools_command(ctx, gratools.extract_sub_graph(sample_name=sample, chromosome=chr, start=start, stop=end, samples_list_path=samples_list, build_fasta=build_fasta))
    gratools.concat_generate_sub_graph()
    if build_fasta:
        gratools.generate_fasta()

@main_command.command("get_fasta", short_help="Extract fasta from graph files", context_settings=CONTEXT_SETTINGS)
@common_options
@click.option('--sample', '-sn', type=str, required=True, help='Sample')
@click.option('--chr', '-c', type=str, required=True, help='Chromosome')
@click.option('--start', '-s', type=int, default=0, show_default=True, help='Start')
@click.option('--end', '-e', type=int, help='End')
@click.option('--samples_list', '-l', type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True, path_type=Path),
              help='Path to file with samples list (one per line)')
@click.pass_context
def get_fasta(ctx, gfa, sample, chr, start, end, samples_list):
    gratools = Gratools(gfa_path=gfa, threads=ctx.obj['threads'], logger=ctx.obj['logger'])
    gratools_command(ctx, gratools.extract_sub_graph(sample_name=sample, chromosome=chr, start=start, stop=end, samples_list_path=samples_list, build_fasta=True))
    gratools.generate_fasta()

@main_command.command("segments_info", short_help="Shared and specific nodes", context_settings=CONTEXT_SETTINGS)
@common_options
@click.option('--shared_samples_min', '-sh', callback=validate_percentage_or_int, default=None, required=True, show_default=True, help='Minimum samples or percentage')
@click.option('--specific_samples_max', '-sp', callback=validate_percentage_or_int, default=None, required=True, show_default=True, help='Maximum samples or percentage')
@click.option('--filter_len', '-f', type=int, default=0, show_default=True, help='Minimum segments length')
@click.pass_context
def segments_info(ctx, gfa, shared_samples_min, specific_samples_max, filter_len):
    gratools = Gratools(gfa_path=gfa, threads=ctx.obj['threads'], logger=ctx.obj['logger'])
    gratools_command(ctx, gratools.segments_info(shared_min=shared_samples_min, specific_max=specific_samples_max, filter_len=filter_len))

@main_command.command("specific_and_shared_segments", short_help="Shared and specific nodes", context_settings=CONTEXT_SETTINGS)
@common_options
@click.option('--sample_list_a_path', '-s', type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True, path_type=Path),
              required=True, help='Minimum samples or percentage')
@click.option('--sample_list_b_path', '-sp', type=click.Path(exists=True, file_okay=True, readable=True, resolve_path=True, path_type=Path),
              help='Maximum samples or percentage')
@click.option('--filter_len', '-f', type=int, default=0, show_default=True, help='Minimum segments length')
@click.pass_context
def specific_and_shared_segments(ctx, gfa, sample_list_a_path, sample_list_b_path, filter_len):
    gratools = Gratools(gfa_path=gfa, threads=ctx.obj['threads'], logger=ctx.obj['logger'])
    gratools_command(ctx, gratools.specific_and_shared_segments(sample_list_a_path=sample_list_a_path, sample_list_b_path=sample_list_b_path, filter_len=filter_len))

@main_command.command("recovery_by_depth", short_help="I d'ont know how to help you ? Just give good parameters 😁", context_settings=CONTEXT_SETTINGS)
@common_options
@click.option('--percent_min', '-min', callback=validate_percentage_or_int, default=1, required=False, show_default=True, help='Minimum percentage')
@click.option('--percent_max', '-max', callback=validate_percentage_or_int, default=100, required=False, show_default=True, help='Maximum percentage')
@click.option('--output_dir', '-o', callback=validate_boolean, default=False, required=False, show_default=True, help='set to True if a output file is wanted')
@click.pass_context
def recovery_by_depth(ctx, gfa, percent_min, percent_max, output_dir):
    gratools_command(ctx, Gratools(gfa_path=gfa, threads=ctx.obj['threads'], logger=ctx.obj['logger']).display_recovery_by_depth(percent_min, percent_max, output_dir))


def gratools_command(ctx, func):
    try:
        func
    except Exception as e:
        ctx.obj['logger'].error(f"Error: {e}", exc_info=True)

if __name__ == "__main__":
    main_command()

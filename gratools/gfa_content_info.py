# Third-party imports
from pathlib import Path
from typing import Any

import click
from cloup import command, option, option_group

# Local application/library specific imports
from .Gratools import Gratools  # Assuming Gratools is in the same directory or a submodule
from .common_decorators import common_options_decorator, options_for_gfa_handling  # Your custom decorators
from .useful_function import CustomCommand  # Your custom command class


@command(
    "list_samples",
    cls=CustomCommand,
    short_help="Lists samples available in the indexed GFA file.",
    help="""
    Lists all unique sample names found in the walks (W lines) of the
    GFA file after it has been indexed by GraTools. This command relies on
    the pre-existing GraTools index for the specified GFA file.

    For more details, see the full documentation:
    https://gratools.readthedocs.io/en/latest/commands/list_samples.html
    """,
    no_args_is_help=True,
)
@option_group(
    "List Samples Options",
    *options_for_gfa_handling[:-1],  # Assumes options_for_gfa_handling provides common GFA path, threads, etc.
    # The [:-1] slice might be specific to your decorator setup.
    option(
        "--save/--no-save",
        "save_to_file",  # Explicit dest name to avoid conflict if 'save' is a kwarg elsewhere
        is_flag=True,
        default=False,
        show_default=True,
        help="Save the list of sample names to a text file in the GraTools output directory.",
    ),
)
@common_options_decorator  # Your common options like verbosity, log_path
@click.pass_context
def list_samples(ctx: click.Context, **kwargs: Any) -> None:
    """
    CLI command to list sample names available in an indexed GFA file.
    The list is displayed to the console and can optionally be saved to a file.

    Args:
        ctx (click.Context): The Click context object, automatically passed.
        **kwargs (Any): Keyword arguments from Click options. Expected keys include
                        'gfa' (Path to GFA), 'threads' (int), 'outdir' (Optional[Path]),
                        'save_to_file' (bool), and others from common_options_decorator
                        and options_for_gfa_handling.
    """
    gratools_instance = Gratools(
        gfa_path=kwargs.get("gfa_file_path"),
        threads=kwargs.get("num_threads"),
        outdir=kwargs.get("output_directory"),
        meta=kwargs,  # Pass all kwargs for meta-parameter handling (verbosity, etc.)
    )

    gratools_instance.display_available_sample_names()

    if kwargs.get("save_to_file"):  # Use the explicit dest name
        gratools_instance.save_available_sample_names()


@command(
    "list_chr",
    cls=CustomCommand,
    short_help="Lists chromosomes and their fragments from the indexed GFA file.",
    help="""
    Lists chromosome information derived from the walks (W lines) of the
    indexed GFA file. By default, it shows a summary of unique chromosomes per sample.
    The --full option displays detailed start/end positions for each chromosome fragment.
    This command relies on the pre-existing GraTools index.

    For more details, see the full documentation:
    https://gratools.readthedocs.io/en/latest/commands/list_chr.html
    """,
    no_args_is_help=True,
)
@option_group(
    "Chromosome Listing Options",
    *options_for_gfa_handling[:-1],
    option(
        "--full/--no-full",
        "display_full_details",  # Explicit dest name
        is_flag=True,
        default=False,
        show_default=True,
        help="Display detailed chromosome fragment information (original start/end positions from walks).",
    ),
    option(
        "--save/--no-save",
        "save_to_file",  # Explicit dest name
        is_flag=True,
        default=False,
        show_default=True,
        help="Save the chromosome list (summary or full, based on --full) to a CSV file.",
    ),
)
@common_options_decorator
@click.pass_context
def list_chr(ctx: click.Context, **kwargs: Any) -> None:
    """
    CLI command to list chromosome information from an indexed GFA file.
    Displays either a summary per sample or full fragment details.
    Output can optionally be saved to a file.

    Args:
        ctx (click.Context): The Click context object.
        **kwargs (Any): Keyword arguments from Click options. Expected keys include
                        'gfa', 'threads', 'outdir', 'display_full_details' (bool),
                        'save_to_file' (bool), and others from decorators.
    """
    gratools_instance = Gratools(
        gfa_path=kwargs.get("gfa_file_path"),
        threads=kwargs.get("num_threads"),
        outdir=kwargs.get("output_directory"),
        meta=kwargs,
    )

    if kwargs.get("display_full_details"):
        gratools_instance.display_full_chromosome_fragment_data()
        if kwargs.get("save_to_file"):
            gratools_instance.save_full_chromosome_fragment_data()
    else:
        gratools_instance.display_chromosomes_summary()
        if kwargs.get("save_to_file"):
            gratools_instance.save_chromosomes_summary_by_sample()


@command(
    "stats",
    cls=CustomCommand,
    short_help="Calculates and displays statistics for a GFA file.",
    help="""
    Parses a GFA file (or uses an existing GraTools index) to calculate
    various statistics about its structure, including segment counts, link properties,
    walk characteristics, and connectivity. Results are displayed and saved to a file
    within the GraTools index directory.

    For more details, see the full documentation:
    https://gratools.readthedocs.io/en/latest/commands/stats.html
    """,
    no_args_is_help=True,
)
@option_group(
    "Statistics Options",
    *options_for_gfa_handling[:-1],  # Assuming this slice correctly excludes an irrelevant option for stats
    option(
        "--by-category/--single-table",
        "display_by_category",  # Explicit dest name
        is_flag=True,
        default=False,  # Default is to show a single table
        show_default=True,
        help="Display statistics in separate tables per category instead of one consolidated table.",
    ),
    option(
        "--save/--no-save",
        "save_to_file",  # Explicit dest name
        is_flag=True,
        default=False,
        show_default=True,
        help="Save the statistique to a CSV file.",
    ),
)
@common_options_decorator
@click.pass_context
def stats(ctx: click.Context, **kwargs: Any) -> None:
    """
    CLI command to calculate and display statistics for a GFA file.

    Args:
        ctx (click.Context): The Click context object.
        **kwargs (Any): Keyword arguments from Click options. Expected keys include
                        'gfa', 'threads', 'outdir', 'display_by_category' (bool),
                        'index_links' (bool, passed via meta to GFA), and others.
    """
    gratools_instance = Gratools(
        gfa_path=kwargs.get("gfa_file_path"),
        threads=kwargs.get("num_threads"),
        outdir=kwargs.get("output_directory"),  # outdir for Gratools if it creates files
        meta=kwargs,
        # Ensures 'verbosity' etc. are passed if defined in options_for_gfa_handling or common_options_decorator
    )

    if kwargs.get("display_by_category"):
        gratools_instance.display_gfa_statistics(by_category=True)
    else:
        gratools_instance.display_gfa_statistics(by_category=False)
    if kwargs.get("save_to_file"):
        gratools_instance.save_gfa_statistics()


# ==========================
# EXTRACT SUBGRAPH COMMAND (Example - Add if you have it)
# ==========================
@command(
    "extract_subgraph",
    cls=CustomCommand,
    short_help="Extracts a subgraph based on a query region and samples.",
    help="""
    Extracts a subgraph from the GFA focusing on a specified genomic region
    for a query sample. Optionally, can include data for other samples
    within this genomic context. Can generate a combined GFA and FASTA for the subgraph.

    Relies on a pre-existing GraTools index for the main GFA file.
    """,
    no_args_is_help=True,
)
@option_group(
    "Input GFA and Query Options",
    *options_for_gfa_handling,  # Includes gfa, threads, index_links, outdir from your decorator
    option("--sample-query", required=True, help="Name of the query sample."),
    option("--chrom-query", required=True, help="Chromosome of the query region."),
    option("--start-query", type=int, required=True, help="Start position of the query region (0-based)."),
    option("--stop-query", type=int, required=False,
           help="Stop position of the query region (exclusive). Defaults to chromosome end."),
    option("--merge-dist", type=int, default=0, show_default=True,
           help="Merge distance for bedtools merge -d. -1 for 10% of query region."),
)
@option_group(
    "Additional Samples and Output Options",
    option("--samples-file", type=click.Path(exists=True, dir_okay=False, path_type=Path),
           required=False, help="Path to a file listing additional samples to include (one per line)."),
    option("--all-samples/--query-only", "process_all_samples", default=False, show_default=True,
           help="Include all GFA samples (if --samples-file not given) or only the query sample."),
    option("--build-fasta/--no-build-fasta", default=False, show_default=True,
           help="Generate FASTA file(s) for the extracted subgraph(s)."),
    option("--output-suffix", type=str, required=False, help="Custom suffix for output files."),
)
@common_options_decorator
@click.pass_context
def extract_subgraph_command(ctx: click.Context, **kwargs: Any) -> None:
    """
    CLI command to extract and process a subgraph.

    Args:
        ctx (click.Context): The Click context object.
        **kwargs (Any): Keyword arguments from Click options.
    """
    gratools_instance = Gratools(
        gfa_path=kwargs.get("gfa_file_path"),
        threads=kwargs.get("num_threads"),
        outdir=kwargs.get("output_directory"),
        meta=kwargs,  # Passes all CLI args, Gratools constructor will pick relevant ones
        # Query specific params for Gratools constructor:
        sample_name_query=kwargs.get("sample_query"),
        chromosome_query=kwargs.get("chrom_query"),
        start_query=kwargs.get("start_query"),
        stop_query=kwargs.get("stop_query"),
        merge=kwargs.get("merge_dist"),
        suffix=kwargs.get("output_file_suffix"),  # User-provided suffix
        index_links=kwargs.get("index_links", True)
    )

    gratools_instance.extract_subgraph(
        samples_list_path=kwargs.get("samples_file"),
        build_fasta_flag=kwargs.get("build_fasta"),
        all_samples_flag=kwargs.get("process_all_samples")
    )
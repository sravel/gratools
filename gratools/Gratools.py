import logging
import subprocess
from collections import defaultdict, OrderedDict
from pathlib import Path
from  pybedtools import BedTool
from dataclasses import dataclass, field
import gzip
from .Graph import GFA, SubGraph, human_sort_key, GratoolsBam
import pandas as pd
from Bio import SeqIO
from rich.progress import (
    Progress,
    BarColumn,
    TextColumn,
    TimeElapsedColumn,
    TimeRemainingColumn,
)

import time
from rich.console import Console, Group
from rich.table import Table
from rich.panel import Panel
from rich.live import Live
from time import sleep
from shutil import rmtree
import multiprocessing
from concurrent.futures import ThreadPoolExecutor

from multiprocessing import Pool
from concurrent.futures import ProcessPoolExecutor
from .logger_config import shared_console, configure_logger, update_logger_suffix
from .__init__ import header_tool, __version__
from rich.align import Align
from sys import argv

pd.set_option("display.max_rows", None)  # Display all rows
pd.set_option("display.max_columns", None)  # Display all columns


def flatten(xss):
    return [x for xs in xss for x in xs]


@dataclass
class Gratools:
    """
    A class to parse and process GFA files, including handling BAM files and extracting segments and links.

    Attributes
    ----------
    gfa_path : Path
        The path to the GFA file.
    threads : int
        Number of threads to use for operations. Defaults to 1.
    logger : logging.Logger
        Logger object for logging progress and details. Defaults to a logger named "GraTools".
    gfa_name : str
        The name of the GFA file. Defaults to None.
    bam_segments_file : Path
        The path to the BAM segments file. Defaults to None.
    dict_samples_chrom : defaultdict
        A dictionary mapping sample names to chromosomes. Defaults to an empty defaultdict of OrderedDict.
    outdir: Path
        The path to the create Gratools output directory call GraTools-output_{gfa_name}. Defaults to gfa_path.
    works_path : Path
        The path to the working directory with GraTools-output_{gfa_name}. Defaults to None.
    bed_path : Path
        The path to the BED files directory. Defaults to None.
    bam_path : Path
        The path to the BAM files directory. Defaults to None.
    samples_chrom_path : Path
        The path to the file containing sample chromosome data. Defaults to None.
    dict_gfa_graph_object : dict
        A dictionary to store GFA graph objects. Defaults to an empty dict.
    sample_name_query : str
        The name of the sample. Defaults to None.
    chromosome_query : str
        The chromosome identifier. Defaults to None.
    start_query : int
        The starting position. Defaults to 0.
    stop_query : int
        The stopping position. Defaults to None.
    suffix : str
        The suffix for output files. Defaults to None.
    build_fasta : bool
        Flag to indicate if FASTA files should be built. Defaults to False.
    gzip_gfa : bool
        Flag to indicate if the GFA file is gzipped. Defaults to False.
    """

    gfa_path: Path
    threads: int = 1
    outdir: Path = None
    logger: logging.Logger = None
    # logger: logging.Logger = field(
    #     default_factory=lambda: logging.getLogger("GraTools")
    # )
    gfa_name: str = None
    bam_segments_file: Path = None
    dict_samples_chrom: defaultdict = field(
        default_factory=lambda: defaultdict(OrderedDict), repr=False
    )
    works_path: Path = None
    bed_path: Path = None
    bam_path: Path = None
    samples_chrom_path: Path = None
    dict_gfa_graph_object: dict = field(default_factory=dict, repr=False)
    sample_name_query: str = None
    chromosome_query: str = None
    start_query: int = 0
    stop_query: int = None
    suffix: str = None
    build_fasta: bool = False
    gzip_gfa: bool = False
    merge: int = None
    meta: dict = field(default_factory=dict, repr=False)
    index_links :bool = True
    debug: bool = False


    def __post_init__(self):
        """Initialize paths and directories, logging, and other attributes."""
        self.progress = Progress(
            TextColumn("[bold blue]{task.description}"),  # Task description
            BarColumn(),  # Progress bar
            "[progress.percentage]{task.percentage:>3.1f}%",  # Percentage completed
            "{task.completed}/{task.total} lines",  # Lines processed
            TimeElapsedColumn(),  # Time elapsed
            TimeRemainingColumn(),  # Estimated time remaining
            refresh_per_second=10,  # Less frequent updates
            transient=True
        )
        # get GFA name without extension
        suffixes = "".join(self.gfa_path.suffixes)
        if ".gz" in suffixes:
            self.gfa_name = self.gfa_path.name.replace(
                "".join(self.gfa_path.suffixes[-2:]), ""
            )
            self.gzip_gfa = True
        elif ".gfa" in suffixes:
            self.gfa_name = self.gfa_path.stem

        # init outdir path
        if not self.outdir:
            self.works_path = self.gfa_path.parent / f"GraTools-output_{self.gfa_name}"
        else:
            self.works_path = Path(self.outdir) / f"GraTools-output_{self.gfa_name}"
        self.works_path.mkdir(parents=True, exist_ok=True)

        # update log path to outdir
        if not self.meta.get('log_path', None):
            self.meta['log_path'] = self.works_path

        verbosity = self.meta.get('verbosity', 'INFO').upper()
        if verbosity == 'DEBUG':
            self.debug = True

        self.logger = configure_logger('GraTools', self.meta['log_path'], verbosity, self.suffix)

        threads = self.meta.get('threads', 1)
        # print to terminal only
        shared_console.print(f'\n{header_tool}\n')
        # write to log file
        self.logger.info(f"Start 'Gratools' v{__version__}")
        self.logger.info(f"'Gratools' command line run {' '.join(argv)}")
        self.logger.info(f'Verbosity: "{verbosity}"')
        self.logger.info(f'Number of threads: {threads}')
        self.logger.info(f"Log file path: {self.meta.get('log_path')}")
        # if all test good create works_path
        self.logger.info(f"Output files were writting on:{self.works_path}")

        self.index_path = self.gfa_path.parent / f"{self.gfa_name}_GraTools_INDEX"
        self.bed_path = self.index_path / "bed_files"
        self.bam_path = self.index_path / "bam_files"

        self.bam_segments_file = self.bam_path / f"{self.gfa_name}.bam"
        self.header_gfa_file = self.index_path / f"header_{self.gfa_name}.txt"
        self.stats_gfa_file = self.index_path / f"stats_{self.gfa_name}.txt"
        self.samples_chrom_path = self.index_path / "samples_chrom.txt"

        self._check_bedtools_avail()
        self._check_gratools_files()
        self._read_samples_chrom()
        self._check_query_infos()
        self._validate_bed_files()

        # check merge param to add to suffix params, function return None if no logging need, else logging value
        merge_log = self._check_merge_params()
        if merge_log:
            self.logger.info(f"{merge_log}")

        # check suffix to add to log file name
        if not self.suffix:
            if self.chromosome_query:
                self.suffix = (
                    f"_{self.sample_name_query}-{self.chromosome_query}-{self.start_query}-{self.stop_query}-d{self.merge}"
                )
            else:
                self.suffix = (
                    f""
                )
        elif not self.suffix.startswith("_"):
            self.suffix = f"_{self.suffix}"

        self.logger = update_logger_suffix(self.logger, self.suffix)

        if self.suffix:
            self.logger.info(f"Suffix use: {self.suffix}")

    def _check_query_infos(self):
        if self.sample_name_query:
            # Check if the sample is in dict_samples_chrom
            self._check_sample_in_GFA(sample=self.sample_name_query)
        if self.chromosome_query:
            # Check if the chromosome is in dict_samples_chrom
            self._check_chrom_in_GFA(sample=self.sample_name_query, chrom=self.chromosome_query)
        if self.chromosome_query:
            # Check if stop is not greater than chromosome size
            chrom_size = self.get_chromosome_size(sample=self.sample_name_query, chrom=self.chromosome_query)
            if not self.stop_query:
                self.stop_query = chrom_size
                self.logger.info(f"Chromosome '{self.chromosome_query}' size: {self.stop_query}")
            elif self.stop_query > chrom_size:
                self.stop_query = chrom_size
                self.logger.warning(
                    f"Chromosome stop {self.stop_query} is greater than {self.chromosome_query} size: {chrom_size}"
                )
            if self.start_query > self.stop_query:
                self.logger.error(
                    f"Position start {self.start_query} is greater than stop {self.stop_query}"
                )
            elif self.start_query == self.stop_query:
                self.logger.error(
                    f"Position start {self.start_query} is equal to stop {self.stop_query}"
                )

    def _check_bedtools_avail(self):
        """Check if BEDtools is installed."""
        # Test if BEDtools command line is available on the shell
        process = subprocess.run(
            "bedtools",
            shell=True,
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if int(process.returncode) >= 1:
            self.logger.critical(
                "BEDtools is not installed or available on PATH. Please install/load BEDtools and try again."
            )

    def _check_gratools_files(self):
        """Check if Gratools files exist, if not create them."""
        if not self.index_path.exists():
            self.logger.debug(
                f"First run of Gratools on {self.gfa_path.name}.\nSo extracting GFA information to {self.index_path}"
            )
            try:
                GFA(gfa_path=self.gfa_path, threads=self.threads, index_links=True)
            except Exception as e:
                rmtree(self.index_path)
                self.logger.error(f"{e}\nAuto-clean up Gratools files: {self.index_path} fix and try again", exc_info=True if self.debug else False)
        else:
            self.logger.debug(f"Check if all Gratools files {self.index_path} exist")
            # Check if bam_segments_file file does not exist, is a file, and is empty
            if (
                not self.bam_segments_file.exists()
                or self.bam_segments_file.stat().st_size == 0
            ):
                rmtree(self.index_path)
                self.logger.error(
                    f"BAM file {self.bam_segments_file.name} does not exist or is empty, Auto-clean up Gratools files: {self.index_path} so try again"
                )
            elif (
                not self.header_gfa_file.exists()
                or self.header_gfa_file.stat().st_size == 0
            ):
                rmtree(self.index_path)
                self.logger.error(
                    f"Header file {self.header_gfa_file.name} does not exist or is empty, Auto-clean up Gratools files: {self.index_path} so try again"
                )
            elif (
                not self.stats_gfa_file.exists()
                or self.stats_gfa_file.stat().st_size == 0
            ):
                rmtree(self.index_path)
                self.logger.error(
                    f"Stats file {self.header_gfa_file.name} does not exist or is empty, Auto-clean up Gratools files: {self.index_path} so try again"
                )
            elif (
                not self.samples_chrom_path.exists()
                or self.samples_chrom_path.stat().st_size == 0
            ):
                rmtree(self.index_path)
                self.logger.error(
                    f"Samples_chrom file {self.samples_chrom_path.name} does not exist or is empty, Auto-clean up Gratools files: {self.index_path} so try again"
                )
            elif not self.bed_path.exists():
                rmtree(self.index_path)
                self.logger.error(
                    f"BED directory {self.bed_path} does not exist, Auto-clean up Gratools files: {self.index_path} so try again"
                )

    def _check_merge_params(self):
        """Check the -d --merge params if is valid or calculate percentage if not add"""
        if self.merge == -1 and self.stop_query and self.start_query:
            self.merge = int(((self.stop_query - self.start_query)*10)/100)    # use 10 % of query size
            return f"Close two regions merge value: {self.merge} bp. [10% of query size = int(({self.stop_query - self.start_query}*10)/100)]"
        elif not self.start_query and not self.stop_query:
            return None
        return f"Close two regions merge value: {self.merge} bp."

    def _read_samples_chrom(self):
        """Read samples and their corresponding chromosomes from the samples_chrom.txt file."""
        with open(self.samples_chrom_path, "r") as file:
            for line in file:
                sample, chrom, fragment1, fragment2 = line.strip().split("\t")
                if sample not in self.dict_samples_chrom:
                    self.dict_samples_chrom[sample] = {chrom: [(fragment1, fragment2)]}
                elif chrom not in self.dict_samples_chrom[sample]:
                    self.dict_samples_chrom[sample][chrom] = [(fragment1, fragment2)]
                else:
                    self.dict_samples_chrom[sample][chrom].append(
                        (fragment1, fragment2)
                    )

    def _validate_bed_files(self):
        """Validate the presence of BED files for each sample."""
        self.logger.debug(f"Check if BED files {self.bed_path} exist")
        for sample in self.dict_samples_chrom:
            bed_file = self.bed_path / f"{sample}.bed"
            if not bed_file.exists() or bed_file.stat().st_size == 0:
                self.logger.error(
                    f"BED file {bed_file} does not exist or is empty. Please check the BED files."
                )

    def _check_sample_in_GFA(self, sample):
        """Check if the sample is in the GFA file."""
        if sample not in self.dict_samples_chrom:
            self.logger.error(
                f"Sample '{sample}' not found in '{self.gfa_path.name}'. Available: {self.get_sample_names}"
            )

    def _check_samples_file(self, samples_list_path=None, all_samples=False):
        """
        Read and check if the sample in the file_path exists in the GFA file if file_path is not None.
        Return a list of samples.
        Else return a list of samples in the GFA file if all.
        """
        samples_list = []
        if samples_list_path:
            samples_list = samples_list_path.open("r").read().splitlines()
            for smp in samples_list:
                self._check_sample_in_GFA(sample=smp)
        elif not samples_list_path and all_samples:
            samples_list = list(self.dict_samples_chrom.keys())
            samples_list.remove(self.sample_name_query)
        elif not samples_list_path and not all_samples:
            samples_list = []
        return samples_list

    def _check_chrom_in_GFA(self, sample, chrom):
        """Check if the chromosome is in the sample in the GFA file."""
        if chrom not in self.dict_samples_chrom[sample]:
            self.logger.error(
                f"Chromosome '{chrom}' not found in sample '{sample}'. Available: {list(self.dict_samples_chrom[sample].keys())}"
            )
    def get_stats(self):
        """Get gfa stats"""
        return pd.read_csv(self.stats_gfa_file, sep="\t", header=0)

    def display_stats_by_categories(self):
        # Créer une table rich
        from rich import box
        df_stats = self.get_stats()

        # Obtenir les catégories uniques
        categories = df_stats['Category'].unique()

        for category in categories:
            # Filtrer les statistiques pour la catégorie actuelle
            df_category = df_stats[df_stats['Category'] == category]

            # Créer une table pour la catégorie
            table = Table(title=f"{category} Statistics", box=box.ROUNDED)
            table.add_column("Metric", justify="left", style="cyan")
            table.add_column("Value", justify="left", style="magenta")

            # Ajouter les lignes à la table
            for _, row in df_category.iterrows():
                table.add_row(row['Metric'], str(row['Value']))
            # Afficher la table
            shared_console.print(table)

    def display_stats(self):
        # Créer une table rich
        from rich import box
        df_stats = self.get_stats()

        # Créer une table unique avec les colonnes Category, Metric et Value
        table = Table(title="GFA Statistics", box=box.ROUNDED)
        table.add_column("Category", justify="left", style="green")
        table.add_column("Metric", justify="left", style="cyan")
        table.add_column("Value", justify="right", style="magenta")

        # Ajouter les lignes à la table
        for _, row in df_stats.iterrows():
            table.add_row(row['Category'], row['Metric'], str(row['Value']))

        shared_console.print(table)

    def get_chromosome_size(self, sample, chrom):
        """Get the size of the chromosome for a given sample."""
        df = pd.read_csv(
            self.samples_chrom_path,
            sep="\t",
            header=None,
            names=["SAMPLES", "CHROMOSOMES_LIST", "FRG_START", "FRG_STOP"],
        )
        df.query(f"SAMPLES==@sample & CHROMOSOMES_LIST==@chrom", inplace=True)
        return max(df["FRG_STOP"])

    @property
    def get_sample_names(self):
        """
        Retrieve the unique sample names from the dataset.

        This function extracts the unique sample names from the
        `dict_samples_chrom` attribute, which is assumed to be a dictionary
        where keys represent the sample names, and values contain chromosome data.

        Returns:
            list: A list of unique sample names extracted from the dataset.

        Example:
            >>> sample_names = self.get_sample_names
            >>> print(sample_names)
            ['CG14', 'Og103', 'Og182', 'Og20', 'Tog5681']
        """
        # Assuming dict_samples_chrom holds sample information
        sample_names = sorted(list(self.dict_samples_chrom.keys()), key=human_sort_key)
        return sample_names

    def display_sample_names(self):
        """
        Display a list of sample names in a formatted table using rich.

        This function shows a list of sample names in a visually appealing table format using the `rich` library.
        The table will contain only one column labeled 'SAMPLES' where each row represents a sample name.

        Returns:
            None: This function only prints the table to the console; it does not return any value.
        """
        # Get sample name list
        sample_names = self.get_sample_names

        # Create a rich Table object with a title
        table = Table(title=f"List of Samples in {self.gfa_path.name}")

        # Add one column labeled 'SAMPLES' with cyan text style
        table.add_column("SAMPLES", style="cyan", no_wrap=True)

        # Add each sample name to the table as a row
        for sample in sample_names:
            table.add_row(sample)

        # Print the table to the console
        shared_console.print(table)

    def save_samples(self):
        """Save the samples data to a CSV file."""
        file_output = self.works_path.joinpath(
            f"{self.gfa_name}_samples.csv"
        ).as_posix()
        self.logger.info(f"Saving to {file_output}")
        with open(file_output, "w") as file_out:
            for smp in self.get_sample_names:
                file_out.write(f"{smp}\n")

    @property
    def get_chromosome_data(self):
        """
        Load the chromosome data from a CSV file and return a DataFrame.

        Returns:
            pandas.DataFrame: DataFrame containing the chromosome data.
        """
        # Read the CSV file (assumed structure: SAMPLES, CHROMOSOMES_LIST, START, END)
        df = pd.read_csv(
            self.samples_chrom_path,
            sep="\t",
            header=None,
            names=["SAMPLES", "CHROMOSOMES_LIST", "START", "END"],
        )
        # Drop any duplicates if necessary
        df = df.drop_duplicates(subset=["SAMPLES", "CHROMOSOMES_LIST", "START", "END"])
        return df

    def get_chromosomes_by_sample(self):
        """
        Group the chromosomes by SAMPLES and return a grouped DataFrame.

        Returns:
            pandas.DataFrame: A DataFrame with chromosomes grouped by SAMPLES.
        """
        df = self.get_chromosome_data
        # Group chromosomes by SAMPLES and aggregate them into lists
        grouped = (
            df.groupby("SAMPLES")["CHROMOSOMES_LIST"]
            .apply(lambda x: ", ".join(sorted(set(x), key=human_sort_key)))
            .reset_index()
        )
        grouped["NUMBER_OF_CHROMOSOMES"] = grouped["CHROMOSOMES_LIST"].apply(
            lambda x: len(x.split(", "))
        )
        return grouped

    def save_full_chromosome_by_sample(self):
        """Save the chromosome data to a CSV file."""
        # Read the CSV file (structure: SAMPLES, CHROMOSOMES_LIST, START, END)
        df = pd.read_csv(
            self.samples_chrom_path,
            sep="\t",
            header=None,
            names=["SAMPLES", "CHROMOSOMES_LIST", "START", "END"],
        )
        file_output = self.works_path.joinpath(
            f"{self.gfa_name}_full-chrom-by-sample.csv"
        ).as_posix()
        self.logger.info(f"Saving to {file_output}")
        df.to_csv(
            file_output,
            index=False,
            sep="\t",
            header=["SAMPLES", "CHROMOSOMES_LIST", "START", "END"],
        )

    def save_chromosome_by_sample(self):
        """Save the chromosome data to a CSV file."""
        # Read the CSV file (assumed structure: SAMPLES, CHROMOSOMES_LIST, START, END)
        df = self.get_chromosomes_by_sample()
        file_output = self.works_path.joinpath(
            f"{self.gfa_name}_chrom-by-sample.csv"
        ).as_posix()
        self.logger.info(f"Saving to {file_output}")
        df.to_csv(
            file_output,
            index=False,
            sep="\t",
            header=["SAMPLES", "CHROMOSOMES_LIST", "NUMBER_OF_CHROMOSOMES"],
        )

    def display_chromosome_names(self):
        """Display the SAMPLES and CHROMOSOMES_LIST using rich."""
        grouped_df = self.get_chromosomes_by_sample()
        console = Console()

        # Create the table object with two columns: Samples and Chromosomes
        table = Table(
            title=f"{len(self.get_sample_names)} Samples with {min(grouped_df['NUMBER_OF_CHROMOSOMES'].values)} to {max(grouped_df['NUMBER_OF_CHROMOSOMES'].values)} Chromosomes per sample in {self.gfa_path.name}",
            show_lines=True,
        )

        # Add columns to the table
        table.add_column("SAMPLES", style="cyan", no_wrap=True)
        table.add_column("CHROMOSOMES LIST", style="blue")
        table.add_column("CHROMOSOMES NUMBER", justify="left", style="green")

        # Iterate over the grouped DataFrame and add rows to the table
        for _, row in grouped_df.iterrows():
            table.add_row(
                str(row["SAMPLES"]),
                str(row["CHROMOSOMES_LIST"]),
                str(row["NUMBER_OF_CHROMOSOMES"]),
            )

        # Print the table using rich's console
        shared_console.print(table)

    def display_full_chromosome_data(self):
        """Display the full chromosome data (SAMPLES, CHROMOSOMES_LIST, START, END) using rich."""
        df = self.get_chromosome_data
        grouped_df = self.get_chromosomes_by_sample()

        # Create the table object with appropriate columns
        table = Table(
            title=f"{len(self.get_sample_names)} Samples with {min(grouped_df['NUMBER_OF_CHROMOSOMES'].values)} to {max(grouped_df['NUMBER_OF_CHROMOSOMES'].values)} Chromosomes per sample in {self.gfa_path.name}",
            show_lines=True,
        )

        # Add columns to the table
        table.add_column("SAMPLES", style="cyan", no_wrap=True)
        table.add_column("CHROMOSOMES (can be fragmented)", style="blue")
        table.add_column("START", justify="left", style="green")
        table.add_column("END", justify="left", style="green")

        # Group by 'SAMPLES' and aggregate chromosome, start, and end info
        grouped = (
            df.groupby("SAMPLES")
            .agg(
                {
                    "CHROMOSOMES_LIST": lambda x: "\n".join(
                        x
                    ),  # Concatenate chromosomes
                    "START": lambda x: "\n".join(
                        map(str, x)
                    ),  # Concatenate start positions
                    "END": lambda x: "\n".join(
                        map(str, x)
                    ),  # Concatenate end positions
                }
            )
            .reset_index()
        )

        # Iterate over the grouped rows and add them to the table
        for _, row in grouped.iterrows():
            table.add_row(
                str(row["SAMPLES"]),
                str(row["CHROMOSOMES_LIST"]),
                str(row["START"]),
                str(row["END"]),
            )

        # Print the table using rich's console
        shared_console.print(table)

    def extract_sub_graph(self, samples_list_path=None, build_fasta=False, all_samples=False):
        """
        Extract a subgraph from the GFA file.

        Args:
            samples_list_path (Path, optional): File with a list of samples to include in the subgraph.
            build_fasta (bool, optional): build fasta file of subgraph.
            all_samples (bool, optional): flag to use all samples on GFA. Default False
        """
        self.build_fasta = build_fasta

        # Check samples_list_path
        samples_list = self._check_samples_file(samples_list_path=samples_list_path, all_samples=all_samples)

        self.dict_gfa_graph_object = {}
        self.logger.info(
            f"Extracting subgraph from sample '{self.sample_name_query}' on chromosome '{self.chromosome_query}' from position {self.start_query} to {self.stop_query}"
        )
        bed_file = self.bed_path / f"{self.sample_name_query}.bed"
        self.sub_graph_query = SubGraph(
            bam_path=self.bam_segments_file,
            bed_path=bed_file,
            sample_name=self.sample_name_query,
            sample_name_query=self.sample_name_query,
            chromosome_query=self.chromosome_query,
            start_query=self.start_query,
            stop_query=self.stop_query,
            works_path=self.works_path,
            merge=self.merge,
        )
        self.dict_gfa_graph_object[self.sample_name_query] = self.sub_graph_query
        self.sub_graph_query.compute_intersection()

        self.sub_graph_query.build_walks()
        self.sub_graph_query.build_segments()
        if self.build_fasta:
            self.sub_graph_query.build_fasta()
        self.logger.info(
            f"'{self.sample_name_query}': Finished processing. Extracting region on the {len(samples_list)} other samples"
        )
        if samples_list:
            self.parallelize_samples(samples_list)

        if "extract_sub_graph" in ' '.join(argv):
            self.concat_generate_sub_graph()
        self.merge_df()

    def merge_df(self):
        """Merge df of all samples into one"""
        # save df_merge
        file_output = self.works_path.joinpath(f'{self.gfa_name}_regions{self.suffix}.csv')
        file_output_collapse = self.works_path.joinpath(f'{self.gfa_name}_regions_collapse_d{self.merge}{self.suffix}.csv')

        # Utiliser glob pour obtenir tous les fichiers CSV dans le répertoire
        csv_files_regions = self.works_path.glob('*_regions.csv')
        csv_files_regions_collapse = self.works_path.glob('*_regions_collapse.csv')

        # Liste pour stocker les DataFrames
        dataframes = []
        dataframes_collapse = []

        # Lire chaque fichier CSV et l'ajouter à la liste des DataFrames
        for csv_file, csv_file_collapse in zip(csv_files_regions, csv_files_regions_collapse):
            df = pd.read_csv(csv_file, sep="\t", header=0)
            if not df.empty:
                dataframes.append(df)
            df_collapse = pd.read_csv(csv_file_collapse, sep="\t", header=0)
            if not df_collapse.empty:
                dataframes_collapse.append(df_collapse)
            csv_file.unlink(missing_ok=True)
            csv_file_collapse.unlink(missing_ok=True)

        # Vérifiez que tous les DataFrames ont les mêmes colonnes
        common_columns = set(dataframes[0].columns)
        for df in dataframes + dataframes_collapse:
            if set(df.columns) != common_columns:
                raise ValueError(f"Mismatched columns in dataframe with columns: {df.columns} {set(df.columns)}")

        # Concaténer tous les DataFrames
        concatenated_df = pd.concat(dataframes, axis=0, ignore_index=True)
        # Tri sur la 1ère et 2ème colonne
        concatenated_df.sort_values(
            by=[concatenated_df.columns[0], concatenated_df.columns[1]],
            inplace=True
        )
        concatenated_df_collapse = pd.concat(dataframes_collapse, axis=0, ignore_index=True)
        concatenated_df_collapse.sort_values(
            by=[concatenated_df_collapse.columns[0], concatenated_df_collapse.columns[1]],
            inplace=True
        )

        # Sauvegarder le DataFrame concaténé dans un fichier CSV
        concatenated_df.to_csv(file_output.as_posix(), index=False)
        concatenated_df_collapse.to_csv(file_output_collapse.as_posix(), index=False)
        self.logger.info(f"Generated csv files: '{file_output.name}' and '{file_output_collapse.name}'")

    def process_sample(self, sample, shared_progress, task_id):
        """Process a sample in multiple steps with progress updates via a shared dictionary."""
        shared_progress[task_id] = {
            "progress": 1,
            "total": 1,
            "description": f"[{sample}]: Start of extracting subgraph",
        }
        # Step 1: Extract chromosome positions
        bed_file = self.bed_path / f"{sample}.bed"
        sub_graph = SubGraph(
            bam_path=self.bam_segments_file,
            bed_path=bed_file,
            sample_name=sample,
            segment_id_set=self.sub_graph_query.segment_id_set,
            dict_segments_samples=self.sub_graph_query.dict_segments_samples,
            sample_name_query=self.sample_name_query,
            chromosome_query=self.chromosome_query,
            start_query=self.start_query,
            stop_query=self.stop_query,
            offset_first=self.sub_graph_query.offset_first,
            offset_last=self.sub_graph_query.offset_last,
            segment_id_first_query=self.sub_graph_query.segment_id_first_query,
            segment_id_last_query=self.sub_graph_query.segment_id_last_query,
            works_path=self.works_path,
            merge=self.merge,
        )

        # Step 1: Extract chromosome positions
        sub_graph.get_chr_pos(progress_dict=shared_progress, task_id=task_id)

        # Step 2: Build FASTA file if necessary
        if self.build_fasta:
            self.logger.debug(f"'{sample}': Building FASTA sequences")
            # Build FASTA file
            sub_graph.build_fasta()

        # Store the finalized SubGraph object
        self.dict_gfa_graph_object[sample] = sub_graph
        self.logger.debug(f"'{sample}': Completed processing ")

        # Return sub_graph to store value in self.dict_gfa_graph_object
        return sample, sub_graph

    def parallelize_samples(self, samples_list):
        n_workers = self.threads
        progress_console = Console(record=True)
        # Initialize Rich progress bars
        overall_progress = Progress(
            TextColumn("[bold blue]{task.description}"),  # Task description
            BarColumn(),  # Progress bar
            "[progress.percentage]{task.percentage:>3.1f}%",  # Percentage completed
            "{task.completed}/{task.total} samples",  # Lines processed
            TimeElapsedColumn(),  # Time elapsed
            TimeRemainingColumn(),  # Estimated time remaining
            refresh_per_second=10,  # Less frequent updates
            transient=False,
            console=progress_console,
        )
        task_progress = Progress(
            TextColumn("[bold blue]{task.description}"),  # Task description
            BarColumn(),  # Progress bar
            "[progress.percentage]{task.percentage:>3.1f}%",  # Percentage completed
            "{task.completed}/{task.total} steps",  # Lines processed
            TimeElapsedColumn(),  # Time elapsed
            TimeRemainingColumn(),  # Estimated time remaining
            refresh_per_second=10,  # Less frequent updates
            transient=False,
            console=progress_console,
        )

        # Group progress bars
        progress_group = Group(
            Panel(Group(overall_progress), title="Global Tracker"),
            Panel(Group(task_progress), title="Samples Tracker"),
        )

        with multiprocessing.Manager() as manager:
            shared_progress = manager.dict()  # Shared dictionary for progress
            futures = []

            with ProcessPoolExecutor(max_workers=n_workers) as executor:
                for sample in samples_list:
                    task_id = task_progress.add_task(f"{sample}: Processing", total=7)
                    futures.append(
                        executor.submit(
                            self.process_sample, sample, shared_progress, task_id
                        )
                    )
                overall_task_id = overall_progress.add_task(
                    "Overall Progress", total=len(samples_list)
                )

                sleep(1)
                with Live(
                    progress_group,
                    refresh_per_second=2,
                    transient=False,
                    screen=False,
                    console=shared_console,
                    redirect_stdout=False,
                    redirect_stderr=False,
                ):
                    # Track tasks and update progress bars
                    while (n_finished := sum(f.done() for f in futures)) < len(futures):
                        overall_progress.update(overall_task_id, completed=n_finished)

                        # Update individual tasks
                        for task_id, data in shared_progress.items():
                            task_progress.update(
                                task_id,
                                completed=data["progress"],
                                total=data["total"],
                                description=data["description"],
                            )

                    overall_progress.update(overall_task_id, completed=len(futures))

                    # Retrieve results and handle child logs
                    for future in futures:
                        sample, sub_graph = future.result()
                        self.dict_gfa_graph_object[sample] = sub_graph

    def concat_generate_sub_graph(self):
        """
        Concatenate subgraphs and generate a GFA file.
        """
        # Add header
        header_list = self.header_gfa_file.open("r").read().splitlines()
        gfa_segment_list = set()
        gfa_link_list = set()
        gfa_walk_list = set()
        self.logger.info(
            f"Concatenate subgraphs for {len(self.dict_gfa_graph_object)} samples"
        )
        for sample, sub_graph in self.dict_gfa_graph_object.items():
            gfa_segment_list.update(sub_graph.gfa_segment_list)
            gfa_link_list.update(sub_graph.gfa_link_list)
            self.logger.info(
                f"Sample '{sample}' has {len(sub_graph.gfa_walk_list)} walks"
            )
            gfa_walk_list.update(sub_graph.gfa_walk_list)

        sub_gfa_path = Path(
            self.works_path / f"{self.gfa_name}_subgraph{self.suffix}.gfa.gz"
        )
        with gzip.GzipFile(sub_gfa_path.as_posix(), "wb", mtime=0) as f:
            for head in header_list:
                f.write(f"{head}\n".encode("utf-8"))
            # Add subgraph info to header?
            f.write(f"H\tVN:Z:1.1\tRS: Z:{self.suffix}\n".encode("utf-8"))
            for segment in sorted(list(gfa_segment_list), key=human_sort_key):
                f.write(f"{segment}\n".encode("utf-8"))
            for link in sorted(list(gfa_link_list), key=human_sort_key):
                f.write(f"{link}\n".encode("utf-8"))
            for walk in sorted(list(gfa_walk_list), key=human_sort_key):
                f.write(f"{walk}\n".encode("utf-8"))
        self.logger.info(f"Generated GFA file '{sub_gfa_path.name}'")

    def generate_fasta(self):
        """
        Generate a FASTA file.
        """
        fasta_out = Path(
            self.works_path / f"{self.gfa_name}_subgraph{self.suffix}.fasta"
        )
        sequences_list = list()
        for sample, sub_graph in self.dict_gfa_graph_object.items():
            sequences_list.append(sub_graph.sequences_list)

        with open(fasta_out.as_posix(), "w") as output_handle:
            SeqIO.write(flatten(sequences_list), output_handle, "fasta")
        self.logger.info(f"Generated FASTA file: '{fasta_out.name}'")

    def core_dispensable_ratio(
        self, input_as_number=None, shared_min=None, specific_max=None, filter_len=None
    ):
        """
        Analyze and save segments core and dispensable ratio to CSV files.

        Args:
            shared_min (int, optional): Minimum number of shared samples. Defaults to None.
            specific_max (int, optional): Maximum number of specific samples. Defaults to None.
            filter_len (int, optional): Minimum length of segments to be considered. Defaults to None.
        """
        bam = GratoolsBam(bam_path=self.bam_segments_file, threads=self.threads,
                          suffix=self.suffix, works_path=self.works_path,
                          gfa_name=self.gfa_name)
        bam.core_dispensable_ratio(
            nb_samples_gfa=len(self.dict_samples_chrom),
            input_as_number=input_as_number,
            shared_min=shared_min,
            specific_max=specific_max,
            filter_len=filter_len,
        )

    def depth_nodes_stat(self, filter_len=None):
        """
        Display general statistics about segments in the graph

        Args:
            filter_len (int, optional): Minimum length of segments to be considered. Defaults to None.
        """
        bam = GratoolsBam(bam_path=self.bam_segments_file, threads=self.threads,
                          suffix=self.suffix, works_path=self.works_path,
                          gfa_name=self.gfa_name)
        bam.depth_nodes_stat(
            nb_samples_gfa=len(self.dict_samples_chrom),
            filter_len=filter_len,
        )

    def get_specific_and_shared_segments(
        self, sample_list_a_path=None, sample_list_b_path=None, filter_len=None, output_csv=None
    ):
        """
        Run get_specific_and_shared_segments and saves the result in a file

        Args:
            sample_list_a (list): List of samples to check for shared segments.
            sample_list_b (list): List of samples to check for specific segments.
            filter_len (int, optional): Minimum length of segments to be considered.
            output_csv (bool) : output the segments in a csv file (if False, only print stats)
        """
        # TODO : rename output file; currently it doesnt contain information of the sample_list_b samples, only the sample_list_a
        # TODO : similarly the log info says 'specific segments between sample_list_a', but nothing on sample_list_b
        # TODO : add one or several progress bar
        # TODO : add multithreading
        # TODO : check if help is sufficient; redo the documentation
        # TODO : change the help the options -s and -sp (sample_list_a/b_path), it is currently wrong
        # TODO: not list but set

        sample_list_a = self._check_samples_file(sample_list_a_path)
        sample_list_b = None
        if sample_list_b_path:
            sample_list_b = self._check_samples_file(sample_list_b_path)
        
        #[segment_list_shared,segment_list_specific]=list_segments
        bam = GratoolsBam(bam_path=self.bam_segments_file, threads=self.threads,
                          suffix=self.suffix, works_path=self.works_path,
                          gfa_name=self.gfa_name)
        segment_list_shared, segment_list_specific = bam.get_specific_and_shared_segments(
            samples_list_A=sample_list_a,
            samples_list_B=sample_list_b,
            filter_len=filter_len,
            output_csv=output_csv
        )


        if output_csv:
            unique_shared = segment_list_shared.difference(segment_list_specific)

            dict_segments=self.find_specific_and_shared_segments(segment_list_shared, segment_list_specific, sample_list_a)

            csv_path_shared = Path(self.works_path / f"{self.gfa_name}_segment_shared_between_{'_'.join(sample_list_a)}{self.suffix}.csv")
            csv_path_specific = Path(self.works_path / f"{self.gfa_name}_segment_specific_to_{'_'.join(sample_list_a)}{self.suffix}.csv")

            self.logger.info(f"Generate CSV file {csv_path_shared}, {csv_path_specific}")


            with open(csv_path_shared, "wt") as f_shared, open(csv_path_specific, "wt") as f_specific:
                f_shared.write(f'NODE_ID,{",".join(sample_list_a)}\n')
                f_specific.write(f'NODE_ID,{",".join(sample_list_a)}\n')
                for segment in segment_list_shared: # list segments shared
                    line=segment
                    for sample in sample_list_a:
                        if sample in dict_segments[segment]:
                            line+=',' # ',' separates the fields in the csv (seg_id then each sample)
                            line+=';'.join(dict_segments[segment][sample]) # ';' separates the multiple positions of a segment on a genome
                    line+='\n'
                    f_shared.write(line)
                    if not segment in unique_shared:
                        f_specific.write(line)

    

    def find_specific_and_shared_segments(
            self, segment_list_shared, segment_list_specific, sample_list_a=None):
        """
        Finds the position of the segments un list_segments on the samples in sample_list_a

        Args:
            list_segments (list) : lists all the segments shared between the samples in sample_list_a
            sample_list_a (list, optional): List of samples for shared segments.

        Returns:
            dict_segments (dict) : for each segment in list_segments, gives its positions on each sample in sample_list_a
        """
        # dict_segments=defaultdict(dict)# seg_id : dict{sample_name : list_pos}
        dict_segments = {seg_id: {} for seg_id in segment_list_shared}

        def get_positions(sample, filtered_bed_all, dict_segments_keys, progress):
            filtered_list = [line for line in filtered_bed_all]
            # print(f"[get_positions<] - sample={sample}, {len(filtered_list)} lignes a traiter")

            local_result = {seg_id: {} for seg_id in dict_segments_keys}
            
            task_id = progress.add_task(
                f"GET POSITION {sample[:10]:<12}",
                total=len(filtered_list),
                visible=True
            )

            for bed_line in filtered_list:
                [chr, start, stop, seg, frag, hap] = bed_line
                seg_id = seg.strip("+-")
                seg_pos = f'{chr}:{start}-{stop}'
                
                if sample not in local_result.get(seg_id, {}):
                    local_result.setdefault(seg_id, {})[sample] = []
                
                local_result[seg_id][sample].append(seg_pos)
                progress.update(task_id, advance=1)

            return local_result

        
        threads = self.threads
        bed_path = self.bed_path
        with self.progress as progress:
            with ThreadPoolExecutor(max_workers=threads) as executor:
                futures = []
                task_id = self.progress.add_task("FILTER BY SAMPLE", total=len(sample_list_a), visible=True)
                for sample in sample_list_a:
                    sample_bed_file_path = bed_path / f"{sample}.bed"
                    sample_bed = BedTool(sample_bed_file_path)

                    filtered_bed_all = sample_bed.filter(lambda f: f[3].strip("+-") in segment_list_shared)
                    
                    progress.update(task_id, advance=1)

                    futures.append(executor.submit(get_positions, sample, filtered_bed_all, dict_segments.keys(), progress))

                
                for f in as_completed(futures):

                    local_result = f.result()
                    task_id_get_res = self.progress.add_task("GET RESULT", total=len(local_result), visible=True)

                    for seg_id, sample_map in local_result.items():
                        for sample, seg_pos_list in sample_map.items():
                            dict_segments[seg_id].setdefault(sample, []).extend(seg_pos_list)

                        progress.update(task_id_get_res, advance=1)
                    

        return dict_segments
    

    def get_segment_by_depth(
        self, input_as_number, lower_bound, upper_bound, filter_len
    ):
        """
        Recover segments based on the depth of samples within a specified percentage range.

        Args:
            input_as_number (bool) : User choice for input format (percentage or int)
            lower_bound (int): Lower bound of the interval.
            upper_bound (int): Upper bound of the interval.
            filter_len (int) : Minimum length for nodes

        Returns:
            dict: A dictionary of segments with their shared sample percentages.
        """
        bam = GratoolsBam(bam_path=self.bam_segments_file, threads=self.threads,
                          suffix=self.suffix, works_path=self.works_path,
                          gfa_name=self.gfa_name)
        total_samples = len(self.get_sample_names)

        # Get dict infos of segments and percent shared nodes
        segments, sample_loc_by_segment = bam.get_segment_by_depth(
            total_samples, input_as_number, lower_bound, upper_bound, filter_len
        )

        return segments, sample_loc_by_segment

    def display_segment_by_depth(
        self, input_as_number, lower_bound, upper_bound, filter_len
    ):
        """
        Run get_segment_by_depth and display the result if output_file is "--terminal_output"

        Args:
            input_as_number (bool) : User choice for input format (percentage or int)
            lower_bound (int): Lower bound of the interval.
            upper_bound (int): Upper bound of the interval.
            output_file (bool): Flag to indicate if the output should be saved to a file.
        """
        segments, sample_loc_by_segment = self.get_segment_by_depth(
            input_as_number, lower_bound, upper_bound, filter_len
        )

        total_samples = len(self.get_sample_names)

        csv_path = Path(
            self.works_path / f"{self.gfa_name}_segment_by_depth_between_{lower_bound}-{upper_bound}_{'individuals' if input_as_number else 'percent'}{self.suffix}.csv"
        )
        self.logger.info(f"Generate CSV file {csv_path}")
        with open(csv_path, "wt") as f:
            f.write("#NODE_ID\tSHARED_BY\tSHARED_BY_PERC\tSAMPLE:CHROMOSOME,START,STOP;\n")
            for _segment in segments:
                shared_by = segments[_segment]
                shared_by_percentage = round((shared_by / total_samples) * 100)
                f.write(f"{_segment}\t{shared_by}\t{shared_by_percentage}\t")
                for _sample in sample_loc_by_segment[str(_segment)]:
                    f.write(f"{_sample}:")
                    for _position in sample_loc_by_segment[str(_segment)][_sample]:
                        chromosome = _position[0]
                        start = _position[1]
                        stop = _position[2]
                        f.write(f"{chromosome}:{start}-{stop};")

                f.write(f"\n")

        if input_as_number:
            self.logger.info(
                f"Number of segments found: {len(segments)} between {lower_bound} and {upper_bound} individuals"
            )
        else:
            self.logger.info(
                f"Number of segments found: {len(segments)} between {lower_bound}% and {upper_bound}% of individuals"
            )


if __name__ == "__main__":
    gfa_path_input = Path("/shared/home/sravel/glp701/sandbox/toolbox/Og_cactus.gfa.gz")
    # gfa_path_input = Path("/home/christine/Documents/Dev/git/pangenomics/SuperToolBox/Og_cactus.gfa.gz")
    # gfa_path_input = Path("/shared/home/sravel/annotation_fijiensism2/2024/mashtree/pangenome/Pf_graphv0/Pf_graphv0.d2.gfa.gz")
    # print(gfa_path_input)
    gfa = Gratools(gfa_path=gfa_path_input)

    # bam_path_input = Path("/shared/home/sravel/glp701/sandbox/toolbox/pangraphwizard_files/bam_files/segments.bam")
    # print(bam_path_input)
    # bam = Bam(bam_path=bam_path_input)


from concurrent.futures import ThreadPoolExecutor, as_completed

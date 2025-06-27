import logging
from collections import defaultdict, OrderedDict, Counter
from pathlib import Path
from dataclasses import dataclass, field
import gzip
from unittest.mock import inplace

from rich import print
from pysam import AlignmentFile, AlignedSegment, qualitystring_to_array, index, view
import tempfile
from  pybedtools import BedTool
from pandas import set_option, DataFrame
from Bio.Seq import Seq
from Bio.SeqRecord import SeqRecord
from rich.progress import Progress, BarColumn, TextColumn, TimeElapsedColumn, TimeRemainingColumn
from concurrent.futures import ThreadPoolExecutor, wait
from collections import namedtuple
import sqlite3
from .logger_config import shared_console
from rich.table import Table
from datetime import datetime
import os
import re
import numpy as np


def human_sort_key(s):
    """
    Generate a sorting key for human-like sorting.
    """
    return [int(text) if text.isdigit() else text.lower() for text in re.split('([0-9]+)', s)]

# configure display precision of floats
set_option('display.precision', 2)

LinkInfo = namedtuple('LinkInfo', ('seg_id_1', 'orient_seg_1', 'orient_key_seg_1', 'seg_id_2', 'orient_seg_2', 'orient_key_seg_2'))


class GfaDatabase:
    """
    A class to manage a SQLite database for storing and querying GFA (Graphical Fragment Assembly) link data.
    This class handles database creation, indexing, insertion, and retrieval operations efficiently.
    """

    def __init__(self, db_file: Path):
        """
        Initialize the database connection and create the database if it does not exist.

        Args:
            db_file (str): The file path of the SQLite database.
        """
        self.db_file = db_file
        self.conn = self.create_db()

    def create_db(self):
        """
        Create the SQLite database and the links table if they do not exist.
        Sets up the database for efficient operations by configuring PRAGMA settings.

        Returns:
            sqlite3.Connection: The connection object to the SQLite database.
        """
        conn = sqlite3.connect(self.db_file.as_posix())
        cursor = conn.cursor()
        cursor.execute("PRAGMA synchronous = OFF")
        cursor.execute("PRAGMA journal_mode = MEMORY")
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS links (
                seg_id_1 TEXT,
                orient_seg_1 INTEGER,
                orient_key_seg_1 INTEGER,
                seg_id_2 TEXT,
                orient_seg_2 INTEGER,
                orient_key_seg_2 INTEGER
            )
        ''')
        conn.commit()
        return conn

    def create_indexes(self):
        """
        Create indexes on the database columns to speed up segment queries.
        Indexes are created on seg_id_1 and seg_id_2 for efficient lookups.
        """
        cursor = self.conn.cursor()
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_seg_id_1 ON links(seg_id_1)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_seg_id_2 ON links(seg_id_2)')
        self.conn.commit()

    def db_is_not_empty(self) -> bool:
        """
        Check if the database already contains any link data.

        Returns:
            bool: True if the database contains link data, False otherwise.
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM links")
        return cursor.fetchone()[0] > 0

    def batch_insert_links(self, links_batch):
        """
        Insert a batch of links into the database using efficient bulk insertion.

        Args:
            links_batch (list of LinkInfo): A list of LinkInfo namedtuples to be inserted into the database.
        """
        cursor = self.conn.cursor()
        cursor.executemany('''
            INSERT INTO links (seg_id_1, orient_seg_1, orient_key_seg_1, seg_id_2, orient_seg_2, orient_key_seg_2)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', [
            (link.seg_id_1, link.orient_seg_1, link.orient_key_seg_1,
             link.seg_id_2, link.orient_seg_2, link.orient_key_seg_2)
            for link in links_batch
        ])
        self.conn.commit()

    def query_links_by_segment(self, segment_id: str):
        """
        Retrieve all links associated with a given segment ID.

        Args:
            segment_id (str): The segment ID to query.

        Returns:
            list of tuples: A list of tuples containing the link data associated with the segment ID.
        """
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM links WHERE seg_id_1 = ? OR seg_id_2 = ?
        ''', (segment_id, segment_id))
        return cursor.fetchall()

    def test_query_links(self, segment_id: str):
        """
        Retrieve and display all links associated with a given segment ID.
        Links are categorized as "before" (where the segment appears in seg_id_2) or "after" (where it appears in seg_id_1).
        The results are presented in a formatted table for better readability.

        Args:
            segment_id (str): The segment ID to query.

        Returns:
            list of tuples: A list of tuples containing the link data categorized as "before" or "after".
        """
        cursor = self.conn.cursor()

        cursor.execute('''SELECT seg_id_1, orient_seg_1, orient_seg_2 FROM links WHERE seg_id_2 = ?''', (segment_id,))
        before = cursor.fetchall()
        cursor.execute('''SELECT seg_id_2, orient_seg_1, orient_seg_2 FROM links WHERE seg_id_1 = ?''', (segment_id,))
        after = cursor.fetchall()

        merged = [(seg, "before", o1, o2) for seg, o1, o2 in before] + [(seg, "after", o1, o2) for seg, o1, o2 in after]
        merged.sort(key=lambda x: x[0])

        table = Table(title=f"Links for segment {segment_id}")
        table.add_column("Segment", style="cyan")
        table.add_column("Position", style="green")
        table.add_column("Orient 1", justify="center")
        table.add_column("Orient 2", justify="center")

        for seg, position, orient1, orient2 in merged:
            table.add_row(seg, position, str(orient1), str(orient2))

        shared_console.print(table)
        return merged

    def find_children_and_grandchildren(self, node_id: str):
        """
        Find the children and grandchildren of a given node.

        Args:
            node_id (str): The ID of the node to query.

        Returns:
            dict: A dictionary containing children and grandchildren.
        """
        cursor = self.conn.cursor()

        # Trouver les enfants (nœuds directement connectés)
        cursor.execute("SELECT seg_id_2 FROM links WHERE seg_id_1 = ?", (node_id,))
        children = [row[0] for row in cursor.fetchall()]

        # Trouver les petits-enfants (nœuds connectés aux enfants)
        grandchildren = []
        for child in children:
            cursor.execute("SELECT seg_id_2 FROM links WHERE seg_id_1 = ?", (child,))
            grandchildren.extend([row[0] for row in cursor.fetchall()])

        return {
            "children": children,
            "grandchildren": grandchildren
        }

    def close(self):
        """
        Close the database connection properly.
        Ensures that all resources are released.
        """
        self.conn.close()


@dataclass
class SubGraph:
    """
    A class representing a subgraph in a genomic analysis pipeline.

    Attributes:
        bam_path (Path): The file path to the BAM file.
        bed_path (Path): The file path to the BED file.
        logger (logging.Logger): The logger instance for logging messages. Defaults to a logger named "GraTools".
        sample_name (str): The name of the sample. Defaults to None.
        chromosome_query (str): The chromosome name. Defaults to None.
        start_query (int): The start position on the chromosome. Defaults to None.
        stop_query (int): The stop position on the chromosome. Defaults to None.
        intersect_bed (BedTool): The BedTool object for intersected BED regions. Defaults to None.
        segment_id_set (set): A set of segment IDs. Defaults to an empty set.
        segment_id_first (str): The first segment ID. Defaults to None.
        segment_id_last (str): The last segment ID. Defaults to None.
        gfa_walk_list (list): A list of GFA walk strings. Defaults to an empty list.
        gfa_link_list (list): A list of GFA link strings. Defaults to an empty list.
        gfa_segment_list (list): A list of GFA segment strings. Defaults to an empty list.
        dict_segments_samples (defaultdict): A dictionary mapping segments to samples. Defaults to an empty defaultdict.
        dict_segments_sequence (defaultdict): A dictionary mapping segments to their sequences. Defaults to an empty defaultdict.
        sequences_list (list): A list of sequence records. Defaults to an empty list.
        progress_dict (dict): A dictionary to track progress. Defaults to None.
        task_id (str): The task ID for progress tracking. Defaults to None.
    """

    bam_path: Path
    bed_path: Path
    logger: logging.Logger = field(default_factory=lambda: logging.getLogger("GraTools"))
    sample_name: str = None
    sample_name_query: str = None
    chromosome_query: str = None
    start_query: int = None
    stop_query: int = None
    offset_first: int = 0
    offset_last: int = 0
    add_start_bases_first_segment: int = 0
    intersect_bed: BedTool = None
    segment_id_set: OrderedDict = field(default_factory=OrderedDict, repr=False)
    segment_id_first_query: str = None
    segment_id_first_strand: str = None
    segment_id_last_query: str = None
    segment_id_last_strand: str = None
    segment_id_first: str = None
    segment_id_last: str = None
    works_path: Path = None
    merge: int = None
    gfa_walk_list: list = field(default_factory=list, repr=False)
    gfa_link_list: list = field(default_factory=list, repr=False)
    gfa_segment_list: list = field(default_factory=list, repr=False)
    dict_segments_samples: defaultdict = field(default_factory=lambda: defaultdict(list), repr=False)
    dict_segments_sequence: defaultdict = field(default_factory=lambda: defaultdict(), repr=False)
    sequences_list: list = field(default_factory=list, repr=False)
    progress_dict = None
    task_id: int= None
    regions: list = None
    intersected_results_by_regions: list = None

    def __post_init__(self):
        """Initialize paths and directories."""
        suffixes = ''.join(self.bed_path.suffixes)
        if ".bed.gz" in suffixes:
            self.sample_name = self.bed_path.name.replace(''.join(self.bed_path.suffixes[-2:]), '')
        elif ".bed" in suffixes:
            self.sample_name = self.bed_path.stem
        else:
            self.logger.error(f"The file {self.bed_path} is not a bed file")

    def compute_intersection(self):
        """
        Compute the intersection of BED regions for each region in the list/dict of regions.
        """
        if not self.regions:
            self.regions = [{"chromosome": self.chromosome_query, "start": self.start_query, "stop": self.stop_query}]

        if not isinstance(self.regions, list) or not all(isinstance(region, dict) for region in self.regions):
            self.logger.error("Invalid regions provided. Must be a list of dictionaries.")

        # Load BED file
        try:
            all_bed = BedTool(self.bed_path)
        except Exception as e:
            self.logger.error(f"Failed to load BED file: {e}")

        self.intersected_results_by_regions = []
        for region in self.regions:
            try:
                extract_bed = BedTool(f'{region["chromosome"]} {region["start"]} {region["stop"]}', from_string=True)
                intersect = all_bed.intersect(extract_bed, u=True)
                if intersect.count() > 0:
                    self.intersected_results_by_regions.append(intersect)
                else:
                    self.logger.error(f"'{self.sample_name}': No intersection found for region {region}")

            except Exception as e:
                self.logger.error(f"Error during intersection: {e}")

        if not self.intersected_results_by_regions:
            self.logger.warning("No intersections found for the provided regions.")

        # all_bed_regions = self.intersected_results_by_regions[0] if len(self.intersected_results_by_regions) == 1 else BedTool.cat(
        #     *self.intersected_results_by_regions, postmerge=False)

    def build_walks(self):
        """Build GFA walks and links from the intersected BED regions."""
        self.logger.info(f"'{self.sample_name}': Building subgraph GFA walks and links")
        #TODO: set or order dict ?
        self.segment_id_set = OrderedDict()
        if self.progress_dict:
            self.progress_dict[self.task_id] = {
                "progress": 5,
                "total": 7,
                "description": f"[cyan]'{self.sample_name}': Building walks and links"
            }

        for region in self.intersected_results_by_regions:
            region_start = None
            walk_dict = defaultdict(
                lambda: defaultdict(lambda: {"seg_list": list(), "start": float('inf'), "stop": float('-inf')}))
    
            for line in region:
                chromosome_name = line.chrom
                segment_start = line.start
                segment_stop = line.stop
                segment_id = line.fields[3]
                chromosome_fragment = line.fields[4]
                haplotype_index = line.fields[5]

                if region_start is None:
                    region_start = segment_start

                self.segment_id_set[segment_id[1:]] = ""

                # save first and last segment for build_fasta on sample_query
                if self.sample_name == self.sample_name_query:
                    if not self.segment_id_first_query:
                        self.segment_id_first_query = segment_id[1:]
                        self.segment_id_first_strand = segment_id[0]
                        self.segment_id_first = self.segment_id_first_query

                    self.segment_id_last_query = segment_id[1:]
                    self.segment_id_last_strand = segment_id[0]
                    self.segment_id_last = self.segment_id_last_query

                key = f"{chromosome_name}:{haplotype_index}"
                fragment_data = walk_dict[key][chromosome_fragment]
                fragment_data["seg_list"].append(segment_id)
                fragment_data["start"] = region_start
                fragment_data["stop"] = segment_stop

            for chr_name_haplo, fragments in walk_dict.items():
                chr_name, haplotype_index = chr_name_haplo.split(':')
                for fragment, data in fragments.items():
                    chromosome_start = data["start"]
                    chromosome_stop = data["stop"]
                    segments_order = data["seg_list"]

                    walk_list_fragment = [
                        "W", self.sample_name, haplotype_index, chr_name,
                        f"{chromosome_start}", f"{chromosome_stop}"
                    ]

                    self._build_links(list(segments_order))  # Convert segments_order to list
                    seg_path = "".join(segments_order).replace("+", ">").replace("-", "<")
                    walk_list_fragment.append(seg_path)
                    txt_walk = "\t".join(walk_list_fragment)
                    self.gfa_walk_list.append(txt_walk)

    def _build_links(self, segments_order: list):
        """
        Build GFA link lines from ordered segments.

        Args:
            segments_order: Ordered list of segment IDs
        """
        segments_order = list(OrderedDict.fromkeys(segments_order))
        for seg1, seg2 in zip(segments_order[:-1], segments_order[1:]):
            orient1 = seg1[0]
            orient2 = seg2[0]
            txt_link = f"L\t{seg1[1:]}\t{orient1}\t{seg2[1:]}\t{orient2}\t0M"
            self.gfa_link_list.append(txt_link)

    def build_segments(self):
        """Build the GFA segments from the BAM file."""
        if self.progress_dict:
            self.progress_dict[self.task_id] = {
                "progress": 6,
                "total": 7,
                "description": f"[cyan]'{self.sample_name}': Building segments"
            }
        """Build the GFA segments from BAM file segments."""
        self.logger.info(f"'{self.sample_name}': Building subgraph GFA segments")
        bam = GratoolsBam(bam_path=self.bam_path)
        self.gfa_segment_list, self.dict_segments_samples, self.dict_segments_sequence = bam.build_segments(
            list_segments=list(self.segment_id_set))

    def get_chr_pos(self, progress_dict: dict, task_id: int):

        self.progress_dict = progress_dict
        self.task_id = task_id
        self.progress_dict[self.task_id] = {
            "progress": 2,
            "total": 7,
            "description": f"[cyan]'{self.sample_name}': Search corresponding chr pos"
        }
        # self.logger.debug(f"'{self.sample_name}': nb segments {len(self.segment_id_set)} {self.segment_id_set}")

        def filter_ids(feature):
            return feature[3].strip("+-") in self.segment_id_set.keys()

        # Charger et filtrer
        bed = BedTool(self.bed_path)
        filtered_bed_all = [e for e in bed.filter(filter_ids)]
        if len(filtered_bed_all) == 0:
            self.logger.error(f"'{self.sample_name}': No matching segments found in the BED file.")
            return

        filtered_bed_all_bt = BedTool(filtered_bed_all)

        df_all = filtered_bed_all_bt.merge(c=[4, 5, 6], o=["collapse", "distinct", "distinct"]).to_dataframe(
            names=["chromosome", "start", "stop", "segment_id", "fragment", "haplotype_index"])
        df_all_collapse = filtered_bed_all_bt.merge(d=self.merge, c=[4, 5, 6],
                                                    o=["collapse", "distinct", "distinct"]).to_dataframe(
            names=["chromosome", "start", "stop", "segment_id", "fragment", "haplotype_index"])

        # save df_merge
        file_output = self.works_path.joinpath(f'{self.bam_path.stem}_{self.sample_name}_regions.csv').as_posix()
        file_output_collapse = self.works_path.joinpath(f'{self.bam_path.stem}_{self.sample_name}_regions_collapse.csv').as_posix()

        df_all.to_csv(file_output, index=False, sep="\t")
        df_all_collapse.to_csv(file_output_collapse, index=False, sep="\t")
        if df_all.empty:
            self.logger.error(f"'{self.sample_name}': No matching segments found in the BED file.")
            return

        self.regions = df_all_collapse[["chromosome", "start", "stop"]].to_dict(orient="records")
        self.logger.debug(f"'{self.sample_name}': {len(self.regions)=} {self.regions=}.")

        self.progress_dict[self.task_id] = {
            "progress": 4,
            "total": 7,
            "description": f"[cyan]'{self.sample_name}':Found corresponding chr pos"
        }
        # Step 4: Process regions
        self.compute_intersection()
        self.build_walks()
        self.build_segments()

        # Log completion
        self.progress_dict[self.task_id] = {
            "progress": 7,
            "total": 7,
            "description": f"[cyan]'{self.sample_name}': End processing"
        }

    def build_fasta(self):
        """
        Build FASTA sequences from the GFA walks.

        This method constructs FASTA sequences from the GFA walks stored in `gfa_walk_list`. It processes each walk,
        extracts the segments, and builds the corresponding sequence. The sequences are then stored in `sequences_list`.
        """
        total = len(self.gfa_walk_list)
        self.logger.debug(f"'{self.sample_name}': Build fasta of {total} walks")
        # Accumuler les séquences en utilisant une liste pour une meilleure performance
        records = []
        for walk in self.gfa_walk_list:
            # Extraction des informations du walk
            _, sample_name, haplotype_index, chromosome_name, walk_chromosome_start, walk_chromosome_stop, segments_order = walk.split(
                "\t")

            #pour calculer les coordonnées sur les samples target
            walk_chromosome_start = int(walk_chromosome_start)
            walk_chromosome_stop = int(walk_chromosome_stop)
            reel_walk_chr_start = walk_chromosome_start
            reel_walk_chr_stop = walk_chromosome_stop

            # calculate offset for first and last segment
            if self.sample_name == self.sample_name_query:
                self.offset_first = self.start_query - int(walk_chromosome_start)
                self.offset_last = int(walk_chromosome_stop) - self.stop_query

            # Traitement des segments
            segments = segments_order.replace('>', ',+').replace('<', ',-').split(',')[1:]
            nb_segments = len(segments)
            seq_objs = []
            # Accumulation des séquences
            self.logger.debug(f"'{self.sample_name}': Build fasta of {nb_segments} segments")
            for pos, segment in enumerate(segments):
                segment_id = segment.strip('+-')
                orient = segment[0]
                seq = Seq(self.dict_segments_sequence[segment_id])

                if orient == "-":
                    seq = seq.reverse_complement()

                if segment_id == self.segment_id_first_query :
                    if pos == 0 :
                        if orient == self.segment_id_first_strand:
                            seq = seq[self.offset_first:]
                            reel_walk_chr_start=walk_chromosome_start + self.offset_first

                    elif pos == len(segments):
                        if orient != self.segment_id_first_strand:
                            seq = seq[:-self.offset_first]
                            reel_walk_chr_stop = walk_chromosome_stop - self.offset_first

                if segment_id == self.segment_id_last_query :
                    if pos == 0 :
                        if orient != self.segment_id_last_strand:
                            seq = seq[self.offset_last:]
                            reel_walk_chr_start = walk_chromosome_start + self.offset_last

                    elif pos == len(segments):
                        if orient == self.segment_id_last_strand:
                            seq = seq[:-self.offset_last]
                            reel_walk_chr_stop = walk_chromosome_stop - self.offset_last
                        

                seq_objs.append(seq)

            if self.sample_name == self.sample_name_query:
                # Construction de l'identifiant de séquence
                seq_name = f"{self.sample_name}-{self.chromosome_query}:{reel_walk_chr_start}-{reel_walk_chr_stop} "
                record = SeqRecord(Seq(""), id=seq_name, name=seq_name, description="")
            else :
                seq_name = f"{self.sample_name}-{chromosome_name}:{reel_walk_chr_start}-{reel_walk_chr_stop}"
                description_seq = f"SEQ_LEN={reel_walk_chr_stop - reel_walk_chr_start}|QUERY={self.sample_name_query}-{self.chromosome_query}:{self.start_query}-{self.stop_query}"
                record = SeqRecord(Seq(""), id=seq_name, name=seq_name, description=description_seq)

            # Concaténation de toutes les séquences en une seule opération
            record.seq = sum(seq_objs, Seq(""))
            records.append(record)
        # Mise à jour de la liste des séquences
        self.sequences_list.extend(records)
        self.logger.info(f"'{self.sample_name}': End of build_fasta")

@dataclass
class GFA:
    """
    Class GFA manages processing of a GFA (Graph Alignment) file, handling various components, including headers, segments,
    links, and walks. It integrates with logging, threading, and progress monitoring tools to perform file parsing, data
    storage, and data transformation tasks.

    This class is designed to parse a Graph Fragment Assembly (GFA) file, extract relevant information, and organize it
    for downstream data analysis and file generation. It includes functionality to process headers, segments, links, and
    walks, save data to specific folder structures, and generate BAM and BED files. Additionally, this class offers
    optimization with threading and progress bars to track file parsing and sorting operations.

    Attributes
    ----------
    gfa_path : Path
        Path to the GFA file.
    threads : int
        Number of threads to use for operations. Defaults to 1.
    logger : logging.Logger
        Logger object for logging progress and details. Defaults to a logger named "GraTools".
    gfa_name : str
        Name of the GFA file without extensions. Defaults to None.
    version : float
        Version extracted from the GFA header. Defaults to None.
    header_gfa : list
        List to store header lines from the GFA file. Defaults to an empty list.
    sample_reference : str
        Reference sample name extracted from the GFA header. Defaults to None.
    bam_segments_file : Path
        Path to the BAM file corresponding to extracted segments. Defaults to None.
    dict_samples_chrom : defaultdict
        Dictionary mapping samples to their chromosomes with fragment details. Defaults to an empty defaultdict of OrderedDict.
    dict_segments_size : defaultdict
        Dictionary to store the size information for each segment. Defaults to an empty defaultdict of int.
    dict_segments_samples : defaultdict
        Dictionary mapping segments to respective samples. Defaults to an empty defaultdict of list.
    dict_samples_bed : defaultdict
        Dictionary mapping samples to their BED files. Defaults to an empty defaultdict of OrderedDict.
    works_path : Path
        Path to the working directory where processed files and data will be stored. Defaults to None.
    bed_path : Path
        Path to the folder where BED files will be stored. Defaults to None.
    bam_path : Path
        Path to the folder where BAM files will be stored. Defaults to None.
    found_minigraph : bool
        Flag to indicate detection of 'MINIGRAPH' in the samples. Defaults to False.
    index_links: bool
        save links to database
    """
    gfa_path: Path
    threads: int = 1
    logger: logging.Logger = field(default_factory=lambda: logging.getLogger("GraTools"))
    gfa_name: str = None
    version: str = None
    header_gfa: list = field(default_factory=list, repr=True)
    sample_reference: str = None
    bam_segments_file: Path = None
    dict_samples_chrom: defaultdict = field(default_factory=lambda: defaultdict(OrderedDict), repr=True)
    dict_segments_size: defaultdict = field(default_factory=lambda: defaultdict(int), repr=False)
    dict_segments_samples: defaultdict = field(default_factory=lambda: defaultdict(list), repr=False)
    dict_samples_bed: defaultdict = field(default_factory=lambda: defaultdict(OrderedDict), repr=True)
    works_path: Path = None
    bed_path: Path = None
    bam_path: Path = None
    found_minigraph: bool = False
    index_links: bool = True
    db_links: GfaDatabase = None

    # Comptages et accumulations pour statistiques
    segment_count = 0
    total_segment_length = 0
    link_count = 0
    degrees = defaultdict(int)
    walks_count = 0
    max_walk_rank = 0
    sum_rank0_length = 0
    input_genome_size = 0  # Cumul de la taille de tous les chemins (paths)
    walks_info = []  # Liste des infos sur chaque chemin (dict avec nom, taille, nombre de nœuds)

    # Compteurs pour links spécifiques
    inverted_links_count = 0
    negative_links_count = 0
    self_links_count = 0

    # Pour suivre les segments n'ayant jamais été connectés
    isolated_segments = set()  # On ajoute chaque segment et on retire s'il est connecté

    def __post_init__(self):
        """Initialize paths and directories, then parse the GFA file and tag the BAM file."""
        start_time = datetime.now()
        if not self.gfa_path.exists() or not self.gfa_path.is_file():
            self.logger.error(f"File '{self.gfa_path}' does not exist or is not a file.")

        suffixes = ''.join(self.gfa_path.suffixes)
        if ".gz" in suffixes:
            self.gfa_name = self.gfa_path.name.replace(''.join(self.gfa_path.suffixes[-2:]), '')
        elif ".gfa" in suffixes:
            self.gfa_name = self.gfa_path.stem

        self.works_path = self.gfa_path.parent / f"{self.gfa_name}_GraTools_INDEX"
        self.works_path.mkdir(exist_ok=True, parents=True)
        self.bed_path = self.works_path / "bed_files"
        self.bed_path.mkdir(exist_ok=True, parents=True)
        self.bam_path = self.works_path / "bam_files"
        self.bam_path.mkdir(exist_ok=True, parents=True)

        self.bam_segments_file = self.bam_path / f'{self.gfa_name}.bam'
        self.header_gfa_file = self.works_path / f'header_{self.gfa_name}.txt'
        self.stats_file = self.works_path / f'stats_{self.gfa_name}.txt'

        self.db_file_path = self.works_path / f'links_{self.gfa_name}.db'
        self.db_links = GfaDatabase(self.db_file_path)
        if self.db_links.db_is_not_empty():
            self.logger.error("Database links already contains data.")

        # Initialize line type counter
        self.line_type_counts = Counter()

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

        # Lancer le parsing du fichier GFA et les traitements associés
        self.parse_gfa()
        self.tag_bam()
        self.save_samples_chrom()
        self.save_header()
        self.save_samples_bed()
        if self.index_links and self.db_links is not None:
            # Création des index après les insertions pour améliorer les performances des requêtes
            self.db_links.create_indexes()
            self.logger.info(f"Save database links to {self.db_file_path.name}")
            # On peut garder la DB ouverte pour la connectivité
        self.compute_statistics()
        self.db_links.close()
        elapsed_time = datetime.now() - start_time
        self.logger.info(f"Index execution time: {str(elapsed_time)}")



    def save_header(self):
        """Save the header information in a text file."""
        self.logger.info("Saving header")
        with open(self.header_gfa_file, "w") as f:
            # Add name of GFA to check if same as bam and bed
            f.write("\n".join(self.header_gfa))

    def save_samples_chrom(self):
        """Save the samples and their corresponding chromosomes in a text file."""
        self.logger.info(f"Saving samples and corresponding chromosomes")
        with open(self.works_path / "samples_chrom.txt", "w") as f:
            for sample in self.dict_samples_chrom.keys():
                dict_chroms = self.dict_samples_chrom[sample]
                for chrom in sorted(dict_chroms.keys(), key=human_sort_key):
                    fragments = dict_chroms[chrom]
                    for fragment in fragments:
                        txt = f"{sample}\t{chrom}\t{fragment}\n"
                        f.write(txt)

    def save_samples_bed(self):
        """Save and sort the sample segments in a BED file."""
        nb_bed = len(self.dict_samples_bed)
        # Initialize the progress bar
        task_id = self.progress.add_task(
            f"GFA parsing progress: Sorting samples chromosomes, and segments in {nb_bed} BED file", total=nb_bed,
            visible=True)

        def process_bed_file(bed_file):
            # Close the file before proceeding with sorting
            bed_file.close()
            bed_path = bed_file.name
            sample_bed = BedTool(bed_path)
            # Sort the BED file using pybedtools with specific sorting options if necessary
            sorted_bed = sample_bed.sort()
            # Save the sorted file (you can replace the original file or create a new one)
            sorted_bed.saveas(bed_path)
            # Update the progress bar
            self.progress.update(task_id, advance=1)

        with self.progress:
            with ThreadPoolExecutor() as executor:
                futures = [executor.submit(process_bed_file, bed_file) for sample, bed_file in
                           self.dict_samples_bed.items()]
                wait(futures)

    # -------------------- Parsing du GFA -------------------- #
    def parse_gfa(self):
        """
        Parcourt le fichier GFA pour traiter en une seule passe les lignes :
          - 'H' pour l'en-tête,
          - 'S' pour les segments (mise à jour du fichier BAM et statistiques),
          - 'L' pour les liens (mise à jour de la DB si activée et statistiques),
          - 'W' pour les walks (mise à jour des informations sur les chemins et chromosomes).
        """
        self.logger.info(f"Creating Gratools files into: {self.works_path}")
        self.logger.info(f"Parsing GFA '{self.gfa_path.name}'")
        header = {'HD': {'VN': '1.0'}}
        open_fn = gzip.open if ".gz" in self.gfa_path.suffix else open
        total_lines = sum(1 for _ in open_fn(self.gfa_path, "rt"))

        # Définition du batch pour les insertions (par exemple 10 000 lignes par commit)
        batch_size = 100000
        links_batch = set()

        # Create the progress task
        task_id = self.progress.add_task("GFA parsing progress...", total=total_lines, visible=True)
        with (open_fn(self.gfa_path, "rt") as gfa_file_in,
              AlignmentFile(self.bam_segments_file, "wb", header=header,
                            threads=self.threads) as bam_file_out, self.progress):
            current_type = None
            for line in gfa_file_in:
                # Update the progress bar
                self.progress.advance(task_id, 1)
                line = line.strip("\n")

                line_type = line[0]  # First character to identify the type
                # If the type changes, update the description
                if line_type != current_type:
                    current_type = line_type
                    self.progress.update(task_id, description=f"GFA parsing progress: processing type: {current_type}")

                # Select Header line
                if line.startswith("H"):
                    self.header_gfa.append(line)
                    tab_line = line.split("\t")
                    self.version = tab_line[1].split(":")[-1]
                    self.sample_reference = tab_line[2].split(":")[-1]
                # Select Segment line
                elif line.startswith("S"):
                    self._write_bam(line, bam_file_out)
                # Select Link line
                elif line.startswith("L"):
                    link = self._parse_link_line(line)
                    if link:
                        self.link_count += 1
                        # Màj des degrés (pour le calcul du degré moyen et dead ends)
                        self.degrees[link.seg_id_1] += 1
                        self.degrees[link.seg_id_2] += 1
                        # Lorsqu'un lien est traité, les segments sont considérés connectés
                        self.isolated_segments.discard(link.seg_id_1)
                        self.isolated_segments.discard(link.seg_id_2)
                        links_batch.add(link)
                        if len(links_batch) >= batch_size:
                            self.db_links.batch_insert_links(links_batch)
                            links_batch = set()
                elif line.startswith("W"):
                    self._parse_walk_line(line)
        self.progress.remove_task(task_id)
        if self.found_minigraph:
            self.logger.warning(
                f"Found sample 'MINIGRAPH'. This sample will be ignored but check issue https://github.com/ComparativeGenomicsToolkit/cactus/pull/1050")
        # add last link if < batch size
        if links_batch and self.index_links:
            self.db_links.batch_insert_links(links_batch)

    # -------------------- Méthodes internes de parsing -------------------- #
    def _parse_walk_line(self, line):
        """Parse a walk line from a GFA file to extract relevant information."""
        try:
            type_line, sample_name, haplotype_index, chromosome_name, chromosome_start, chromosome_stop, segments_order = line.split(
                "\t")
        except ValueError:
            raise ValueError(f"Invalid walk line: '{line}'")

        if "MINIGRAPH" in sample_name.upper():
            self.found_minigraph = True
            return

        # Ensure that sample/chromosome entries exist using setdefault
        self.dict_samples_chrom.setdefault(sample_name, {}).setdefault(chromosome_name, []).append(
            f"{chromosome_start}\t{chromosome_stop}")

        # Convert starting chromosome coordinate to int
        seg_start_chr = int(chromosome_start)

        # Process the segments in the path.
        # Replace '>' with ',+' and '<' with ',-', then split on commas.
        # Here, we ignore the first element if needed.
        segments = segments_order.replace('>', ',+').replace('<', ',-').split(",")[1:]
        current_rank = len(segments)
        self.walks_count += 1
        if current_rank > self.max_walk_rank:
            self.max_walk_rank = current_rank

        # Add the length of the segment at rank 0 (if available)
        first_seg = segments[0].strip("+-")
        if first_seg in self.dict_segments_size:
            self.sum_rank0_length += self.dict_segments_size[first_seg]

        # Open the BED file for the sample only once, if not already open.
        bed_file = self.dict_samples_bed.setdefault(sample_name, open(self.bed_path / f"{sample_name}.bed", "a"))

        # Loop through each segment in the path and update statistics and BED file
        walk_length = 0
        for seg in segments:
            seg_only = seg.strip("+-")
            # Update dict_segments_samples: list of occurrences per segment.
            self.dict_segments_samples.setdefault(seg_only, []).append(
                f"{sample_name};{chromosome_name};{haplotype_index}")
            # Get segment size (default to 0 if unknown)
            seg_size = self.dict_segments_size.get(seg_only, 0)
            walk_length += seg_size
            seg_stop_chr = seg_start_chr + seg_size
            # Create the BED line
            line_bed = f"{chromosome_name}\t{seg_start_chr}\t{seg_stop_chr}\t{seg}\t{chromosome_start}:{chromosome_stop}\t{haplotype_index}"
            bed_file.write(line_bed + "\n")
            seg_start_chr = seg_stop_chr

        self.input_genome_size += walk_length
        self.walks_info.append({
            "Path": f"{sample_name}_{chromosome_name}_{haplotype_index}",
            "Sequence [bp]": walk_length,
            "Segments": current_rank
        })
    def _parse_link_line(self, line):
        """Build a dictionary to store the links between segments in a GFA file."""
        parts = line.split("\t")
        if len(parts) < 5:
            raise ValueError(f"Invalid link line: '{line}'")
        type_line, seg_id_1, orient_char_1, seg_id_2, orient_char_2, *rest = parts
        # Update the line type counter
        self.line_type_counts[type_line] += 1
        # Convertir les orientations en entier : 1 pour "+" et -1 pour "-"
        orient_seg_1 = 1 if orient_char_1 == "+" else -1
        orient_seg_2 = 1 if orient_char_2 == "+" else -1
        # Comptabiliser les links spécifiques
        if seg_id_1 == seg_id_2:
            self.self_links_count += 1
        if orient_seg_1 * orient_seg_2 < 0:
            self.inverted_links_count += 1
        if orient_seg_1 == -1 and orient_seg_2 == -1:
            self.negative_links_count += 1
        # On définit l'orientation clé identique à l'orientation (à adapter si besoin.)
        return LinkInfo(seg_id_1, orient_seg_1, orient_seg_1, seg_id_2, orient_seg_2, orient_seg_2)

    def _write_bam(self, line, bam_file_out):
        """
        Write a line from a GFA file to a BAM file.

        Args:
            line (str): A line from a GFA file containing segment information.
            bam_file_out (pysam.AlignmentFile): The BAM file to write the segment information to.

        Returns:
            None

        This function takes a line from a GFA file and writes it to a BAM file. It first splits the line into its components: `line_type`, `seg_id`, `sequence`, and `supp`. It then adds the segment size to a dictionary and creates an AlignedSegment object with the segment information. The AlignedSegment object is then written to the BAM file.

        The function assumes that the BAM file has already been opened and is passed as the `bam_file_out` parameter.

        Note:
            - The `line_type` is not used in this function.
            - The `sequence` is used as the query sequence for the AlignedSegment object.
            - The `supp` is used as the value for the "SU" tag in the AlignedSegment object.
            - The "SW" tag is commented out in the AlignedSegment object.

        """
        try:
            type_line, seg_id, sequence, *supp = line.split("\t")
        except ValueError:
            raise ValueError(f"Invalid segment line: '{line}'")

        # Update the line type counter
        self.line_type_counts[type_line] += 1
        seg_length = len(sequence)
        # Add segment size to dict
        self.dict_segments_size[seg_id] = seg_length
        self.segment_count += 1
        self.total_segment_length += seg_length
        # Lorsqu'un segment est traité, on l'ajoute aux segments isolés (pour la connectivité)
        self.isolated_segments.add(seg_id)

        # Create segment to write
        segment = AlignedSegment()
        segment.query_name = seg_id
        segment.flag = 4
        segment.reference_name = "*"
        segment.reference_start = 0
        segment.mapping_quality = 255
        segment.cigarstring = "1M"
        segment.next_reference_name = "*"
        segment.next_reference_start = 0
        segment.template_length = 0
        segment.query_sequence = sequence
        segment.query_qualities = qualitystring_to_array("*" * seg_length)
        segment.tags = (("SU", ','.join(supp)),)
        bam_file_out.write(segment)

    def tag_bam(self):
        """
        Tags the BAM file with the given dictionary of segment links and segment samples.

        This function takes the `self.bam_segments_file` and uses the `Bam` class to tag it with the
        `self.dict_segments_samples` dictionary. The resulting tagged BAM file
        is then assigned to `self.bam_segments_file`.

        Parameters:
            self (object): The instance of the class.

        Returns:
            None
        """
        bam = GratoolsBam(bam_path=self.bam_segments_file)
        self.bam_segments_file = bam.tag(dict_segments_samples=self.dict_segments_samples)

    # -------------------- Calcul de la connectivité via DB -------------------- #
    def _get_connected_component(self, start_seg):
        """
        Exécute une requête récursive SQL sur la DB pour récupérer l'ensemble des segments connectés à start_seg.
        """
        cursor = self.db_links.conn.cursor()
        query = """
        WITH RECURSIVE comp(seg) AS (
            SELECT ? 
            UNION
            SELECT seg_id_2 FROM links JOIN comp ON links.seg_id_1 = comp.seg
            UNION
            SELECT seg_id_1 FROM links JOIN comp ON links.seg_id_2 = comp.seg
        )
        SELECT seg FROM comp;
        """
        cursor.execute(query, (start_seg,))
        return set(row[0] for row in cursor.fetchall())

    # def compute_statistics(self):
    #     """
    #     Retourne un dictionnaire contenant l'ensemble des statistiques calculées
    #     pendant le parsing (sans avoir à re-parcourir le fichier).
    #     La connectivité est calculée via une requête SQL récursive si l'indexation est activée.
    #     """
    #     self.logger.info("Computing statistics")
    #     avg_segment_length = self.total_segment_length / self.segment_count if self.segment_count else 0
    #     avg_degree = (2 * self.link_count) / self.segment_count if self.segment_count else 0
    #     max_degree = max(self.degrees.values()) if self.degrees else 0
    #
    #     # Connectivité (uniquement si l'index DB est activée)
    #     components = []
    #     if self.index_links and self.db_links is not None:
    #         visited = set()
    #         for seg in self.dict_segments_size.keys():
    #             if seg not in visited:
    #                 comp = self._get_connected_component(seg)
    #                 components.append(comp)
    #                 visited.update(comp)
    #         num_connected_components = len(components)
    #         largest_cc_length = max((sum(self.dict_segments_size[s] for s in comp) for comp in components), default=0)
    #         largest_comp = max(components, key=lambda comp: len(comp)) if components else set()
    #         disconnected_components = [comp for comp in components if comp != largest_comp]
    #         num_disconnected_components = len(disconnected_components)
    #         total_length_disconnected = sum(
    #             sum(self.dict_segments_size[s] for s in comp) for comp in disconnected_components)
    #     else:
    #         num_connected_components = 0
    #         largest_cc_length = 0
    #         num_disconnected_components = 0
    #         total_length_disconnected = 0
    #
    #     dead_ends = sum(1 for d in self.degrees.values() if d == 1)
    #     num_isolated_components = len(self.isolated_segments)
    #     num_bubbles = 0  # Détection de bubbles non implémentée ici
    #
    #     # Regroupement des statistiques par catégorie
    #     stats = {
    #         "Segments": {
    #             "Segments Count": self.segment_count,
    #             "Total Segment Length": self.total_segment_length,
    #             "Average Segment Length": avg_segment_length,
    #             "Sum of Rank-0 Segment Lengths": self.sum_rank0_length,
    #         },
    #         "Links": {
    #             "Links Count": self.link_count,
    #             "Max Degree": max_degree,
    #             "Average Degree": avg_degree,
    #         },
    #         "Walks": {  # Anciennement "Paths"
    #             "Walks Count": self.walks_count,
    #             "Max Walk Rank": self.max_walk_rank,
    #         },
    #         "Graph Structure": {
    #             "Connected Components Count": num_connected_components,
    #             "Largest Connected Component Length": largest_cc_length,
    #             "Dead Ends Count": dead_ends,
    #             "Disconnected Components Count": num_disconnected_components,
    #             "Total Length of Disconnected Components": total_length_disconnected,
    #             "Isolated Components Count": num_isolated_components,
    #         }
    #     }
    #     # Aplatir les stats groupées pour construire un DataFrame
    #     flat_stats = [
    #         (group, metric, value)
    #         for group, metrics in stats.items()
    #         for metric, value in metrics.items()
    #     ]
    #     df_stats = DataFrame(flat_stats, columns=['Category', 'Metric', 'Value'])
    #     df_stats['Value'] = df_stats['Value'].round(2)
    #     df_stats.to_csv(self.stats_file, sep="\t", index=False)
    #
    #     self.logger.info(f"Saved categorized statistics to {self.stats_file.name}")


    def compute_statistics(self):
        """
        Retourne un dictionnaire contenant l'ensemble des statistiques calculées pendant le parsing,
        réparties par catégories. Certaines statistiques additionnelles sont calculées ici.
        """
        self.logger.info("Computing statistics")
        avg_segment_length = self.total_segment_length / self.segment_count if self.segment_count else 0
        avg_degree = (2 * self.link_count) / self.segment_count if self.segment_count else 0
        max_degree = max(self.degrees.values()) if self.degrees else 0

        # Graph basic stats
        ne_ratio = self.segment_count / self.link_count if self.link_count else 0
        # Graph size [bp] = total segment length
        graph_size = self.total_segment_length
        # Input genomes size [bp] = total sequence of all paths
        input_genome_size = self.input_genome_size
        compress_ratio = input_genome_size / graph_size if graph_size else 0

        # Segment length: average and median
        node_lengths = list(self.dict_segments_size.values())
        median_node_length = np.median(node_lengths) if node_lengths else 0

        # Top 5% node lengths
        if node_lengths:
            top5_count = max(1, int(0.05 * len(node_lengths)))
            top5_nodes = sorted(node_lengths, reverse=True)[:top5_count]
            avg_top5_length = np.mean(top5_nodes)
            median_top5_length = np.median(top5_nodes)
        else:
            avg_top5_length = median_top5_length = 0

        # Histogram: Définir quelques bins simples
        bins = [0, 500, 1000, 2000, float('inf')]
        bin_labels = ["0-500", "500-1000", "1000-2000", "2000+"]
        hist, _ = np.histogram(node_lengths, bins=bins)
        bin_counts = dict(zip(bin_labels, hist))

        # Similarity & Depth: pour chaque node, similarity = nombre de samples uniques, depth = nombre total d'occurrences
        similarities = []
        depths = []
        for seg, samples in self.dict_segments_samples.items():
            similarities.append(len(set(samples)))
            depths.append(len(samples))
        sim_mean = np.mean(similarities) if similarities else 0
        sim_median = np.median(similarities) if similarities else 0
        sim_std = np.std(similarities) if similarities else 0
        depth_mean = np.mean(depths) if depths else 0
        depth_median = np.median(depths) if depths else 0
        depth_std = np.std(depths) if depths else 0

        # Graph density: pour un graphe non orienté
        if self.segment_count > 1:
            graph_density = (2 * self.link_count) / (self.segment_count * (self.segment_count - 1))
        else:
            graph_density = 0

        # Connectivité via DB (si activée)
        components = []
        if self.index_links and self.db_links is not None:
            visited = set()
            for seg in self.dict_segments_size.keys():
                if seg not in visited:
                    comp = self._get_connected_component(seg)
                    components.append(comp)
                    visited.update(comp)
            num_connected_components = len(components)
            largest_cc_length = max((sum(self.dict_segments_size[s] for s in comp) for comp in components), default=0)
            largest_comp = max(components, key=lambda comp: len(comp)) if components else set()
            disconnected_components = [comp for comp in components if comp != largest_comp]
            num_disconnected_components = len(disconnected_components)
            total_length_disconnected = sum(
                sum(self.dict_segments_size[s] for s in comp) for comp in disconnected_components)
        else:
            num_connected_components = 0
            largest_cc_length = 0
            num_disconnected_components = 0
            total_length_disconnected = 0

        dead_ends = sum(1 for d in self.degrees.values() if d == 1)
        num_isolated_components = len(self.isolated_segments)

        # Regroupement des statistiques par catégories
        stats = {
            "Graph Stats": {
                "Walks Count": self.walks_count,
                "Samples Count": len(self.dict_samples_chrom),
                "Segments Count": self.segment_count,
                "Links Count": self.link_count,
                "Segments/Links Ratio": ne_ratio,
                "Graph Size [bp]": graph_size,
                "Input Genomes Size [bp]": input_genome_size,
                "Compress Ratio": compress_ratio,
                "Graph Density": graph_density,
            },
            "Segment Stats": {
                "Average Segment Length": avg_segment_length,
                "Median Segment Length": median_node_length,
                "Top 5% Avg Segment Length": avg_top5_length,
                "Top 5% Median Segment Length": median_top5_length,
            },
            "Bins (Segment Length)": bin_counts,
            "Similarity & Depth": {
                "Similarity Mean": sim_mean,
                "Similarity Median": sim_median,
                "Similarity Std": sim_std,
                "Depth Mean": depth_mean,
                "Depth Median": depth_median,
                "Depth Std": depth_std,
            },
            "Links Stats": {
                "Max Degree": max_degree,
                "Average Degree": avg_degree,
                "Inverted Links": self.inverted_links_count,
                "Negative Links": self.negative_links_count,
                "Self Links": self.self_links_count,
            },
            "Graph Structure": {
                "Connected Components Count": num_connected_components,
                "Largest Connected Component Length": largest_cc_length,
                "Dead Ends Count": dead_ends,
                "Disconnected Components Count": num_disconnected_components,
                "Total Length of Disconnected Components": total_length_disconnected,
                "Isolated Components Count": num_isolated_components,
            }
        }

        # Aplatir le dictionnaire pour construire un DataFrame
        flat_stats = []
        for category, metrics in stats.items():
            if isinstance(metrics, dict):
                for metric, value in metrics.items():
                    flat_stats.append((category, metric, value))
            else:
                flat_stats.append((category, "", metrics))
        df_stats = DataFrame(flat_stats, columns=['Category', 'Metric', 'Value'])

        # Appliquer un format intelligent directement sur la colonne 'Value'
        df_stats['Value'] = df_stats['Value'].apply(
            lambda x: f"{x:.2e}" if isinstance(x, (int, float)) and x < 1e-3 else f"{x:.2f}" if isinstance(x, (
            int, float)) else x
        )

        df_stats.to_csv(self.stats_file, sep="\t", index=False)
        self.logger.info(f"Saved categorized statistics to {self.stats_file.name}")
        return stats

@dataclass
class GratoolsBam:
    """
    Class for handling BAM files, including indexing, segment extraction, tagging, and analysis.

    Attributes
    ----------
    bam_path : Path
        Path to the BAM file.
    threads : int
        Number of threads to use for operations. Defaults to 1.
    logger : logging.Logger
        Logger object for logging progress and details. Defaults to a logger named "GraTools".
    """
    bam_path: Path
    threads: int = 1
    logger: logging.Logger = field(default_factory=lambda: logging.getLogger("GraTools"))
    suffix: str = None
    works_path: Path = None
    gfa_name: str = None

    def __post_init__(self):
        """Initialize the progress tracker and index the BAM file."""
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
        self.index_bam()

    def index_bam(self):
        """
        Indexes the BAM file specified by `self.bam_path`.

        This method checks if the BAM file exists and if the index file is either missing or outdated. If the index file
        is missing or outdated, it re-indexes the BAM file.

        Returns:
            None
        """
        bam_index_path = self.bam_path.with_suffix('.bam.bai')
        # Check if the index exists or if the index is older than the BAM file
        if self.bam_path.exists() and (not bam_index_path.exists() or self.bam_path.stat().st_mtime > bam_index_path.stat().st_mtime):
            if bam_index_path.exists() and self.bam_path.stat().st_mtime > bam_index_path.stat().st_mtime:
                self.logger.info(f"Re-indexing BAM file '{self.bam_path.name}' because index is older than '{bam_index_path.stem}'")
            else:
                self.logger.info(f"Indexing BAM file '{self.bam_path.name}'")
            index(self.bam_path.as_posix())

    def _nb_segments_total(self) -> int:
        """
        Count the number of segments in the BAM file.

        Returns:
            int: The number of segments in the BAM file.
        """
        with AlignmentFile(self.bam_path.as_posix(), "rb", check_sq=False, threads=self.threads) as bam_file:
            total_segments = sum(1 for _ in bam_file)
            return total_segments

    def build_segments(self, list_segments: list = None):
        """
        Extract segments from a BAM file.

        Parameters:
            list_segments (list): A list of segment IDs to extract from the BAM file.

        Returns:
            tuple: A tuple containing the GFA segments list, segment samples dictionary, and segment sequence dictionary.
        """
        gfa_segments_list = []
        dict_segments_samples = defaultdict(list)
        dict_segments_sequence = defaultdict()

        with (tempfile.NamedTemporaryFile(mode='wb', dir=self.bam_path.parent.as_posix(), suffix='.bam') as bam_temp,
              tempfile.NamedTemporaryFile(mode='w', dir=self.bam_path.parent.as_posix(), suffix='.txt') as list_seg_file):
            # Write segment list to temporary file list_seg_file
            list_seg_file.writelines(f"{seg_id}\n" for seg_id in list_segments)
            list_seg_file.flush()

            # Run pysam view to extract list of segments written to temporary file list_seg_file
            bam = view('-hbN', list_seg_file.name, self.bam_path.as_posix())
            bam_temp.write(bam)
            bam_temp.flush()  # Save to file

            # Read bam as AlignmentFile
            with AlignmentFile(bam_temp.name, "rb", check_sq=False, threads=self.threads) as bam_file_filter:
                for segment in bam_file_filter.fetch(until_eof=True):
                    txt_segment = f"S\t{segment.query_name}\t{segment.query_sequence}\t{segment.get_tag('SU')}"
                    gfa_segments_list.append(txt_segment)
                    # Get samples on segment
                    txt_samples = segment.get_tag('SW')
                    dict_segments_samples[segment.query_name] = txt_samples.replace(',', ';').split(";")[:-1]
                    # Get sequence
                    dict_segments_sequence[segment.query_name] = segment.query_sequence
        return gfa_segments_list, dict_segments_samples, dict_segments_sequence

    def tag(self, dict_segments_samples: dict):
        """
        Add tags to the BAM file with the given dictionary data.

        Parameters:
            dict_segments_samples (dict): Dictionary containing segment samples.

        Returns:
            str: The path to the tagged segments BAM file.
        """
        segment_tag_path = self.bam_path.parent / "segments_tag.bam"
        nb_segments = len(dict_segments_samples)
        self.logger.info(f"Tagging {nb_segments} segments in BAM file: '{self.bam_path.name}'")

        with (AlignmentFile(self.bam_path.as_posix(), "rb", check_sq=False, threads=self.threads) as bam_file_in,
              AlignmentFile(segment_tag_path.as_posix(), "wb", template=bam_file_in, threads=self.threads) as bam_file_out):
            for segment in bam_file_in.fetch(until_eof=True):
                # add SW tag
                txt_seg_samples = ",".join(dict_segments_samples[segment.query_name])
                segment.set_tag("SW", f"{txt_seg_samples}", replace=False)  # Samples walks
                bam_file_out.write(segment)
        segment_tag_path.rename(self.bam_path)
        self.index_bam()
        return Path(segment_tag_path)

    def core_dispensable_ratio(self, nb_samples_gfa, input_as_number, shared_min=1, specific_max=None, filter_len=1):
        """
        Analyze and save segments core and dispensable ratio to CSV files.

        Parameters:
            nb_samples_gfa (int): Number of samples in the GFA file.
            shared_min (int): Minimum number of shared samples. Defaults to 1.
            specific_max (int): Maximum number of specific samples. Defaults to None.
            filter_len (int): Minimum length of segments to be considered. Defaults to 1.

        Returns:
            None
        """

        if shared_min < specific_max:
            self.logger.error(f"You tried to execute this function with {shared_min=} < {specific_max=}, keep in mind "
                              f"that shared_min is the minimum amout of individual that you consider as the core of your graph "
                              f"(and the specific_max is the maximum of your dispensable)")

        if input_as_number :
            if shared_min > nb_samples_gfa or specific_max > nb_samples_gfa :
                self.logger.error(f"You tried to execute this function with {shared_min=} and {specific_max=} "
                                  f"but the graph only have {nb_samples_gfa} individuals, please select a correct number of individuals or use --input_as_percentage mode")
        else :
            shared_min = round((shared_min*nb_samples_gfa)/100)
            specific_max = round((specific_max*nb_samples_gfa)/100)

        # Log initial info
        self.logger.info(f"Number of samples in GFA: {nb_samples_gfa}, {shared_min=}, {specific_max=}, {filter_len=}")
        # Initialize counters and dictionaries
        counter = Counter()
        dico_count_samples = defaultdict(int)
        dico_count_samples_filtered = defaultdict(int)

        # Read BAM file
        total_segments = self._nb_segments_total()
        task_id = self.progress.add_task(f"Processing segments progress...", total=total_segments, visible=True)
        with (AlignmentFile(self.bam_path, "rb", check_sq=False, threads=self.threads) as bam_file,
              self.progress):
            for segment in bam_file.fetch(until_eof=True):
                # seg_id = segment.query_name
                seg_length = len(segment.query_sequence)
                txt_samples = segment.get_tag('SW')
                samples_list = set(elm.split(";")[0] for elm in txt_samples.split(','))
                nb_samples_seg = len(samples_list)
                dico_count_samples[nb_samples_seg] += 1

                if nb_samples_seg >= shared_min:
                    counter['shared'] += 1
                    if seg_length >= filter_len:
                        counter['shared_filtered'] += 1
                elif nb_samples_seg <= specific_max:
                    counter['specific'] += 1
                    if seg_length >= filter_len:
                        counter['specific_filtered'] += 1
                if seg_length < filter_len:
                    counter['filtered'] += 1
                else:
                    dico_count_samples_filtered[nb_samples_seg] += 1

                self.progress.advance(task_id, advance=1)

        # Calculate percentages
        filtered_segments = total_segments - counter['filtered']
        percent_shared = (counter['shared'] / total_segments) * 100
        percent_specific = (counter['specific'] / total_segments) * 100
        percent_shared_filtered = (counter['shared_filtered'] / filtered_segments) * 100
        percent_specific_filtered = (counter['specific_filtered'] / filtered_segments) * 100
        percent_filtered = (filtered_segments / total_segments) * 100

        # Create and save DataFrame for segment info
        data = {
            "Category": ["Shared (core)", "Specific (disp)", "Filtered", "Shared (core) Filtered", "Specific (disp) Filtered"],
            "Count Segments": [counter['shared'], counter['specific'], filtered_segments, counter['shared_filtered'],
                               counter['specific_filtered']],
            "Total Segments": [total_segments, total_segments, total_segments, filtered_segments, filtered_segments],
            "Percentage": [percent_shared, percent_specific, percent_filtered, percent_shared_filtered,
                           percent_specific_filtered]
        }
        df_segments = DataFrame(data)
        core_dispensable_ratio_file = self.works_path.joinpath(f'{self.gfa_name}_shared_by_{shared_min}_specific_to_{specific_max}_filtered_{filter_len}_ratio{self.suffix}.csv')
        self.logger.info(f"Saving segments info to {core_dispensable_ratio_file}")
        df_segments.to_csv(core_dispensable_ratio_file, index=False)
        shared_console.print(df_segments.to_string(index=False))

    def depth_nodes_stat(self, nb_samples_gfa, filter_len=1):
        """
        Display general statistics about segments in the graph

        Parameters:
            nb_samples_gfa (int): Number of samples in the GFA file.
            filter_len (int): Minimum length of segments to be considered. Defaults to 1.
        Returns:
            None
        """

        # Log initial info
        self.logger.info(
            f"Number of samples in GFA: {nb_samples_gfa}, filter_len={filter_len}")
        # Initialize counters and dictionaries
        counter = Counter()
        dico_count_samples = defaultdict(int)
        dico_count_samples_filtered = defaultdict(int)

        # Read BAM file
        total_segments = self._nb_segments_total()
        task_id = self.progress.add_task(f"Processing segments progress...", total=total_segments, visible=True)
        with (AlignmentFile(self.bam_path, "rb", check_sq=False, threads=self.threads) as bam_file,
              self.progress):
            for segment in bam_file.fetch(until_eof=True):
                seg_id = segment.query_name
                seg_length = len(segment.query_sequence)
                txt_samples = segment.get_tag('SW')
                samples_list = set(elm.split(";")[0] for elm in txt_samples.split(','))
                nb_samples_seg = len(samples_list)
                dico_count_samples[nb_samples_seg] += 1


                if seg_length >= filter_len:
                        counter['shared_filtered'] += 1
                if seg_length >= filter_len:
                        counter['specific_filtered'] += 1
                if seg_length < filter_len:
                    counter['filtered'] += 1
                else:
                    dico_count_samples_filtered[nb_samples_seg] += 1

                self.progress.advance(task_id, advance=1)

        # Create and save DataFrame for sample count info
        df_samples = DataFrame(list(dico_count_samples.items()), columns=['Segment_depth', 'Segments'])
        df_samples['Percentage'] = (df_samples['Segments'] / df_samples['Segments'].sum()) * 100

        df_samples_filtered = DataFrame(list(dico_count_samples_filtered.items()),
                                        columns=['Segment_depth', 'Filtered_Segments'])
        df_samples = df_samples.merge(df_samples_filtered, on='Segment_depth', how='outer').fillna(0)
        df_samples['Filtered_Percentage'] = (df_samples['Filtered_Segments'] / df_samples[
            'Filtered_Segments'].sum()) * 100

        df_samples_sorted = df_samples.sort_values(by='Segment_depth').reset_index(drop=True)
        samples_info_file = self.works_path.joinpath(f'{self.gfa_name}_node_depth_filtered_{filter_len}_stat_samples{self.suffix}.csv')
        self.logger.info(f"Saving segments samples info to {samples_info_file}\n")
        df_samples_sorted.to_csv(samples_info_file, index=False)

        table = Table(title=f"Depth node statistics")
        table.add_column("Segment_depth", style="cyan")
        table.add_column("Segments", style="green")
        table.add_column("Percentage", style="green")
        table.add_column("Filtered_segments", justify="center")
        table.add_column("Filtered_Percentage", justify="center")

        for depth in range(0,len(df_samples_sorted['Segment_depth'])):
            table.add_row(f"{df_samples_sorted['Segment_depth'][depth]}",
                          f"{df_samples_sorted['Segments'][depth]}",
                          f"{df_samples_sorted['Percentage'][depth]:.2f}",
                          f"{df_samples_sorted['Filtered_Segments'][depth]}",
                          f"{df_samples_sorted['Filtered_Percentage'][depth]:.2f}")


        shared_console.print(table)


    def get_specific_and_shared_segments(self, samples_list_A=None, samples_list_B=None, filter_len=None, output_csv=None):
        """
        Count specific and shared segments based on the provided sample lists.

        Parameters:
            samples_list_A (list): List of samples to check for shared segments.
            samples_list_B (list): List of samples to check for specific segments.
            filter_len (int): Minimum length of segments to be considered.
            output_csv (bool) : output the segments in a csv file (if False, only print stats)

        Returns:
            segment_list_shared (list): List of segments id that are shared by the samples in samples_list_A, filtered.
            segment_list_specific (list): List of segments id that are specific to the samples in samples_list_A (not in the samples in samples_list_B), filtered.
        """
        samples_set_A = set(samples_list_A)
        self.logger.info(f"Shared on samples: {samples_list_A}")
        if samples_list_B:
            samples_set_B = set(samples_list_B)
            self.logger.info(f"Missing on samples: {samples_list_B}")
        # Counters for shared and specific segments
        counter = Counter()
        segment_list_shared=set()
        segment_list_specific=set()

        # Read the BAM file and count total segments
        total_segments = self._nb_segments_total()
        task_id = self.progress.add_task(f"Processing segments progress...", total=total_segments, visible=True)
        with (AlignmentFile(self.bam_path, "rb", check_sq=False, threads=self.threads) as bam_file,
              self.progress):
            for segment in bam_file.fetch(until_eof=True):
                # Get segment information
                seg_length = len(segment.query_sequence)
                if seg_length <= filter_len:
                    continue  # Skip segments shorter than filter length

                txt_samples = segment.get_tag('SW')
                samples_set_GFA_seg = set(elm.split(";")[0] for elm in txt_samples.split(','))

                # Check conditions for shared and specific segments
                # All elements of samples_list_A are in samples_list_GFA_seg
                if samples_set_A.issubset(samples_set_GFA_seg):
                    counter['counter_shared_A'] += 1
                    counter['counter_shared_A_length'] += seg_length
                    if output_csv:
                        segment_list_shared.add(segment.query_name)
                    # No elements of samples_list_B are in samples_list_GFA_seg
                    if samples_list_B and samples_set_B.isdisjoint(samples_set_GFA_seg):
                        counter['counter_specific'] += 1
                        counter['counter_specific_length'] += seg_length
                        if output_csv:
                            segment_list_specific.add(segment.query_name)
                self.progress.advance(task_id, advance=1)

        # Calculate percentages
        percent_shared_A = (counter['counter_shared_A'] / total_segments) * 100
        percent_specific = (counter['counter_specific'] / total_segments) * 100

        # Log results
        self.logger.info(
            f"Shared segments between {samples_list_A}: {counter['counter_shared_A']}/{total_segments} ({percent_shared_A:.2f}%)\tShared segments size: {counter['counter_shared_A_length']}")
        if samples_list_B:
            self.logger.info(f"Specific segments between {samples_list_A}:{counter['counter_specific']}/{total_segments} ({percent_specific:.2f}%)\tSpecific segments size: {counter['counter_specific_length']}")
        return segment_list_shared, segment_list_specific

    def get_segment_by_depth(self, total_samples, input_as_number, lower_bound, upper_bound, filter_len):
        """
        Recover segments based on the depth of samples within a specified percentage range.

        Parameters:
            total_samples (int): Total number of samples.
            input_as_number (bool) : User choice for input format (percentage or int)
            lower_bound (int): Lower bound of the interval.
            upper_bound (int): Upper bound of the interval.
            filter_len (int) : Minimum length for nodes

        Returns:
            dict: A dictionary of segments with their shared sample percentages.
        """

        if lower_bound > upper_bound:
            self.logger.error(f"You tried to execute this function with {lower_bound=} > {upper_bound=}")

        if input_as_number:
            self.logger.info(f"Parameters: {lower_bound=}; {upper_bound=};{filter_len=}")
        else:
            self.logger.info(f"Parameters: {lower_bound=}%; {upper_bound=}%;{filter_len=}")

        total_segments = self._nb_segments_total()
        segments = {}
        sample_loc_by_segment = {}

        if input_as_number:
            if lower_bound > total_samples or upper_bound > total_samples:
                self.logger.error(
                    f"You tried to execute this function with {lower_bound=} and {upper_bound=} "
                    f"but the graph only have {total_samples} individuals, please select a correct number of individuals or use --input_as_percentage mode")
        else:
            lower_bound = round((lower_bound * total_samples) / 100)
            upper_bound = round((upper_bound * total_samples) / 100)
            self.logger.info(f"Parameters : {lower_bound=} individuals; {upper_bound=} individuals;")

        query_chrom_set = set()
        segment_sample_map = defaultdict(list)

        # Read BAM to get segments
        task_id = self.progress.add_task(f"Reading BAM to get segments...", total=total_segments, visible=True)
        with (AlignmentFile(self.bam_path, "rb", check_sq=False, threads=self.threads) as bam_file, self.progress):
            for segment in bam_file.fetch(until_eof=True):
                seq_length = len(segment.query_sequence)
                if seq_length >= filter_len :
                    segment_field_sw_sample_chr = segment.get_tag('SW') # in bam ex: SW:Z:Aphrodite;chr1,Aphrodite;chr1,Aphrodite;chr1,Ganymedite;Ganymed_chr1,Ganymedite;Ganymed_chr1,Leonidas;Leonidas_chr1,Leonidas;Leonidas_chr1,Leonidas;Leonidas_chr1,Aphrodite;chr2,Ganymedite;Ganymed_chr2,Ganymedite;Ganymed_chr2,Ganymedite;Ganymed_chr2,Leonidass;Leonidas_chr2
                    
                    # seg.split(";")[0] sample (individu) ; seg.split(";")[1] chromosome
                    # samples_set_current_segment = set(seg.split(";")[0] for seg in segment_field_sw_sample_chr.split(','))
                    samples_set_current_segment = set()
                    samples_chrom_set_current_segment = set()

                    for seg in segment_field_sw_sample_chr.split(','):
                        sample, chrom = seg.split(";")[:2]
                        samples_set_current_segment.add(sample)
                        samples_chrom_set_current_segment.add((sample, chrom))

                    sample_shared_segment = len(samples_set_current_segment)
                    
                    # check percent of shared segment in [min_percent%, max_percent%]
                    if lower_bound <= sample_shared_segment <= upper_bound:
                        segments[segment.query_name] = sample_shared_segment

                        for sample, chrom in samples_chrom_set_current_segment:
                            query_chrom_set.add((sample, chrom, segment.query_name))
                            segment_sample_map[segment.query_name].append((sample, chrom))

                    self.progress.advance(task_id, advance=1)
            
            # lire tous les BED une seule fois et indexer
            bed_index = defaultdict(lambda: defaultdict(list))  # {sample: {(query_name, chrom): [(start, stop)]}}
            # get path qui correspond au directtory du directory du bam + suffix bed_files (super la structure XD)
            bed_path = f"{os.path.dirname(os.path.dirname(self.bam_path))}/bed_files"

            ens_test = set(sample for sample, _, _ in query_chrom_set)
            task_id = self.progress.add_task(f"Reading BAM to get segments...", total=len(ens_test), visible=True)
            for sample in ens_test:
                bed_file = f"{bed_path}/{sample}.bed"
                bed = BedTool(bed_file)

                for feature in bed:
                    chrom = feature.chrom
                    field = feature.fields[3]
                    # extract query_name a partir de +node ou -node
                    match = re.match(r"[+-](\S+)", field)
                    if match:
                        node = match.group(1)
                        if (sample, chrom, node) in query_chrom_set:
                            bed_index[sample][(node, chrom)].append((feature.start, feature.stop))
                
                self.progress.advance(task_id, advance=1)

            # reconstructuib sample_loc_by_segment partir de l'index
            sample_loc_by_segment = defaultdict(dict)
            task_id = self.progress.add_task(f"Reading BAM to get segments...", total=len(segment_sample_map), visible=True)
            for query_name, sample_chroms in segment_sample_map.items():
                for sample, chrom in sample_chroms:
                    positions = bed_index[sample].get((query_name, chrom), [])
                    if positions:
                        sample_loc_by_segment[query_name][sample] = [(chrom, start, end) for start, end in positions]

                self.progress.advance(task_id, advance=1)

        # print("segements", "segments", sample_loc_by_segment)

        return segments, sample_loc_by_segment
    


    def export_nodes_csv(self, output_csv_path: Path, size_threshold: int = 1000):
        """
        Export node information to a CSV file using pandas.

        Parameters:
            output_csv_path (Path): Path to the output CSV file.
            size_threshold (int): Threshold to classify nodes as 'long'. Default is 1000.

        Returns:
            None
        """
        self.logger.info(f"Exporting node information to {output_csv_path}")

        # List to store node information
        nodes_data = []

        # Count the total number of segments for progress display
        total_segments = self._nb_segments_total()
        task_id = self.progress.add_task("Exporting nodes...", total=total_segments, visible=True)

        with AlignmentFile(self.bam_path, "rb", check_sq=False, threads=self.threads) as bam_file, self.progress:
            for segment in bam_file.fetch(until_eof=True):
                # Node name
                node_name = segment.query_name
                # Node length
                node_length = len(segment.query_sequence)

                # Extract individuals with the node direction (SW tag)
                tag_sw = segment.get_tag('SW')
                if tag_sw:
                    samples = tag_sw.split(",")
                    formatted_samples = ";".join(samples)  # Proper format for Pandas
                else:
                    formatted_samples = "Unknown"

                # Determine the direction from the name
                direction = "+"
                if node_name.endswith("-"):
                    direction = "-"

                # Define if the node is "long"
                is_long_node = "Yes" if node_length > size_threshold else "No"

                # Add information to the list
                nodes_data.append({
                    "Node Name": node_name,
                    "Length": node_length,
                    "Sample IDs": formatted_samples,
                    "Direction": direction,
                    "Is Long Node": is_long_node
                })

                self.progress.advance(task_id, advance=1)

        # Create a pandas DataFrame
        df_nodes = DataFrame(nodes_data)

        # Export the DataFrame to CSV
        df_nodes.to_csv(output_csv_path, index=False)
        self.logger.info(f"CSV export completed: {output_csv_path}")
        print(f"Node information successfully exported to {output_csv_path}")



if __name__ == "__main__":
    bam_path_input = Path("/shared/home/sravel/annotation_fijiensism2/2024/mashtree/pangenome/Pf_graphv0/Pf_graphv0_GraTools/bam_files/Pf_graphv0.bam")
    # Créer une instance de la classe
    gratools_bam = GratoolsBam(bam_path=bam_path_input, threads=20)

    # Exporter les informations des nœuds en CSV avec un seuil de taille personnalisé
    output_csv_path = Path("/shared/home/sravel/annotation_fijiensism2/2024/mashtree/pangenome/Pf_graphv0/Pf_graphv0_GraTools/bam_files/output_nodes_info.csv")
    gratools_bam.export_nodes_csv(output_csv_path, size_threshold=1)

from collections import defaultdict, OrderedDict, Counter
from copy import deepcopy
from dataclasses import dataclass, field
import gzip
from rich import print
from pysam import AlignmentFile, AlignedSegment, qualitystring_to_array, index, view
import tempfile
from pybedtools import BedTool
from pandas import set_option, DataFrame
from Bio.Seq import Seq
from Bio.SeqRecord import SeqRecord
from rich.progress import Progress, BarColumn, TextColumn, TimeElapsedColumn, TimeRemainingColumn
from collections import namedtuple
import aiosqlite
from .logger_config import shared_console
from datetime import datetime
import numpy as np
import aiofiles
import uvloop
import sqlite3
import asyncio
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor

asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())

# Configure display precision of floats
set_option('display.precision', 2)


LinkInfo = namedtuple('LinkInfo', ('seg_id_1', 'orient_seg_1', 'orient_key_seg_1', 'seg_id_2', 'orient_seg_2', 'orient_key_seg_2'))

def human_sort_key(s: str) -> list:
    """
    Generate a sorting key for human-like sorting.

    Args:
        s (str): The string to generate a sorting key for.

    Returns:
        list: A list of integers and lowercase strings for sorting.
    """
    import re
    return [int(text) if text.isdigit() else text.lower() for text in re.split('([0-9]+)', s)]


# class GfaDatabase:
#     """
#     A class to manage a SQLite database for storing and querying GFA (Graphical Fragment Assembly) link data.
#     This class handles database creation, indexing, insertion, and retrieval operations efficiently.
#
#     Attributes:
#         db_file (Path): The file path of the SQLite database.
#         conn (sqlite3.Connection): The connection object to the SQLite database.
#     """
#
#     def __init__(self, db_file: Path):
#         """
#         Initialize the database connection and create the database if it does not exist.
#
#         Args:
#             db_file (Path): The file path of the SQLite database.
#         """
#         self.db_file = db_file
#         self.conn = self.create_db()
#
#     def create_db(self) -> sqlite3.Connection:
#         """
#         Create the SQLite database and the links table if they do not exist.
#         Sets up the database for efficient operations by configuring PRAGMA settings.
#
#         Returns:
#             sqlite3.Connection: The connection object to the SQLite database.
#         """
#         conn = sqlite3.connect(self.db_file.as_posix())
#         cursor = conn.cursor()
#         cursor.execute("PRAGMA synchronous = OFF")
#         cursor.execute("PRAGMA journal_mode = MEMORY")
#         cursor.execute('''
#             CREATE TABLE IF NOT EXISTS links (
#                 seg_id_1 TEXT,
#                 orient_seg_1 INTEGER,
#                 orient_key_seg_1 INTEGER,
#                 seg_id_2 TEXT,
#                 orient_seg_2 INTEGER,
#                 orient_key_seg_2 INTEGER
#             )
#         ''')
#         conn.commit()
#         return conn
#
#     def create_indexes(self) -> None:
#         """
#         Create indexes on the database columns to speed up segment queries.
#         Indexes are created on seg_id_1 and seg_id_2 for efficient lookups.
#         """
#         cursor = self.conn.cursor()
#         cursor.execute('CREATE INDEX IF NOT EXISTS idx_seg_id_1 ON links(seg_id_1)')
#         cursor.execute('CREATE INDEX IF NOT EXISTS idx_seg_id_2 ON links(seg_id_2)')
#         self.conn.commit()
#
#     def db_is_not_empty(self) -> bool:
#         """
#         Check if the database already contains any link data.
#
#         Returns:
#             bool: True if the database contains link data, False otherwise.
#         """
#         cursor = self.conn.cursor()
#         cursor.execute("SELECT COUNT(*) FROM links")
#         return cursor.fetchone()[0] > 0
#
#     def batch_insert_links(self, links_batch: list[LinkInfo]) -> None:
#         """
#         Insert a batch of links into the database using efficient bulk insertion.
#
#         Args:
#             links_batch (list of LinkInfo): A list of LinkInfo namedtuples to be inserted into the database.
#         """
#         cursor = self.conn.cursor()
#         cursor.executemany('''
#             INSERT INTO links (seg_id_1, orient_seg_1, orient_key_seg_1, seg_id_2, orient_seg_2, orient_key_seg_2)
#             VALUES (?, ?, ?, ?, ?, ?)
#         ''', links_batch)
#         self.conn.commit()
#
#     def query_links_by_segment(self, segment_id: str) -> list[tuple]:
#         """
#         Retrieve all links associated with a given segment ID.
#
#         Args:
#             segment_id (str): The segment ID to query.
#
#         Returns:
#             list of tuples: A list of tuples containing the link data associated with the segment ID.
#         """
#         cursor = self.conn.cursor()
#         cursor.execute('''
#             SELECT * FROM links WHERE seg_id_1 = ? OR seg_id_2 = ?
#         ''', (segment_id, segment_id))
#         return cursor.fetchall()
#
#     def test_query_links(self, segment_id: str) -> list[tuple]:
#         """
#         Retrieve and display all links associated with a given segment ID.
#         Links are categorized as "before" (where the segment appears in seg_id_2) or "after" (where it appears in seg_id_1).
#         The results are presented in a formatted table for better readability.
#
#         Args:
#             segment_id (str): The segment ID to query.
#
#         Returns:
#             list of tuples: A list of tuples containing the link data categorized as "before" or "after".
#         """
#         cursor = self.conn.cursor()
#
#         cursor.execute('''SELECT seg_id_1, orient_seg_1, orient_seg_2 FROM links WHERE seg_id_2 = ?''', (segment_id,))
#         before = cursor.fetchall()
#         cursor.execute('''SELECT seg_id_2, orient_seg_1, orient_seg_2 FROM links WHERE seg_id_1 = ?''', (segment_id,))
#         after = cursor.fetchall()
#
#         merged = [(seg, "before", o1, o2) for seg, o1, o2 in before] + [(seg, "after", o1, o2) for seg, o1, o2 in after]
#         merged.sort(key=lambda x: x[0])
#
#         table = Table(title=f"Links for segment {segment_id}")
#         table.add_column("Segment", style="cyan")
#         table.add_column("Position", style="green")
#         table.add_column("Orient 1", justify="center")
#         table.add_column("Orient 2", justify="center")
#
#         for seg, position, orient1, orient2 in merged:
#             table.add_row(seg, position, str(orient1), str(orient2))
#
#         shared_console.print(table)
#         return merged
#
#     def find_children_and_grandchildren(self, node_id: str) -> dict:
#         """
#         Find the children and grandchildren of a given node.
#
#         Args:
#             node_id (str): The ID of the node to query.
#
#         Returns:
#             dict: A dictionary containing children and grandchildren.
#         """
#         cursor = self.conn.cursor()
#
#         # Find children (nodes directly connected)
#         cursor.execute("SELECT seg_id_2 FROM links WHERE seg_id_1 = ?", (node_id,))
#         children = [row[0] for row in cursor.fetchall()]
#
#         # Find grandchildren (nodes connected to children)
#         grandchildren = []
#         for child in children:
#             cursor.execute("SELECT seg_id_2 FROM links WHERE seg_id_1 = ?", (child,))
#             grandchildren.extend([row[0] for row in cursor.fetchall()])
#
#         return {
#             "children": children,
#             "grandchildren": grandchildren
#         }
#
#     def close(self) -> None:
#         """
#         Close the database connection properly.
#         Ensures that all resources are released.
#         """
#         self.conn.close()

@dataclass
class SubGraph:
    """
    A class representing a subgraph in a genomic analysis pipeline.

    Attributes
    ----------
    bam_path : Path
        The file path to the BAM file.
    bed_path : Path
        The file path to the BED file.
    logger : logging.Logger
        The logger instance for logging messages. Defaults to a logger named "GraTools".
    sample_name : str
        The name of the sample. Defaults to None.
    sample_name_query : str
        The name of the sample query. Defaults to None.
    chromosome_query : str
        The chromosome name. Defaults to None.
    start_query : int
        The start position on the chromosome. Defaults to None.
    stop_query : int
        The stop position on the chromosome. Defaults to None.
    offset_first : int
        The offset for the first segment. Defaults to 0.
    offset_last : int
        The offset for the last segment. Defaults to 0.
    add_start_bases_first_segment : int
        Additional start bases for the first segment. Defaults to 0.
    intersect_bed : BedTool
        The BedTool object for intersected BED regions. Defaults to None.
    segment_id_set : OrderedDict
        A set of segment IDs. Defaults to an empty OrderedDict.
    segment_id_first_query : str
        The first segment ID in the query. Defaults to None.
    segment_id_first_strand : str
        The strand of the first segment ID. Defaults to None.
    segment_id_last_query : str
        The last segment ID in the query. Defaults to None.
    segment_id_last_strand : str
        The strand of the last segment ID. Defaults to None.
    segment_id_first : str
        The first segment ID. Defaults to None.
    segment_id_last : str
        The last segment ID. Defaults to None.
    works_path : Path
        The working directory path. Defaults to None.
    merge : int
        Merge parameter for BED operations. Defaults to None.
    gfa_walk_list : list
        A list of GFA walk strings. Defaults to an empty list.
    gfa_link_list : list
        A list of GFA link strings. Defaults to an empty list.
    gfa_segment_list : list
        A list of GFA segment strings. Defaults to an empty list.
    dict_segments_samples : defaultdict
        A dictionary mapping segments to samples. Defaults to an empty defaultdict.
    dict_segments_sequence : defaultdict
        A dictionary mapping segments to their sequences. Defaults to an empty defaultdict.
    sequences_list : list
        A list of sequence records. Defaults to an empty list.
    progress_dict : dict
        A dictionary to track progress. Defaults to None.
    task_id : int
        The task ID for progress tracking. Defaults to None.
    regions : list
        A list of regions. Defaults to None.
    intersected_results_by_regions : list
        A list of intersected results by regions. Defaults to None.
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
    task_id: int = None
    regions: list = None
    intersected_results_by_regions: list = None

    def __post_init__(self) -> None:
        """Initialize paths and directories."""
        suffixes = ''.join(self.bed_path.suffixes)
        if ".bed.gz" in suffixes:
            self.sample_name = self.bed_path.name.replace(''.join(self.bed_path.suffixes[-2:]), '')
        elif ".bed" in suffixes:
            self.sample_name = self.bed_path.stem
        else:
            self.logger.error(f"The file {self.bed_path} is not a bed file")

    def compute_intersection(self) -> None:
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

    def build_walks(self) -> None:
        """Build GFA walks and links from the intersected BED regions."""
        self.logger.info(f"'{self.sample_name}': Building subgraph GFA walks and links")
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

                # Save first and last segment for build_fasta on sample_query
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

                    self._build_links(list(segments_order))
                    seg_path = "".join(segments_order).replace("+", ">").replace("-", "<")
                    walk_list_fragment.append(seg_path)
                    txt_walk = "\t".join(walk_list_fragment)
                    self.gfa_walk_list.append(txt_walk)

    def _build_links(self, segments_order: list) -> None:
        """
        Build GFA link lines from ordered segments.

        Parameters
        ----------
        segments_order : list
            Ordered list of segment IDs.
        """
        segments_order = list(OrderedDict.fromkeys(segments_order))
        for seg1, seg2 in zip(segments_order[:-1], segments_order[1:]):
            orient1 = seg1[0]
            orient2 = seg2[0]
            txt_link = f"L\t{seg1[1:]}\t{orient1}\t{seg2[1:]}\t{orient2}\t0M"
            self.gfa_link_list.append(txt_link)

    def build_segments(self) -> None:
        """Build the GFA segments from the BAM file."""
        if self.progress_dict:
            self.progress_dict[self.task_id] = {
                "progress": 6,
                "total": 7,
                "description": f"[cyan]'{self.sample_name}': Building segments"
            }
        self.logger.info(f"'{self.sample_name}': Building subgraph GFA segments")
        bam = GratoolsBam(bam_path=self.bam_path)
        self.gfa_segment_list, self.dict_segments_samples, self.dict_segments_sequence = bam.build_segments(
            list_segments=list(self.segment_id_set))

    def get_chr_pos(self, progress_dict: dict, task_id: int) -> None:
        """
        Get chromosome positions and process regions.

        Parameters
        ----------
        progress_dict : dict
            A dictionary to track progress.
        task_id : int
            The task ID for progress tracking.
        """
        self.progress_dict = progress_dict
        self.task_id = task_id
        self.progress_dict[self.task_id] = {
            "progress": 2,
            "total": 7,
            "description": f"[cyan]'{self.sample_name}': Search corresponding chr pos"
        }

        def filter_ids(feature):
            return feature[3].strip("+-") in self.segment_id_set.keys()

        # Load and filter BED file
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

        # Save DataFrames to CSV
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
            "description": f"[cyan]'{self.sample_name}': Found corresponding chr pos"
        }
        # Process regions
        self.compute_intersection()
        self.build_walks()
        self.build_segments()

        # Log completion
        self.progress_dict[self.task_id] = {
            "progress": 7,
            "total": 7,
            "description": f"[cyan]'{self.sample_name}': End processing"
        }

    def build_fasta(self) -> None:
        """
        Build FASTA sequences from the GFA walks.

        This method constructs FASTA sequences from the GFA walks stored in `gfa_walk_list`. It processes each walk,
        extracts the segments, and builds the corresponding sequence. The sequences are then stored in `sequences_list`.
        """
        total = len(self.gfa_walk_list)
        self.logger.debug(f"'{self.sample_name}': Build fasta of {total} walks")
        records = []
        for walk in self.gfa_walk_list:
            _, sample_name, haplotype_index, chromosome_name, walk_chromosome_start, walk_chromosome_stop, segments_order = walk.split(
                "\t")

            walk_chromosome_start = int(walk_chromosome_start)
            walk_chromosome_stop = int(walk_chromosome_stop)
            reel_walk_chr_start = walk_chromosome_start
            reel_walk_chr_stop = walk_chromosome_stop

            if self.sample_name == self.sample_name_query:
                self.offset_first = self.start_query - int(walk_chromosome_start)
                self.offset_last = int(walk_chromosome_stop) - self.stop_query

            segments = segments_order.replace('>', ',+').replace('<', ',-').split(',')[1:]
            nb_segments = len(segments)
            seq_objs = []
            self.logger.debug(f"'{self.sample_name}': Build fasta of {nb_segments} segments")
            for pos, segment in enumerate(segments):
                segment_id = segment.strip('+-')
                orient = segment[0]
                seq = Seq(self.dict_segments_sequence[segment_id])

                if orient == "-":
                    seq = seq.reverse_complement()

                if segment_id == self.segment_id_first_query:
                    if pos == 0:
                        if orient == self.segment_id_first_strand:
                            seq = seq[self.offset_first:]
                            reel_walk_chr_start = walk_chromosome_start + self.offset_first

                    elif pos == len(segments):
                        if orient != self.segment_id_first_strand:
                            seq = seq[:-self.offset_first]
                            reel_walk_chr_stop = walk_chromosome_stop - self.offset_first

                if segment_id == self.segment_id_last_query:
                    if pos == 0:
                        if orient != self.segment_id_last_strand:
                            seq = seq[self.offset_last:]
                            reel_walk_chr_start = walk_chromosome_start + self.offset_last

                    elif pos == len(segments):
                        if orient == self.segment_id_last_strand:
                            seq = seq[:-self.offset_last]
                            reel_walk_chr_stop = walk_chromosome_stop - self.offset_last

                seq_objs.append(seq)

            if self.sample_name == self.sample_name_query:
                seq_name = f"{self.sample_name}-{self.chromosome_query}:{reel_walk_chr_start}-{reel_walk_chr_stop} "
                record = SeqRecord(Seq(""), id=seq_name, name=seq_name, description="")
            else:
                seq_name = f"{self.sample_name}-{chromosome_name}:{reel_walk_chr_start}-{reel_walk_chr_stop}"
                description_seq = f"SEQ_LEN={reel_walk_chr_stop - reel_walk_chr_start}|QUERY={self.sample_name_query}-{self.chromosome_query}:{self.start_query}-{self.stop_query}"
                record = SeqRecord(Seq(""), id=seq_name, name=seq_name, description=description_seq)

            record.seq = sum(seq_objs, Seq(""))
            records.append(record)
        self.sequences_list.extend(records)
        self.logger.info(f"'{self.sample_name}': End of build_fasta")


class AsyncGfaDatabase:
    """
    Gère une base SQLite asynchrone pour stocker et interroger les liens d'un fichier GFA.
    Utilise aiosqlite pour garantir des opérations non bloquantes au sein d'une boucle asyncio,
    et sérialise les écritures via une file FIFO pour éviter les verrous SQLite.

    Attributs
    ---------
    db_file : Path
        Chemin vers le fichier de base de données SQLite.
    _conn : Optional[aiosqlite.Connection]
        Connexion partagée à SQLite (ou None si non encore connectée).
    _write_queue : asyncio.Queue[List[Tuple[str,int,int,str,int,int]]]
        Queue asynchrone des lots de liens à insérer.
    _sql_task : Optional[asyncio.Task]
        Tâche de fond consommant la queue et écrivant en base.
    timeout : float
        Délai maximal (en secondes) pour obtenir un verrou SQLite.
    """

    def __init__(self, db_file: Path, timeout: float = 30.0):
        """
        Initialise l'instance sans ouvrir la connexion.
        Les schémas ne sont créés qu'au premier appel à `connect()`.

        Args
        ----
        db_file : Path
            Chemin vers le fichier SQLite qui servira de backend.
        timeout : float, optional
            Délai d'attente maximal pour les verrous SQLite (défaut 30.0s).
        """
        self.db_file: Path = db_file
        self.timeout: float = timeout
        self._shutdown: bool = False
        self._conn: Optional[aiosqlite.Connection] = None
        self._write_queue: asyncio.Queue = asyncio.Queue(maxsize=100)
        self._sql_task: Optional[asyncio.Task] = None
        self.logger = logging.getLogger("GraTools")

    async def connect(self) -> None:
        """
        Établit la connexion SQLite si nécessaire, configure les PRAGMA,
        crée le schéma de la table 'links' si elle n'existe pas, et
        démarre la tâche de consommateur SQL.

        Idempotent : si déjà connecté, ne refait rien.
        """
        if self._conn:
            return
        self.logger.debug(f"Connecting to SQLite database: {self.db_file}")

        # Ouvre la connexion unique
        self._conn = await aiosqlite.connect(self.db_file.as_posix(), timeout=self.timeout)
        # Optimisations de performance
        await self._conn.execute("PRAGMA synchronous = OFF;")
        await self._conn.execute("PRAGMA journal_mode = WAL;")
        await self._conn.execute(f"PRAGMA busy_timeout = {self.timeout};")
        # Création du schéma
        await self._conn.execute("""
            CREATE TABLE IF NOT EXISTS links (
                seg_id_1          TEXT,
                orient_seg_1      INTEGER,
                orient_key_seg_1  INTEGER,
                seg_id_2          TEXT,
                orient_seg_2      INTEGER,
                orient_key_seg_2  INTEGER
            );
        """)
        await self._conn.commit()

        # Lance la tâche de fond d'insertion
        self.logger.debug("Starting _sql_writer task.")
        self._sql_task = asyncio.create_task(self._sql_writer())
        self.logger.debug("AsyncGfaDatabase connected and writer task started.")

    async def _sql_writer(self) -> None:
        """
        Coroutine de consommateur qui lit la queue des lots de liens
        et les insère séquentiellement dans la table. Termine quand
        reçoit `None` comme lot.
        """
        assert self._conn is not None, "Connection must be initialized"
        self.logger.debug("SQL writer task is running.")
        processed_batches = 0
        while True:
            try:
                batch = await asyncio.wait_for(self._write_queue.get(), timeout=0.05)
                processed_batches += 1
                self.logger.debug(
                    f"SQL writer received batch {processed_batches}. Queue size: {self._write_queue.qsize()}")
            except asyncio.TimeoutError:
                # sortir si shutdown demandé et queue vide
                if self._shutdown and self._write_queue.empty():
                    break
                continue
            if batch is None:
                self._write_queue.task_done()
                break
            try:
                self.logger.debug(f"SQL writer inserting batch of {len(batch)} links.")
                await self._conn.executemany(
                    """
                    INSERT INTO links (
                      seg_id_1, orient_seg_1, orient_key_seg_1,
                      seg_id_2, orient_seg_2, orient_key_seg_2
                    ) VALUES (?, ?, ?, ?, ?, ?);
                    """,
                    batch
                )
                await self._conn.commit()
                self.logger.debug(f"SQL writer successfully committed batch {processed_batches}.")
            except Exception as e:
                # Log l'erreur, rollback, mais NE PAS re-raise.
                # Cela permet à la tâche d'écriture de continuer à traiter les lots suivants.
                self.logger.error(f"Error during SQL batch insertion for batch {processed_batches}: {e}", exc_info=True)
                if self._conn.in_transaction:
                    await self._conn.rollback()
                    self.logger.warning(
                        f"SQL writer rolled back transaction due to error for batch {processed_batches}.")
                # La tâche continue à la prochaine itération de la boucle while
            finally:
                self._write_queue.task_done()
                self.logger.debug(f"SQL writer marked batch {processed_batches} as done.")
        self.logger.debug("SQL writer task has stopped.")

    async def batch_insert_links(self, links: List[Tuple[str, int, int, str, int, int]]) -> None:
        """
        Enfile un lot de links pour insertion non-bloquante.
        Doit être appelé après `await connect()`.

        Args
        ----
        links : List[Tuple[str,int,int,str,int,int]]
            Liste de tuples (seg_id_1, orient1, key1, seg_id_2, orient2, key2).
        """
        if not self._conn:
            self.logger.debug("Connection not established for batch_insert_links. Calling connect().")
            await self.connect()

        self.logger.debug(
            f"Adding batch of {len(links)} links to write queue. Current queue size: {self._write_queue.qsize()}")
        await self._write_queue.put(links)
        self.logger.debug("Batch added to queue.")

    async def create_indexes(self) -> None:
        """
        Crée les index sur seg_id_1 et seg_id_2 pour accélérer les requêtes.
        Doit être appelé après toutes les insertions (ou en fin de pipeline).
        """
        if not self._conn:
            await self.connect()

        self.logger.info("Creating indexes on links table.")
        await self._conn.execute("CREATE INDEX IF NOT EXISTS idx_seg_id_1 ON links(seg_id_1);")
        await self._conn.execute("CREATE INDEX IF NOT EXISTS idx_seg_id_2 ON links(seg_id_2);")
        await self._conn.commit()
        self.logger.info("Indexes created successfully.")

    async def query_links_by_segment(self, segment_id: str) -> List[Tuple[Any, ...]]:
        """
        Récupère tous les liens où `segment_id` apparaît en seg_id_1 ou seg_id_2.

        Args
        ----
        segment_id : str
            Identifiant du segment ciblé.

        Returns
        -------
        List[Tuple[Any,...]]
            Liste de tuples complets tels que stockés en base.
        """
        if not self._conn:
            await self.connect()

        self.logger.debug(f"Querying links for segment: {segment_id}")
        async with self._conn.execute(
            "SELECT * FROM links WHERE seg_id_1 = ? OR seg_id_2 = ?;",
            (segment_id, segment_id)
        ) as cursor:
            results = await cursor.fetchall()
            self.logger.debug(f"Found {len(results)} links for segment {segment_id}.")
            return results

    async def test_query_links(self, segment_id: str) -> List[Tuple[str, str, int, int]]:
        """
        Récupère et catégorise les liens autour d’un segment donné.

        - "before" : liens dont `segment_id` est seg_id_2
        - "after"  : liens dont `segment_id` est seg_id_1

        Args
        ----
        segment_id : str
            Segment à analyser.

        Returns
        -------
        List[Tuple[str,str,int,int]]
            Tuples (segment_connexe, position, orient1, orient2).
        """
        if not self._conn:
            await self.connect()

        self.logger.debug(f"Testing query links for segment: {segment_id}")
        # Liens "before"
        async with self._conn.execute(
                "SELECT seg_id_1, orient_seg_1, orient_seg_2 FROM links WHERE seg_id_2 = ?;",
                (segment_id,)
        ) as cur_before:
            before_rows = await cur_before.fetchall()
            self.logger.debug(f"Found {len(before_rows)} 'before' links for {segment_id}.")

        # Liens "after"
        async with self._conn.execute(
                "SELECT seg_id_2, orient_seg_1, orient_seg_2 FROM links WHERE seg_id_1 = ?;",
                (segment_id,)
        ) as cur_after:
            after_rows = await cur_after.fetchall()
            self.logger.debug(f"Found {len(after_rows)} 'after' links for {segment_id}.")

        merged = [
                     (seg, "before", o1, o2) for seg, o1, o2 in before_rows
                 ] + [
                     (seg, "after", o1, o2) for seg, o1, o2 in after_rows
                 ]
        merged.sort(key=lambda x: x[0])
        self.logger.debug(f"Total merged links for {segment_id}: {len(merged)}")
        return merged

    async def find_children_and_grandchildren(self, node_id: str) -> Dict[str, List[str]]:
        """
        Trouve les successeurs directs (children) et
        secondaires (grandchildren) d’un segment.

        Args
        ----
        node_id : str
            Segment de départ.

        Returns
        -------
        Dict[str,List[str]]
            {
                "children":      [ids],
                "grandchildren": [ids]
            }
        """
        if not self._conn:
            await self.connect()

        self.logger.debug(f"Finding children and grandchildren for node: {node_id}")
        # Enfants directs
        async with self._conn.execute(
                "SELECT seg_id_2 FROM links WHERE seg_id_1 = ?;",
                (node_id,)
        ) as cur_children:
            children = [r[0] for r in await cur_children.fetchall()]
            self.logger.debug(f"Found {len(children)} children for {node_id}.")

        # Petits-enfants en un seul appel
        grandchildren: List[str] = []
        if children:
            placeholders = ",".join("?" for _ in children)
            sql = f"SELECT seg_id_2 FROM links WHERE seg_id_1 IN ({placeholders});"
            async with self._conn.execute(sql, children) as cur_gc:
                grandchildren = [r[0] for r in await cur_gc.fetchall()]
            self.logger.debug(f"Found {len(grandchildren)} grandchildren for {node_id}.")

        return {"children": children, "grandchildren": grandchildren}

    async def close(self) -> None:
        """
        Termine proprement :
        - signale la fin du worker SQL
        - attend sa fermeture (timeout + annulation)
        - ferme la connexion SQLite
        """
        self.logger.info("Initiating Links Database shutdown...")
        self._shutdown = True
        # réveiller la boucle
        await self._write_queue.put(None)
        # attendre vidage
        self.logger.debug("Waiting for SQL queue to drain...")
        await asyncio.wait_for(self._write_queue.join(), timeout=600)
        self.logger.debug("SQL queue drained.")
        # annuler la tâche si nécessaire
        if self._sql_task and not self._sql_task.done():
            self.logger.debug("Cancelling SQL writer task.")
            self._sql_task.cancel()
            try:
                await self._sql_task
                self.logger.debug("SQL writer task cancelled successfully.")
            except asyncio.CancelledError:
                self.logger.info("SQL writer task cancelled during close.")
            except Exception as e:
                self.logger.error(f"Error awaiting SQL task cancel: {e}", exc_info=True)
        elif self._sql_task and self._sql_task.done():
            self.logger.debug("SQL writer task was already done.")
        else:
            self.logger.debug("No SQL writer task to shut down or task was never started.")
        await self.create_indexes()
        # fermer connexion
        if self._conn:
            self.logger.debug("Closing SQLite connection.")
            try:
                await self._conn.close()
                self.logger.debug("SQLite connection closed.")
            except Exception as e:
                self.logger.error(f"Error closing SQLite connection: {e}", exc_info=True)
            finally:
                self._conn = None
        self.logger.info("AsyncGfaDatabase closed cleanly.")


class AsyncBedWriter:
    """
    Asynchronous BED writer utilisant aiofiles.

    Paramètres
    ----------
    bed_dir : Path
        Répertoire de sortie pour les fichiers .bed
    batch_size : int
        Nombre de lignes avant flush automatique
    """
    def __init__(self, bed_dir: Path, batch_size: int = 100, progress: Progress = None):
        self.bed_dir = bed_dir
        self.batch_size = batch_size
        self._queue: asyncio.Queue[tuple[str, list[str]]] = asyncio.Queue(maxsize=100)
        self._shutdown = False
        self._task: asyncio.Task | None = None
        self.progress = progress
        self.logger = logging.getLogger("GraTools")

    def start(self) -> None:
        """Lance la boucle de consommation en tâche de fond."""
        if self._task is None or self._task.done():
            self._shutdown = False
            self.logger.debug("Starting AsyncBedWriter loop task.")
            self._task = asyncio.create_task(self._writer_loop())
            self.logger.debug("AsyncBedWriter task launched.")

    def enqueue(self, sample: str, lines: list[str]) -> None:
        """Ajoute (sample, lines) dans la queue de flushing."""
        self.logger.debug(
            f"Enqueuing {len(lines)} lines for sample '{sample}'. Current queue size: {self._queue.qsize()}")
        self._queue.put_nowait((sample, lines))
        self.logger.debug(f"Lines enqueued for sample '{sample}'.")

    async def _writer_loop(self) -> None:
        """
        Consomme la queue et écrit par batchs via aiofiles.
        """
        self.logger.debug("BED writer loop started.")
        buffers: dict[str, list[str]] = defaultdict(list)
        processed_items = 0

        while not self._shutdown or not self._queue.empty():
            try:
                self.logger.debug("BED writer waiting for item from queue.")
                sample, lines = await asyncio.wait_for(self._queue.get(), timeout=0.05)
                processed_items += 1
                self.logger.debug(
                    f"BED writer received item {processed_items} for sample '{sample}' with {len(lines)} lines. Queue size: {self._queue.qsize()}")
                buffers[sample].extend(lines)
                self._queue.task_done()  # <--- IMPORTANT: Signaler que l'élément est traité
                self.logger.debug(f"BED writer marked item {processed_items} as done.")
            except asyncio.TimeoutError:
                if self._shutdown and self._queue.empty():
                    break  # Sortir si arrêt demandé et file vide
            except asyncio.CancelledError:
                self.logger.info("BED writer loop was cancelled.")
                break  # Sortir en cas d'annulation
            except Exception as e:
                self.logger.error(f"Error in BED writer loop: {e}", exc_info=True)
            # flush des buffers pleins
            # Flush des buffers pleins ou si l'arrêt est demandé et la file est vide
            for sample_name, buf in list(
                    buffers.items()):  # list() pour pouvoir modifier pendant l'itération (si _flush_sample le faisait)
                if len(buf) >= self.batch_size or (
                        self._shutdown and self._queue.empty() and sample_name in buffers):  # Added check to ensure sample_name is still in buffers
                    if buf:  # S'assurer qu'il y a quelque chose à écrire
                        self.logger.debug(f'Flushing BED file {sample_name}, buffer size: {len(buf)}')
                        await self._flush_sample(sample_name, buf)  # buf est vidé dans _flush_sample
                        # The buffer is cleared in _flush_sample, so no need to remove from buffers here.
                        # However, if _flush_sample doesn't clear it, you'd do: del buffers[sample_name]
                        # For now, it's safe because _flush_sample clears it.
        # flush final
        self.logger.debug("BED writer loop finished. Starting final flush.")
        await self._flush_all(buffers)
        self.logger.debug("BED writer loop has stopped.")

    async def _flush_sample(self, sample: str, buf: list[str]) -> None:
        """Écrit et vide le buffer d'un sample."""
        if not buf:
            return  # Ne rien faire si le buffer est vide
        path = self.bed_dir / f"{sample}.bed"
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.logger.debug(f"Flushing {len(buf)} lines to {path} for sample {sample}.")
            async with aiofiles.open(path, mode='a') as f:
                await f.writelines(buf)  # Supposant que les lignes dans `buf` ont déjà des '\n'
            buf.clear()  # Vider le buffer après écriture
        except Exception as e:
            self.logger.error(f"Failed to flush sample {sample} to {path}: {e}", exc_info=True)

    async def _flush_all(self, buffers: dict[str, list[str]]) -> None:
        """Écrit tous les buffers non vides."""
        self.logger.debug("Performing final flush of all remaining buffers.")
        for sample_name, buf in list(buffers.items()):
            if buf:
                await self._flush_sample(sample_name, buf)
        self.logger.debug("Final flush complete.")

    async def shutdown(self) -> None:
        """Signale l'arrêt et attend la fin de la boucle d'écriture."""
        self.logger.info("Initiating BED writer shutdown.")
        self._shutdown = True
        # Attendre que la tâche d'écriture se termine.
        # La boucle _writer_loop s'arrêtera une fois self._shutdown est True ET self._queue est vide.
        if self._task is not None and not self._task.done():
            self.logger.info("Waiting for BED writer task to complete...")
            try:
                await self._task
                self.logger.debug("BED writer task completed successfully.")
            except asyncio.CancelledError:
                self.logger.info("BED writer task was cancelled during shutdown.")
            except Exception as e:
                self.logger.error(f"Exception while waiting for BED writer task: {e}", exc_info=True)
        elif self._task and self._task.done():
            self.logger.debug("BED writer task was already done.")
        else:
            self.logger.debug("No BED writer task to shut down or task was never started.")
        self.logger.info("BED writer shutdown complete.")

@dataclass
class GFA:
    """
    Class GFA manages processing of a GFA (Graph Alignment) file, handling various components, including headers, segments,
    links, and walks. It integrates with logging, threading, and progress monitoring tools to perform file parsing, data
    storage, and data transformation tasks.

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
    version : str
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
    index_links : bool
        Save links to database. Defaults to True.
    db_links : GfaDatabase
        Database for storing GFA links. Defaults to None.
    segment_count : int
        Counter for the number of segments. Defaults to 0.
    total_segment_length : int
        Total length of all segments. Defaults to 0.
    link_count : int
        Counter for the number of links. Defaults to 0.
    degrees : defaultdict
        Dictionary to store the degree of each segment. Defaults to an empty defaultdict of int.
    walks_count : int
        Counter for the number of walks. Defaults to 0.
    max_walk_rank : int
        Maximum rank of walks. Defaults to 0.
    sum_rank0_length : int
        Sum of lengths of segments at rank 0. Defaults to 0.
    input_genome_size : int
        Cumulative size of all paths (genomes). Defaults to 0.
    walks_info : list
        List of info on each path (dict with name, size, number of nodes). Defaults to an empty list.
    inverted_links_count : int
        Counter for inverted links. Defaults to 0.
    negative_links_count : int
        Counter for negative links. Defaults to 0.
    self_links_count : int
        Counter for self links. Defaults to 0.
    isolated_segments : set
        Set to track segments never connected. Defaults to an empty set.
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
    db_links: AsyncGfaDatabase = None

    # Counters and accumulations for statistics
    segment_count = 0
    total_segment_length = 0
    link_count = 0
    degrees = defaultdict(int)
    walks_count = 0
    max_walk_rank = 0
    sum_rank0_length = 0
    input_genome_size = 0  # Cumulative size of all paths (genomes)
    walks_info = []  # List of info on each path (dict with name, size, number of nodes)

    # Counters for specific links
    inverted_links_count = 0
    negative_links_count = 0
    self_links_count = 0

    # For tracking segments never connected
    isolated_segments = set()

    def __post_init__(self) -> None:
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

        self.shared_executor = ThreadPoolExecutor(max_workers=self.threads)
        self.db_links = AsyncGfaDatabase(
            db_file=self.works_path / f'links_{self.gfa_name}.db',
            timeout=5000,
        )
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

        # Start parsing the GFA file and associated tasks
        self.run()
        self.save_header()
        self.tag_bam()
        self.save_samples_chrom()
        self.compute_statistics()
        elapsed_time = datetime.now() - start_time
        self.logger.info(f"Index execution time: {str(elapsed_time)}")

    def save_header(self) -> None:
        """Save the header information in a text file."""
        self.logger.info(f"Saving header")
        with open(self.header_gfa_file, "w") as f:
            f.write("\n".join(self.header_gfa))

    def save_samples_chrom(self) -> None:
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

    def _process_single_bed(self, bed_path: Path, task_id: int) -> None:
        """
        Trie un unique fichier BED et avance la barre de progression.
        """
        sample_bed = BedTool(str(bed_path))
        sorted_bed = sample_bed.sort()
        sorted_bed.saveas(str(bed_path))
        # update doit se faire sur le même "Progress" que le parsing
        self.progress.update(task_id, advance=1)

    async def _read_gfa_lines_async(self):
        """
        Gère la lecture des lignes du GFA de manière asynchrone,
        y compris pour les fichiers gzip.
        """
        if ".gz" in self.gfa_path.suffix:
            # Pour gzip, nous devons l'exécuter dans un thread car gzip.open est bloquant.
            # asyncio.to_thread est le moyen moderne et simple de le faire.
            # Il utilise un ThreadPoolExecutor par défaut.
            f = await asyncio.to_thread(gzip.open, self.gfa_path, "rt")
        else:
            # Pour les fichiers non compressés, aiofiles est parfait.
            f = await aiofiles.open(self.gfa_path, mode='r')

        try:
            # Maintenant, nous lisons ligne par ligne de manière asynchrone
            # Note: Si f vient de gzip.open via to_thread, l'itération 'for line in f'
            # sera toujours bloquante sur f.read().
            # La meilleure approche est de lire en morceaux et de traiter ligne par ligne.
            # Ou simplement d'accepter que le gzip.open lui-même est dans un thread.
            # Si le fichier est très gros et que la décompression prend du temps,
            # cela pourrait encore être un goulot d'étranglement.
            # Une approche plus fine serait de lire par blocs et de décoder.

            # Simple et souvent suffisant:
            for line in f:  # Cette boucle reste synchrone DANS le thread pour gzip
                yield line
                # On pourrait ajouter un await asyncio.sleep(0) ici,
                # mais ce sleep se produirait dans le thread séparé,
                # ce qui n'aiderait pas la boucle d'événements principale.
                # L'important est que l'appel à to_thread lui-même est non-bloquant.
                # Et l'itération de la fonction _read_gfa_lines_async sera asynchrone pour l'appelant.

        finally:
            # S'assurer de fermer le fichier
            if ".gz" in self.gfa_path.suffix:
                await asyncio.to_thread(f.close)
            else:
                await f.close()

    async def parse_gfa(self) -> None:
        """
        Parse the GFA file to process headers, segments, links, and walks in a single pass.
        """
        self.logger.info(f"Creating Gratools files into: {self.works_path}")
        self.logger.info(f"Parsing GFA '{self.gfa_path.name}'")
        header = {'HD': {'VN': '1.0'}}
        # Calculer total_lines est aussi un appel bloquant.
        # Si c'est pour la progress bar, tu peux le faire aussi dans un thread,
        # ou estimer, ou afficher un progress bar sans total fixe.
        # Pour cet exemple, je le laisse bloquant pour simplifier,
        # mais sache que c'est un point d'optimisation.
        open_fn_sync = gzip.open if ".gz" in self.gfa_path.suffix else open
        total_lines = sum(1 for _ in open_fn_sync(self.gfa_path, "rt"))

        bed_writer = AsyncBedWriter(bed_dir=self.bed_path, batch_size=100000, progress=self.progress)
        # Start the writing loop in the background
        bed_writer.start()

        # Préparer la base et lancer le worker d'insertion
        await self.db_links.connect() # Ensure connection before parsing

        # Define batch size for insertions
        batch_size = 100000
        links_batch = set()

        # Create the progress task
        task_id = self.progress.add_task("GFA parsing progress...", total=total_lines, visible=True)
        with (AlignmentFile(self.bam_segments_file, "wb", header=header,
                            threads=1) as bam_file_out, self.progress):
            current_type = None
            line_processed_count = 0
            async for line in self._read_gfa_lines_async():
                line_processed_count += 1
                self.progress.advance(task_id, 1)
                line = line.strip("\n")
                line_type = line[0]  # First character to identify the type
                if line_type != current_type:
                    current_type = line_type
                    self.progress.update(
                        task_id,
                        description=f"GFA parsing progress: processing type: {current_type}"
                    )
                match line_type:
                    case 'H':  # Header line
                        self.header_gfa.append(line)
                        tab_line = line.split("\t")
                        self.version = tab_line[1].split(":")[-1]
                        self.sample_reference = tab_line[2].split(":")[-1]
                    case 'S':  # Segment line
                        self._parse_segment(line, bam_file_out)
                    case 'L':   # Links line
                        link = self._parse_link_line(line)
                        if link:
                            links_batch.add(link)
                            if len(links_batch) >= batch_size:
                                # Launch the insertion in the background, non-blocking
                                await self.db_links.batch_insert_links(list(links_batch))
                                # await asyncio.to_thread(self.db_links.batch_insert_links, list(links_batch))
                                links_batch.clear()
                                await asyncio.sleep(0)
                    case 'W':  # Walk line
                        sample_name, lines_bed = self._parse_walk_line(line)
                        # deposit without await to not block the coroutine
                        bed_writer.enqueue(sample_name, lines_bed)
                        await asyncio.sleep(0)
                    # Un await supplémentaire pour s'assurer que les autres tâches peuvent s'exécuter
                    # même si les conditions de batch_size ne sont pas atteintes.
                if line_processed_count % 100 == 0:  # Arbitrairement toutes les 100 lignes
                    await asyncio.sleep(0)
        self.progress.remove_task(task_id)
        self.logger.info(f"End of reading GFA file, now processing gratools files")
        if self.found_minigraph:
            self.logger.warning(
                f"Found sample 'MINIGRAPH'. This sample will be ignored but check issue https://github.com/ComparativeGenomicsToolkit/cactus/pull/1050")

        # Fin de lecture: on vide aussi la dernière fournée SQL
        self.logger.debug("Insert last link on database")
        if links_batch:
            await self.db_links.batch_insert_links(list(links_batch))
        await self.db_links.close()
        self.logger.info(f"Save database links to {self.db_file_path.name}")

        # 2) Shutdown the BED writer
        # Ajoutez des logs pour suivre l'exécution
        self.logger.debug("Shutting down BED writer")
        await bed_writer.shutdown()
        self.logger.debug("BED writer shutdown complete")
        self.shared_executor.shutdown(wait=True)
        self.logger.debug("Executor shutdown complete")


    def run(self):
        """Synchronous entry point: configure the thread pool, then launch the async loop."""
        # 1) Create an executor of the desired size
        executor = self.shared_executor

        # 2) Create and configure a new loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        # Assign your default executor
        loop.set_default_executor(executor)

        try:
            # 3) Launch the asynchronous parsing on this loop
            loop.run_until_complete(self.parse_gfa())
            # 3) On collecte la liste des fichiers à trier
            beds_to_sort = []
            for sample, chroms in self.dict_samples_bed.items():
                for _, bed_path in chroms.items():
                    beds_to_sort.append(Path(bed_path))

            # 4) Initialisation du task_id pour la progression
            task_id = self.progress.add_task(
                f"Sorting {len(beds_to_sort)} sample BED files",
                total=len(beds_to_sort),
                visible=True
            )
            with self.progress:
                # 5) Lancement des jobs de tri dans le pool partagé
                futures = [
                    loop.run_in_executor(
                        executor,
                        lambda p=path: self._process_single_bed(p, task_id)
                    )
                    for path in beds_to_sort
                ]
                # On attend que tous les tri soient finis
                loop.run_until_complete(asyncio.gather(*futures))
            # 6) On retire la barre de progression
            self.progress.remove_task(task_id)
        finally:
            # 4) Close properly
            loop.close()

    def _parse_walk_line(self, line: str) -> tuple[str, list[str]]:
        """
            Parse a walk ('W') line from a GFA file, extract sample name and produce all BED lines.

            Parameters
            ----------
            line : str
                A 'W' line from the GFA file, e.g.
                W<TAB>sample<TAB>hap_idx<TAB>chr<TAB>start<TAB>stop<TAB>segments

            Returns
            -------
            (sample_name, bed_lines) : tuple
                sample_name : str
                    Le nom du sample extrait de la ligne.
                bed_lines : list of str
                    Liste des lignes BED (avec \n) à écrire pour chaque segment du walk.
            """
        try:
            type_line, sample_name, haplotype_index, chromosome_name, chromosome_start, chromosome_stop, segments_order = line.split("\t")
        except ValueError:
            raise ValueError(f"Invalid walk line: '{line}'")

        if "MINIGRAPH" in sample_name.upper():
            self.found_minigraph = True
            return

        # Ensure sample/chromosome entries exist
        self.dict_samples_chrom.setdefault(sample_name, {})
        self.dict_samples_chrom[sample_name].setdefault(chromosome_name, [])
        self.dict_samples_chrom[sample_name][chromosome_name].append(
            f"{chromosome_start}\t{chromosome_stop}"
        )

        # Convert start coordinate to int once
        seg_start_chr = int(chromosome_start)

        # Prepare local references for speed
        local_dict_segments_samples = self.dict_segments_samples  # defaultdict(list)
        local_dict_segments_size = self.dict_segments_size  # size lookup
        sample_chromosome_haplotype = f"{sample_name};{chromosome_name};{haplotype_index}"

        # Pre-process segment path: extract (sign, segment_id) tuples
        raw = segments_order.replace('>', ',+').replace('<', ',-').split(',')[1:]
        segments = [(s[0], s[1:]) for s in raw]  # e.g. [('+', 'seg1'), ('-', 'seg2'), ...]

        current_rank = len(segments)
        self.walks_count += 1
        if current_rank > self.max_walk_rank:
            self.max_walk_rank = current_rank

        # Add length of first segment to sum_rank0_length if known
        first_seg = segments[0][1]
        if first_seg in local_dict_segments_size:
            self.sum_rank0_length += local_dict_segments_size[first_seg]

        # Pre-allocate bed_lines list
        walk_length = 0
        bed_lines = [None] * current_rank

        # Fixed suffix of BED line
        fixed_suffix = f"{chromosome_start}:{chromosome_stop}\t{haplotype_index}"

        for i, (sign, seg_id) in enumerate(segments):
            # Append occurrence of this segment
            local_dict_segments_samples[seg_id].append(sample_chromosome_haplotype)

            # Lookup size once
            seg_size = local_dict_segments_size.get(seg_id, 0)
            walk_length += seg_size

            # Compute stop coordinate for this segment
            seg_stop_chr = seg_start_chr + seg_size

            # Build BED line in one shot
            bed_lines[i] = (
                f"{chromosome_name}\t"
                f"{seg_start_chr}\t{seg_stop_chr}\t"
                f"{sign}{seg_id}\t"
                f"{fixed_suffix}\n"
            )

            # Update start for next segment
            seg_start_chr = seg_stop_chr

        # Update total genome size covered by walks
        self.input_genome_size += walk_length

        # Store walk summary
        self.walks_info.append({
            "Path": f"{sample_name}_{chromosome_name}_{haplotype_index}",
            "Sequence [bp]": walk_length,
            "Segments": current_rank
        })

        # Return last sample_name and bed line for further use
        return sample_name, bed_lines  # return tuple as before

    def _parse_link_line(self, line: str) -> LinkInfo:
        """
        Build a dictionary to store the links between segments in a GFA file.

        Parameters
        ----------
        line : str
            A line from the GFA file representing a link.

        Returns
        -------
        LinkInfo
            A namedtuple containing the parsed link information.
        """
        parts = line.split("\t")
        if len(parts) < 5:
            raise ValueError(f"Invalid link line: '{line}'")
        type_line, seg_id_1, orient_char_1, seg_id_2, orient_char_2, *rest = parts
        self.line_type_counts[type_line] += 1
        orient_seg_1 = 1 if orient_char_1 == "+" else -1
        orient_seg_2 = 1 if orient_char_2 == "+" else -1

        if seg_id_1 == seg_id_2:
            self.self_links_count += 1
        if orient_seg_1 * orient_seg_2 < 0:
            self.inverted_links_count += 1
        if orient_seg_1 == -1 and orient_seg_2 == -1:
            self.negative_links_count += 1
        self.link_count += 1
        self.degrees[seg_id_1] += 1
        self.degrees[seg_id_2] += 1
        self.isolated_segments.discard(seg_id_1)
        self.isolated_segments.discard(seg_id_2)
        return LinkInfo(seg_id_1, orient_seg_1, orient_seg_1, seg_id_2, orient_seg_2, orient_seg_2)

    def _parse_segment(self, line: str, bam_file_out: AlignmentFile) -> None:
        """
        Write a line from a GFA file to a BAM file.

        Parameters
        ----------
        line : str
            A line from a GFA file containing segment information.
        bam_file_out : pysam.AlignmentFile
            The BAM file to write the segment information to.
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

    def tag_bam(self) -> None:
        """
        Tags the BAM file with the given dictionary of segment links and segment samples.

        This function takes the `self.bam_segments_file` and uses the `Bam` class to tag it with the
        `self.dict_segments_samples` dictionary. The resulting tagged BAM file
        is then assigned to `self.bam_segments_file`.
        """
        bam = GratoolsBam(bam_path=self.bam_segments_file, tagging=True)
        self.bam_segments_file = bam.tag(dict_segments_samples=self.dict_segments_samples)

    def _get_connected_component(self, start_seg: str, cursor: sqlite3.Cursor) -> set:
        """
        Exécute une requête SQL récursive via sqlite3 pour récupérer tous les segments
        connectés à `start_seg`, en utilisant un curseur de base de données existant.

        Parameters
        ----------
        start_seg : str
            Le segment de départ.
        cursor : sqlite3.Cursor
            Curseur de base de données à utiliser pour l'exécution de la requête.

        Returns
        -------
        set
            Ensemble des IDs de segments connectés.
        """
        # La connexion et la fermeture sont maintenant gérées à l'extérieur
        # conn = sqlite3.connect(self.db_links.db_file.as_posix(), timeout=30.0) # SUPPRIMÉ
        # cursor = conn.cursor() # SUPPRIMÉ (le curseur est passé en paramètre)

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
        rows = cursor.fetchall()
        return {row[0] for row in rows}

    def compute_statistics(self) -> dict:
        """
        Compute and return a dictionary containing all calculated statistics during parsing.
        The connectivity is calculated via a recursive SQL query if indexing is enabled.

        Returns
        -------
        dict
            A dictionary containing all computed statistics.
        """
        # Initial setup for progress bar
        total_steps = 7  # Define the number of progress steps manually
        task = self.progress.add_task("[bold blue]Computing graph statistics...", total=total_steps)
        with self.progress:
            self.progress.update(
                task,
                description=f"[bold blue]Computing graph statistics, processing type: Basic Graph Stats"
            )
            # Step 1: Basic Graph Stats
            avg_segment_length = self.total_segment_length / self.segment_count if self.segment_count else 0
            avg_degree = (2 * self.link_count) / self.segment_count if self.segment_count else 0
            max_degree = max(self.degrees.values()) if self.degrees else 0
            ne_ratio = self.segment_count / self.link_count if self.link_count else 0
            # Graph size [bp] = total segment length
            graph_size = self.total_segment_length
            # Input genomes size [bp] = total sequence of all paths
            input_genome_size = self.input_genome_size
            compress_ratio = input_genome_size / graph_size if graph_size else 0
            self.progress.update(task, advance=1)

            # Step 2: Segment Stats
            # Segment length: average and median
            self.progress.update(
                task,
                description=f"[bold blue]Computing graph statistics, processing type: Segment Stats"
            )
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

            # Histogram: Define simple bins
            bins = [0, 500, 1000, 2000, float('inf')]
            bin_labels = ["0-500", "500-1000", "1000-2000", "2000+"]
            hist, _ = np.histogram(node_lengths, bins=bins)
            bin_counts = dict(zip(bin_labels, hist))
            self.progress.update(task, advance=1)

            # Step 3: Similarity & Depth
            # Similarity & Depth: For each node, similarity = number of unique samples, depth = total number of occurrences
            self.progress.update(
                task,
                description=f"[bold blue]Computing graph statistics, processing type: Similarity & Depth"
            )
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
            self.progress.update(task, advance=1)

            # Step 4: Graph Density
            # Graph density: for an undirected graph
            self.progress.update(
                task,
                description=f"[bold blue]Computing graph statistics, processing type: Graph Density"
            )
            if self.segment_count > 1:
                graph_density = (2 * self.link_count) / (self.segment_count * (self.segment_count - 1))
            else:
                graph_density = 0
            self.progress.update(task, advance=1)

            # Step 5: Connectivity (DB)
            self.progress.update(
                task,
                description=f"[bold blue]Computing graph statistics, processing type: Links Connectivity "
            )
            components = []
            # Initialisation des statistiques qui dépendent des composants
            num_connected_components = 0
            largest_cc_length = 0
            # disconnected_components = [] # Déjà défini plus loin si nécessaire
            num_disconnected_components = 0
            total_length_disconnected = 0

            if self.index_links and self.db_links is not None and hasattr(self.db_links, 'db_file'):
                conn = None  # Initialiser conn pour le bloc finally
                try:
                    # Établir la connexion une seule fois avant la boucle
                    conn = sqlite3.connect(self.db_links.db_file.as_posix(), timeout=30.0)
                    cursor = conn.cursor()
                    cursor.execute("PRAGMA journal_mode=WAL;")
                    cursor.execute(
                        "PRAGMA synchronous=OFF;")  # Ou OFF si la perte de données en cas de crash est acceptable
                    cursor.execute(
                        "PRAGMA cache_size = -2000000;")  # Augmenter la taille du cache (ex: 2GB, -2000000 * 1k page size)
                    cursor.execute("PRAGMA temp_store = MEMORY;")
                    visited = set()  # Ensemble pour garder la trace des segments déjà traités
                    for seg_id in self.dict_segments_size.keys():  # Utilisation de seg_id pour plus de clarté
                        if seg_id not in visited:
                            # Passer le curseur existant à la méthode optimisée
                            comp = self._get_connected_component(seg_id, cursor)
                            if comp:  # S'assurer que le composant n'est pas vide
                                components.append(comp)
                                visited.update(comp)

                                # Calculer les statistiques si des composants ont été trouvés
                    if components:
                        num_connected_components = len(components)
                        largest_cc_length = max(
                            (sum(self.dict_segments_size.get(s, 0) for s in comp) for comp in components),
                            default=0
                        )
                        # Trouve le plus grand composant en nombre de segments
                        largest_comp = max(components, key=len, default=set())

                        # Filtrer le plus grand composant pour trouver les composants déconnectés
                        disconnected_components_list = [comp for comp in components if comp != largest_comp]
                        num_disconnected_components = len(disconnected_components_list)
                        total_length_disconnected = sum(
                            sum(self.dict_segments_size.get(s, 0) for s in comp) for comp in
                            disconnected_components_list
                        )
                    # Si aucun composant (par ex., la table links est vide), les stats restent à 0 ou listes vides
                except sqlite3.Error as e:
                    self.logger.error(f"SQLite error during connected components calculation: {e}")
                    # Les stats resteront à leurs valeurs initialisées (0/vide)
                finally:
                    if conn:
                        conn.close()  # Fermer la connexion après toutes les opérations
            else:
                self.logger.info("Link indexing not enabled or DB not available; skipping DB-based connectivity stats.")

            self.progress.update(task, advance=1)

            # Step 6: Final simple stats
            self.progress.update(
                task,
                description=f"[bold blue]Computing graph statistics, Formating results "
            )
            dead_ends = sum(1 for d in self.degrees.values() if d == 1)
            num_isolated_components = len(self.isolated_segments)
            self.progress.update(task, advance=1)

            # Group statistics by category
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

            # Flatten the dictionary for DataFrame construction
            flat_stats = []
            for category, metrics in stats.items():
                if isinstance(metrics, dict):
                    for metric, value in metrics.items():
                        flat_stats.append((category, metric, value))
                else:
                    flat_stats.append((category, "", metrics))
            df_stats = DataFrame(flat_stats, columns=['Category', 'Metric', 'Value'])

            # Apply smart formatting directly on the 'Value' column
            df_stats['Value'] = df_stats['Value'].apply(
                lambda x: f"{x:.2e}" if isinstance(x, (int, float)) and x < 1e-3 else f"{x:.2f}" if isinstance(x, (
                    int, float)) else x
            )
            self.progress.update(task, completed=1)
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
    suffix : str
        Suffix for output files. Defaults to None.
    works_path : Path
        Path to the working directory where processed files and data will be stored. Defaults to None.
    gfa_name : str
        Name of the GFA file without extensions. Defaults to None.
    """

    bam_path: Path
    threads: int = 1
    logger: logging.Logger = field(default_factory=lambda: logging.getLogger("GraTools"))
    suffix: str = None
    works_path: Path = None
    gfa_name: str = None
    tagging: bool = False

    def __post_init__(self) -> None:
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

    def index_bam(self) -> None:
        """
        Indexes the BAM file specified by `self.bam_path`.

        This method checks if the BAM file exists and if the index file is either missing or outdated. If the index file
        is missing or outdated, it re-indexes the BAM file.
        """
        bam_index_path = self.bam_path.with_suffix('.bam.bai')

        if self.bam_path.exists() and self.tagging:
            if not bam_index_path.exists():
                self.logger.info(f"Indexing BAM file '{self.bam_path.name}' because no index exists.")
                index(self.bam_path.as_posix())
            elif self.bam_path.stat().st_mtime > bam_index_path.stat().st_mtime:
                self.logger.info(f"Re-indexing BAM file '{self.bam_path.name}' because index is older than BAM file.")
                index(self.bam_path.as_posix())

    def _nb_segments_total(self) -> int:
        """
        Count the number of segments in the BAM file.

        Returns
        -------
        int
            The number of segments in the BAM file.
        """
        with AlignmentFile(self.bam_path.as_posix(), "rb", check_sq=False, threads=self.threads) as bam_file:
            total_segments = sum(1 for _ in bam_file)
            return total_segments

    def build_segments(self, list_segments: list = None) -> tuple:
        """
        Extract segments from a BAM file.

        Parameters
        ----------
        list_segments : list, optional
            A list of segment IDs to extract from the BAM file. Defaults to None.

        Returns
        -------
        tuple
            A tuple containing the GFA segments list, segment samples dictionary, and segment sequence dictionary.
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

    def tag(self, dict_segments_samples: dict) -> Path:
        """
        Add tags to the BAM file with the given dictionary data.

        Parameters
        ----------
        dict_segments_samples : dict
            Dictionary containing segment samples.

        Returns
        -------
        Path
            The path to the tagged segments BAM file.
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
        self.tagging = True
        self.index_bam()

        return Path(segment_tag_path)

    def core_dispensable_ratio(self, nb_samples_gfa: int, input_as_number: bool, shared_min: int = 1, specific_max: int = None, filter_len: int = 1) -> None:
        """
        Analyze and save segments core and dispensable ratio to CSV files.

        Parameters
        ----------
        nb_samples_gfa : int
            Number of samples in the GFA file.
        input_as_number : bool
            Whether the input is a number or percentage.
        shared_min : int, optional
            Minimum number of shared samples. Defaults to 1.
        specific_max : int, optional
            Maximum number of specific samples. Defaults to None.
        filter_len : int, optional
            Minimum length of segments to be considered. Defaults to 1.
        """
        if shared_min < specific_max:
            self.logger.error(f"You tried to execute this function with {shared_min=} < {specific_max=}, keep in mind "
                              f"that shared_min is the minimum amount of individuals that you consider as the core of your graph "
                              f"(and the specific_max is the maximum of your dispensable)")

        if input_as_number:
            if shared_min > nb_samples_gfa or specific_max > nb_samples_gfa:
                self.logger.error(f"You tried to execute this function with {shared_min=} and {specific_max=} "
                                  f"but the graph only has {nb_samples_gfa} individuals, please select a correct number of individuals or use --input_as_percentage mode")
        else:
            shared_min = round((shared_min * nb_samples_gfa) / 100)
            specific_max = round((specific_max * nb_samples_gfa) / 100)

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

    def depth_nodes_stat(self, nb_samples_gfa: int, filter_len: int = 1) -> None:
        """
        Display general statistics about segments in the graph.

        Parameters
        ----------
        nb_samples_gfa : int
            Number of samples in the GFA file.
        filter_len : int, optional
            Minimum length of segments to be considered. Defaults to 1.
        """
        self.logger.info(f"Number of samples in GFA: {nb_samples_gfa}, filter_len={filter_len}")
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
        df_samples['Filtered_Percentage'] = (df_samples['Filtered_Segments'] / df_samples['Filtered_Segments'].sum()) * 100

        df_samples_sorted = df_samples.sort_values(by='Segment_depth').reset_index(drop=True)
        samples_info_file = self.works_path.joinpath(f'{self.gfa_name}_node_depth_filtered_{filter_len}_stat_samples{self.suffix}.csv')
        self.logger.info(f"Saving segments samples info to {samples_info_file}")
        df_samples_sorted.to_csv(samples_info_file, index=False)
        print(df_samples_sorted.to_string(index=False))

    def specific_and_shared_segments(self, samples_list_A: list, samples_list_B: list = None, filter_len: int = None) -> None:
        """
        Count specific and shared segments based on the provided sample lists.

        Parameters
        ----------
        samples_list_A : list
            List of samples to check for shared segments.
        samples_list_B : list, optional
            List of samples to check for specific segments. Defaults to None.
        filter_len : int, optional
            Minimum length of segments to be considered. Defaults to None.
        """
        samples_set_A = set(samples_list_A)
        if samples_list_B:
            samples_set_B = set(samples_list_B)
        # Counters for shared and specific segments
        counter = Counter()

        # Log initial info
        self.logger.info(f"Shared on samples: {samples_list_A}")
        self.logger.info(f"Missing on samples: {samples_list_B}")

        # Read the BAM file and count total segments
        total_segments = self._nb_segments_total()
        task_id = self.progress.add_task(f"Processing segments progress...", total=total_segments, visible=True)
        with (AlignmentFile(self.bam_path, "rb", check_sq=False, threads=self.threads) as bam_file,
              self.progress):
            for segment in bam_file.fetch(until_eof=True):
                # Get segment information
                seg_length = len(segment.query_sequence)
                if filter_len and seg_length <= filter_len:
                    continue  # Skip segments shorter than filter length

                txt_samples = segment.get_tag('SW')
                samples_set_GFA_seg = set(elm.split(";")[0] for elm in txt_samples.split(','))

                # Check conditions for shared and specific segments
                # All elements of samples_list_A are in samples_list_GFA_seg
                if samples_set_A.issubset(samples_set_GFA_seg):
                    counter['counter_shared_A'] += 1
                    counter['counter_shared_A_length'] += seg_length
                    # No elements of samples_list_B are in samples_list_GFA_seg
                    if samples_list_B and samples_set_B.isdisjoint(samples_set_GFA_seg):
                        counter['counter_specific'] += 1
                        counter['counter_specific_length'] += seg_length

                self.progress.advance(task_id, advance=1)

        # Calculate percentages
        percent_shared_A = (counter['counter_shared_A'] / total_segments) * 100
        percent_specific = (counter['counter_specific'] / total_segments) * 100

        # Log results
        self.logger.info(
            f"Shared segments between {samples_list_A}: {counter['counter_shared_A']}/{total_segments} ({percent_shared_A:.2f}%)\tShared segments size: {counter['counter_shared_A_length']}")
        self.logger.info(f"Specific segments between {samples_list_A}:{counter['counter_specific']}/{total_segments} ({percent_specific:.2f}%)\tSpecific segments size: {counter['counter_specific_length']}")

    def get_segment_by_depth(self, total_samples: int, input_as_number: bool, lower_bound: int, upper_bound: int, filter_len: int) -> dict:
        """
        Recover segments based on the depth of samples within a specified percentage range.

        Parameters
        ----------
        total_samples : int
            Total number of samples.
        input_as_number : bool
            User choice for input format (percentage or int).
        lower_bound : int
            Lower bound of the interval.
        upper_bound : int
            Upper bound of the interval.
        filter_len : int
            Minimum length for nodes.

        Returns
        -------
        dict
            A dictionary of segments with their shared sample percentages.
        """
        if not input_as_number:
            if lower_bound > total_samples or upper_bound > total_samples:
                self.logger.error(
                    f"You tried to execute this function with {lower_bound=} and {upper_bound=} "
                    f"but the graph only have {total_samples} individuals, please select a correct number of individuals or use --input_as_percentage mode")
            lower_bound_perc = deepcopy(lower_bound)
            upper_bound_perc = deepcopy(lower_bound)
            lower_bound = round((lower_bound * total_samples) / 100)
            upper_bound = round((upper_bound * total_samples) / 100)
            self.logger.info(f"Parameters: {lower_bound_perc=}% = {lower_bound} individuals; {upper_bound_perc=}% = {upper_bound} individuals;{filter_len=}")
        else:
            self.logger.info(f"Parameters: {lower_bound=} individuals; {upper_bound=} individuals;{filter_len=}")
        if lower_bound > upper_bound:
            self.logger.error(f"You tried to execute this function with {lower_bound=} > {upper_bound=}")

        total_segments = self._nb_segments_total()
        segments = {}

        # Read BAM to get segments
        task_id = self.progress.add_task(f"Reading BAM to get segments...", total=total_segments, visible=True)
        with (AlignmentFile(self.bam_path, "rb", check_sq=False, threads=self.threads) as bam_file, self.progress):
            for segment in bam_file.fetch(until_eof=True):
                seq_length = len(segment.query_sequence)
                if seq_length >= filter_len :
                    segment_field_sw_sample_chr = segment.get_tag('SW') # in bam ex: SW:Z:Aphrodite;chr1,Aphrodite;chr1,Aphrodite;chr1,Ganymedite;Ganymed_chr1,Ganymedite;Ganymed_chr1,Leonidas;Leonidas_chr1,Leonidas;Leonidas_chr1,Leonidas;Leonidas_chr1,Aphrodite;chr2,Ganymedite;Ganymed_chr2,Ganymedite;Ganymed_chr2,Ganymedite;Ganymed_chr2,Leonidass;Leonidas_chr2
                    samples_set_current_segment = set(seg.split(";")[0] for seg in segment_field_sw_sample_chr.split(','))

                    sample_shared_segment = len(samples_set_current_segment)
                    # check percent of shared segment in [min_percent%, max_percent%]
                    if lower_bound <= sample_shared_segment <= upper_bound:
                        segments[segment.query_name] = sample_shared_segment

                self.progress.advance(task_id, advance=1)

        return segments

    def export_nodes_csv(self, output_csv_path: Path, size_threshold: int = 1000) -> None:
        """
        Export node information to a CSV file using pandas.

        Parameters
        ----------
        output_csv_path : Path
            Path to the output CSV file.
        size_threshold : int, optional
            Threshold to classify nodes as 'long'. Defaults to 1000.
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


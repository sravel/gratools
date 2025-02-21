import logging
import sys
from collections import defaultdict, OrderedDict, Counter
from pathlib import Path
from dataclasses import dataclass, field
import gzip
from rich import print, get_console
from pysam import AlignmentFile, AlignedSegment, qualitystring_to_array, index, view
import tempfile
from  pybedtools import BedTool
from pandas import read_csv, set_option, concat, DataFrame
from Bio.Seq import Seq
from Bio.SeqRecord import SeqRecord
from rich.progress import Progress, BarColumn, TextColumn, TimeElapsedColumn, TimeRemainingColumn
from concurrent.futures import ThreadPoolExecutor, as_completed, FIRST_COMPLETED, wait


def human_sort_key(s):
    """
    Generate a sorting key for human-like sorting.
    """
    import re
    return [int(text) if text.isdigit() else text.lower() for text in re.split('([0-9]+)', s)]

# configure display precision of floats
set_option('display.precision', 2)

@dataclass
class LinkInfo:
    """
    Class for storing link information between segments in a GFA file.

    This class is used to store the link information for segments in a GFA file, including the IDs and orientations
    of the segments that are linked to a given segment. It provides a structured way to manage and access this
    information for further processing and analysis.

    Attributes
    ----------
    ID_plus : list
        List of segment IDs that are linked to the current segment in the positive orientation.
    Orient_plus : list
        List of orientations for the segments in the `ID_plus` list.
    OrientKey_plus : list
        List of orientation keys for the segments in the `ID_plus` list.
    ID_minus : list
        List of segment IDs that are linked to the current segment in the negative orientation.
    Orient_minus : list
        List of orientations for the segments in the `ID_minus` list.
    OrientKey_minus : list
        List of orientation keys for the segments in the `ID_minus` list.
    """
    ID_plus: list
    Orient_plus: list
    OrientKey_plus: list
    ID_minus: list
    Orient_minus: list
    OrientKey_minus: list



@dataclass
class SubGraph:
    """
    A class representing a subgraph in a genomic analysis pipeline.

    Attributes:
        bam_path (Path): The file path to the BAM file.
        bed_path (Path): The file path to the BED file.
        logger (logging.Logger): The logger instance for logging messages. Defaults to a logger named "GraTools".
        sample_name (str): The name of the sample. Defaults to None.
        chromosome (str): The chromosome name. Defaults to None.
        start (int): The start position on the chromosome. Defaults to None.
        stop (int): The stop position on the chromosome. Defaults to None.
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
    segment_id_set: set = field(default_factory=set, repr=False)
    segment_id_first_query: str = None
    segment_id_first_strand: str = None
    segment_id_last_query: str = None
    segment_id_last_strand: str = None
    gfa_walk_list: list = field(default_factory=list, repr=False)
    gfa_link_list: list = field(default_factory=list, repr=False)
    gfa_segment_list: list = field(default_factory=list, repr=False)
    dict_segments_samples: defaultdict = field(default_factory=lambda: defaultdict(list), repr=False)
    dict_segments_sequence: defaultdict = field(default_factory=lambda: defaultdict(), repr=False)
    sequences_list: list = field(default_factory=list, repr=False)
    progress_dict = None
    task_id = None
    regions = None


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

        Args:
            regions (list[dict], optional): List of regions dictionaries, each with 'chromosome', 'start', and 'stop' keys.
               If None, uses the chromosome, start, and stop attributes of the object. Defaults to None.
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
        walk_dict = defaultdict(
            lambda: defaultdict(lambda: {"seg_list": OrderedDict(), "start": float('inf'), "stop": float('-inf')}))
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
            self.logger.debug(region)
            for line in region:
                chromosome_name = line.chrom
                segment_start = line.start
                segment_stop = line.stop
                segment_id = line.fields[3]
                chromosome_fragment = line.fields[4]
                haplotype_index = line.fields[5]

                if not region_start:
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
                fragment_data["seg_list"][segment_id] = ""
                fragment_data["start"] = region_start
                fragment_data["stop"] = segment_stop

            for chr_name_haplo, fragments in walk_dict.items():
                walk_list_fragment=[]
                chr_name, haplotype_index = chr_name_haplo.split(':')
                for fragment, data in fragments.items():
                    chromosome_start = data["start"]
                    chromosome_stop = data["stop"]
                    segments_order = data["seg_list"].keys()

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

    def get_chr_pos(self, progress_dict: dict, task_id: str):
        """
        Find chromosome positions for the first and last segments of a sample.

        Args:
            progress_dict (dict): Dictionary to track progress.
            task_id (str): ID of the current task.
        """
        self.progress_dict = progress_dict
        self.task_id = task_id
        self.progress_dict[self.task_id] = {
            "progress": 2,
            "total": 7,
            "description": f"[cyan]'{self.sample_name}': Search corresponding chr pos"
        }
        for segment in self.dict_segments_samples:
            if self.sample_name in self.dict_segments_samples[segment]:
                self.segment_id_first = segment
                break
        # click.secho(f"segment_id_first = {self.segment_id_first}", fg="red")
        if self.segment_id_first:
            # click.secho(f"Getting segment_id_last", fg="cyan")
            reversed_segments = list(reversed(self.dict_segments_samples))
            for segment in reversed_segments:
                if self.sample_name in self.dict_segments_samples[segment]:
                    self.segment_id_last = segment
                    break
        # click.secho(f"segment_id_last = {self.segment_id_last}", fg="red")
        # check if segment_id_first and segment_id_last are not empty
        if not self.segment_id_first or not self.segment_id_last:
            self.logger.warning(f"Sample '{self.sample_name}' not found in sub-graph")
            self.progress_dict[self.task_id] = {
                "progress": 7,
                "total": 7,
                "description": f"[yellow]WARNING: Sample '{self.sample_name}' not found in sub-graph"
            }
            return

        # print(self.bed_path)
        # Task progress: Reading BED file
        self.progress_dict[self.task_id] = {
            "progress": 3,
            "total": 7,
            "description": f"[cyan]'{self.sample_name}': Read BED to search chr pos of first and end segment"
        }

        # Initialize results containers
        df_first_list, df_last_list = [], []
        # Process BED file in chunks
        chunk_iter = read_csv(
            self.bed_path, sep="\t", header=None,
            names=["chromosome", "start", "stop", "segment_id", "fragment", "haplotype_index"],
            dtype={"chromosome": str, "start": int, "stop": int, "segment_id": str},
            engine="c", iterator=True, low_memory=False, memory_map=True, chunksize=1_000_000
        )

        for chunk in chunk_iter:
            # Supprimer les signes + et - au début du segment_id
            chunk["segment_id"] = chunk["segment_id"].str.lstrip("+-")
            # Filtrer les segments d'intérêt et les ajouter aux listes
            df_first_list.append(chunk[chunk["segment_id"] == self.segment_id_first])
            df_last_list.append(chunk[chunk["segment_id"] == self.segment_id_last])

        # Concaténer les résultats des morceaux pour obtenir les DataFrames finaux
        df_first = concat(df_first_list, ignore_index=True) if df_first_list else DataFrame()
        df_last = concat(df_last_list, ignore_index=True) if df_last_list else DataFrame()

        if df_first.empty or df_last.empty:
            self.logger.error("No matching segments found in the BED file.")
            return

        if len(df_first) > 1 or len(df_last) > 1:
            self.logger.warning("Warning duplicated fragments found")
            print(df_first)
            print(df_last)

        chromosome_first, chromosome_last = df_first["chromosome"].iloc[0], df_last["chromosome"].iloc[0]

        if chromosome_first == chromosome_last:
            # Single chromosome case
            regions = [{"chromosome": chromosome_first,
                        "start": min(df_first["start"].iloc[0], df_last["start"].iloc[0]),
                        "stop": max(df_first["stop"].iloc[0], df_last["stop"].iloc[0])}]
        else:
            # Multi-chromosome case
            regions = [
                {"chromosome": chromosome_first,
                 "start": df_first["start"].iloc[0],
                 "stop": df_first["stop"].iloc[0]},
                {"chromosome": chromosome_last,
                 "start": df_last["start"].iloc[0],
                 "stop": df_last["stop"].iloc[0]}
            ]

        self.logger.info(regions)
        # Log completion
        self.progress_dict[self.task_id] = {
            "progress": 4,
            "total": 7,
            "description": f"[cyan]'{self.sample_name}':Found corresponding chr pos"
        }
        # Step 4: Process regions
        self.compute_intersection(regions)
        self.build_walks()
        self.build_segments()

        # Log completion
        self.progress_dict[self.task_id] = {
            "progress": 7,
            "total": 7,
            "description": f"[cyan]'{self.sample_name}': End processing"
        }

    def get_chr_pos2(self, progress_dict: dict, task_id: str):

        self.progress_dict = progress_dict
        self.task_id = task_id
        self.progress_dict[self.task_id] = {
            "progress": 2,
            "total": 7,
            "description": f"[cyan]'{self.sample_name}': Search corresponding chr pos"
        }
        self.logger.debug(f"'{self.sample_name}': nb segments {len(self.segment_id_set)} {self.segment_id_set}")

        def filter_ids(feature):
            return feature[3].strip("+-") in self.segment_id_set.keys()

        # def filter_start(feature):
        #     return feature[3].strip("+-") == self.segment_id_first_query
        #
        # def filter_last(feature):
        #     return feature[3].strip("+-") == self.segment_id_last_query

        # Charger et filtrer
        bed = BedTool(self.bed_path)
        filtered_bed_all = [e for e in bed.filter(filter_ids)]
        if len(filtered_bed_all) == 0:
            self.logger.error(f"'{self.sample_name}': No matching segments found in the BED file.")
            return
        # filtered_bed_first = [e for e in bed.filter(filter_start)]
        # filtered_bed_last = [e for e in bed.filter(filter_last)]

        # if len(filtered_bed_first) == 0:
        #     # get first on filtered_bed_all:
        #     self.segment_id_first = filtered_bed_all[0][3].strip("+-")
        # else:
        #     self.segment_id_first = filtered_bed_first[0][3].strip("+-")
        # if len(filtered_bed_last) == 0:
        #     # get last on filtered_bed_all:
        #     self.segment_id_last = filtered_bed_all[-1][3].strip("+-")
        # else:
        #     self.segment_id_last = filtered_bed_last[-1][3].strip("+-")
        # self.logger.info(f"'{self.sample_name}': {len(filtered_bed_first)=} {len(filtered_bed_last)=} {len(filtered_bed_all)=}.")
        # self.logger.info(f"'{self.sample_name}': {self.segment_id_first=} {self.segment_id_last=} ")

        # Reconvertir en objet BedTool pour utiliser .to_dataframe()
        # filtered_bed_first_bt = BedTool(filtered_bed_first)
        # filtered_bed_last_bt = BedTool(filtered_bed_last)
        filtered_bed_all_bt = BedTool(filtered_bed_all)

        # Convertir en DataFrame
        # df_first = filtered_bed_first_bt.to_dataframe(
        #     names=["chromosome", "start", "stop", "segment_id", "fragment", "haplotype_index"])
        # df_last = filtered_bed_last_bt.to_dataframe(
        #     names=["chromosome", "start", "stop", "segment_id", "fragment", "haplotype_index"])
        df_all = filtered_bed_all_bt.merge(c=[4, 5, 6], o=["collapse", "distinct", "distinct"]).to_dataframe(
            names=["chromosome", "start", "stop", "segment_id", "fragment", "haplotype_index"])
        #TODO: mettre d en arguement (laisser l'utilisateur choisir un seuil de merge)
        df_all_collapse = filtered_bed_all_bt.merge(d=0, c=[4, 5, 6],
                                                    o=["collapse", "distinct", "distinct"]).to_dataframe(
            names=["chromosome", "start", "stop", "segment_id", "fragment", "haplotype_index"])
        self.logger.info(
            f"'{self.sample_name}': {len(df_all_collapse)=} {len(df_all)=}.")

        # save df_merge
        #TODO: faire un workdir
        file_output = self.bam_path.parent.parent.parent.joinpath(f'{self.bam_path.stem}_regions.csv').as_posix()
        file_output_collapse = self.bam_path.parent.parent.parent.joinpath(
            f'{self.bam_path.stem}_regions_collapse.csv').as_posix()

        df_all.to_csv(file_output, index=False, sep="\t")
        df_all_collapse.to_csv(file_output_collapse, index=False, sep="\t")
        self.logger.debug(f"DEBUG: '{self.sample_name}': {df_all=}")
        if df_all.empty:
            self.logger.error(f"'{self.sample_name}': No matching segments found in the BED file.")
            return

        self.regions = df_all_collapse[["chromosome", "start", "stop"]].to_dict(orient="records")
        self.logger.info(
            f"'{self.sample_name}': {len(self.regions)=} {self.regions=}.")

        self.logger.info(self.regions)
        # Log completion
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
        self.logger.info(f"'{self.sample_name}': Build fasta of {total} walks")
        # Accumuler les séquences en utilisant une liste pour une meilleure performance
        records = []
        for walk in self.gfa_walk_list:
            # Extraction des informations du walk
            _, sample_name, haplotype_index, chromosome_name, walk_chromosome_start, walk_chromosome_stop, segments_order = walk.split(
                "\t")

            # TODO: calcul of start stop
            # calculate offset for first and last segment
            if self.sample_name == self.sample_name_query:
                self.offset_first = self.start_query - int(walk_chromosome_start)
                self.offset_last = int(walk_chromosome_stop) - self.stop_query

                # Construction de l'identifiant de séquence
                seq_name = f"{self.sample_name}-{chromosome_name}:{self.start_query}-{self.stop_query}"
                record = SeqRecord(Seq(""), id=seq_name, name=seq_name, description="")

            # Traitement des segments
            segments = segments_order.replace('>', ',+').replace('<', ',-').split(',')[1:]
            nb_segments = len(segments)
            seq_objs = []
            # Accumulation des séquences
            self.logger.info(f"'{self.sample_name}': Build fasta of {nb_segments} segments")
            for pos, segment in enumerate(segments):
                segment_id = segment.strip('+-')
                orient = segment[0]
                seq = Seq(self.dict_segments_sequence[segment_id])
                
                if orient == "-":
                    seq = seq.reverse_complement()

                if segment_id == self.segment_id_first :
                    if pos == 0 :
                        if orient == self.segment_id_first_strand:
                            seq = seq[self.offset_first:]

                    elif pos == len(segments):
                        if orient != self.segment_id_first_strand:
                            seq = seq[:-self.offset_first]

                if segment_id == self.segment_id_last :
                    if pos == 0 :
                        if orient != self.segment_id_last_strand:
                            seq = seq[self.offset_last:]

                    elif pos == len(segments):
                        if orient == self.segment_id_last_strand:
                            seq = seq[:-self.offset_last]

                        

                seq_objs.append(seq)
            # Concaténation de toutes les séquences en une seule opération
            record.seq = sum(seq_objs, Seq(""))
            records.append(record)
            self.logger.debug(f"'{self.sample_name}': End of record")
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
    dict_link_SA_SB : defaultdict
        Dictionary for storing links between segments in the GFA file. Defaults to an empty defaultdict.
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
    """
    gfa_path: Path
    threads: int = 1
    logger: logging.Logger = field(default_factory=lambda: logging.getLogger("GraTools"))
    gfa_name: str = None
    version: float = None
    header_gfa: list = field(default_factory=list, repr=True)
    sample_reference: str = None
    bam_segments_file: Path = None
    dict_link_SA_SB: defaultdict = field(default_factory=lambda: defaultdict(), repr=False)
    dict_samples_chrom: defaultdict = field(default_factory=lambda: defaultdict(OrderedDict), repr=True)
    dict_segments_size: defaultdict = field(default_factory=lambda: defaultdict(int), repr=False)
    dict_segments_samples: defaultdict = field(default_factory=lambda: defaultdict(list), repr=False)
    dict_samples_bed: defaultdict = field(default_factory=lambda: defaultdict(OrderedDict), repr=True)
    works_path: Path = None
    bed_path: Path = None
    bam_path: Path = None
    found_minigraph = False


    def __post_init__(self):
        """Initialize paths and directories, then parse the GFA file and tag the BAM file."""
        suffixes = ''.join(self.gfa_path.suffixes)
        if ".gz" in suffixes:
            self.gfa_name = self.gfa_path.name.replace(''.join(self.gfa_path.suffixes[-2:]),'')
        elif ".gfa" in suffixes:
            self.gfa_name = self.gfa_path.stem

        self.works_path = self.gfa_path.parent / f"{self.gfa_name}_GraTools"
        self.bed_path = self.works_path / "bed_files"
        self.bed_path.mkdir(exist_ok=True, parents=True)
        self.bam_path = self.works_path / "bam_files"
        self.bam_path.mkdir(exist_ok=True, parents=True)

        self.bam_segments_file = self.bam_path / f'{self.gfa_name}.bam'
        self.header_gfa_file = self.works_path / f'header_{self.gfa_name}.txt'

        # Initialisation spécifique pour dict_link_SA_SB avec des structures par défaut
        #self.dict_link_SA_SB = defaultdict(lambda: LinkInfo([], [], [], [], [], []))
        # Initialize line type counter
        self.line_type_counts = Counter()

        self.progress =  Progress(
            TextColumn("[bold blue]{task.description}"),  # Task description
            BarColumn(),  # Progress bar
            "[progress.percentage]{task.percentage:>3.1f}%",  # Percentage completed
            "{task.completed}/{task.total} lines",  # Lines processed
            TimeElapsedColumn(),  # Time elapsed
            TimeRemainingColumn(),  # Estimated time remaining
            refresh_per_second=10,  # Less frequent updates
            transient=True
        )

        self.parse_gfa()
        self.tag_bam()
        self.save_samples_chrom()
        self.save_header()
        self.save_samples_bed()
        # Display final statistics
        # print("Summary of line types:")
        # for line_type, count in self.line_type_counts.items():
        #     print(f"{line_type}: {count} lines")

    def save_header(self):
        """Save the header information in a text file."""
        self.logger.info(f"Saving header")
        with open(self.header_gfa_file, "w") as f:
            # Add name of GFA to check if same as bam and bed
            txt_header = "\n".join(self.header_gfa)
            f.write(txt_header)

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
        self.logger.info(f"Sorting samples chromosomes, and segments in {nb_bed} BED file")
        # Initialize the progress bar
        task_id = self.progress.add_task(
            f"GFA parsing progress: Sorting samples chromosomes, and segments in {nb_bed} BED file", total=nb_bed,
            visible=True)

        def process_bed_file(sample, bed_file):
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
                futures = [executor.submit(process_bed_file, sample, bed_file) for sample, bed_file in
                           self.dict_samples_bed.items()]
                wait(futures)

    def parse_gfa(self):
        """
        Parse the GFA file to extract specific information. Reads the GFA file,
        processes each line based on its type (Header, Segment, Link, Walk),
        and performs specific actions for each line type.
        The function updates the header information, writes to a BAM file, builds a dictionary,
        and processes the walk line.
        """
        self.logger.info(f"Creating Gratools files into: {self.works_path}")
        self.logger.info(f"Reading GFA '{self.gfa_path.name}'")
        header = {'HD': {'VN': f'1.0'}}
        if self.gfa_path.exists() and self.gfa_path.is_file():
            open_fn = gzip.open if ".gz" in self.gfa_path.suffix else open

        total_lines = sum(1 for _ in open_fn(self.gfa_path, "rt"))

        # Create the progress task
        task_id = self.progress.add_task("GFA parsing progress...", total=total_lines, visible=True)
        with (open_fn(self.gfa_path, "rt") as gfa_file_in,
        AlignmentFile(self.bam_segments_file, "wb", header=header, threads=self.threads) as bam_file_out,
        self.progress):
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
                    self._parse_link_line(line)
                # Select Walk line
                elif line.startswith("W"):
                    self._parse_walk_line(line)
        self.progress.remove_task(task_id)
        if self.found_minigraph:
            self.logger.warning(f"Found sample 'MINIGRAPH'. This sample will be ignored but check issue https://github.com/ComparativeGenomicsToolkit/cactus/pull/1050")


    def _parse_walk_line(self, line):
        """Parse a walk line from a GFA file to extract relevant information."""
        type_line, sample_name, haplotype_index, chromosome_name, chromosome_start, chromosome_stop, segments_order = line.split("\t")
        if "MINIGRAPH" in sample_name.upper():
            if not self.found_minigraph:
                self.found_minigraph = True
            return
        # Update the line type counter
        self.line_type_counts[type_line] += 1
        # Ensure the sample and chromosome entries exist in the dictionary
        if sample_name not in self.dict_samples_chrom:
            self.dict_samples_chrom[sample_name] = {}
        if chromosome_name not in self.dict_samples_chrom[sample_name]:
            self.dict_samples_chrom[sample_name][chromosome_name] = []

        # Add the chromosome range to the sample's chromosome dictionary
        chrom_range = f"{chromosome_start}\t{chromosome_stop}"
        self.dict_samples_chrom[sample_name][chromosome_name].append(chrom_range)

        segment_start_chr = int(chromosome_start)

        # Parse the segments order and process each segment
        for seg_id in segments_order.replace('>', ',+').replace('<', ',-').split(',')[1:]:
            is_positive_strand = '+' in seg_id
            seg_id_only = seg_id.strip('+-')

            # Ensure the segment entry exists in the segments dictionary
            if seg_id_only not in self.dict_segments_samples:
                self.dict_segments_samples[seg_id_only] = []

            # Append the segment information to the relevant dictionaries
            # TODO: fix segment duplicated on same walk => dict of dict?
            sample_chromosome = f"{sample_name};{chromosome_name}"
            self.dict_segments_samples[seg_id_only].append(sample_chromosome)

            segment_size = self.dict_segments_size[seg_id_only]
            segment_stop_chr = segment_start_chr + segment_size

            line_bed = f"{chromosome_name}\t{segment_start_chr}\t{segment_stop_chr}\t{seg_id}\t{chromosome_start}:{chromosome_stop}\t{haplotype_index}"
            # Open the file in append mode if not already done
            if sample_name not in self.dict_samples_bed:
                self.dict_samples_bed[sample_name] = open(self.bed_path / f"{sample_name}.bed", "a")
            # Write the line to the corresponding sample file
            self.dict_samples_bed[sample_name].write(f"{line_bed}\n")

            segment_start_chr = segment_stop_chr


    def _parse_link_line(self, line):
        """Build a dictionary to store the links between segments in a GFA file."""
        type_line, seg_id_1, orient_seg_1, seg_id_2, orient_seg_2, *_ = line.split("\t")
        # Update the line type counter
        self.line_type_counts[type_line] += 1
        return
        # Replace orientation with 1 for "+" and -1 for "-"
        orient_seg_1 = 1 if orient_seg_1 == "+" else -1
        orient_seg_2 = 1 if orient_seg_2 == "+" else -1

        # Access lists in the LinkInfo structure for seg_id_1
        link_info_1 = self.dict_link_SA_SB[seg_id_1]
        link_info_1.ID_plus.append(seg_id_2)
        link_info_1.Orient_plus.append(orient_seg_2)
        link_info_1.OrientKey_plus.append(orient_seg_1)

        # Access lists in the LinkInfo structure for seg_id_2
        link_info_2 = self.dict_link_SA_SB[seg_id_2]
        link_info_2.ID_minus.append(seg_id_1)
        link_info_2.Orient_minus.append(orient_seg_1)
        link_info_2.OrientKey_minus.append(orient_seg_2)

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
            - The "SB" tag is commented out in the AlignedSegment object.
            - The "SA" tag is commented out in the AlignedSegment object.
            - The "SW" tag is commented out in the AlignedSegment object.

        """
        type_line, seg_id, sequence, *supp = line.split("\t")
        # Update the line type counter
        self.line_type_counts[type_line] += 1
        # Add segment size to dict
        self.dict_segments_size[seg_id] = len(sequence)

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
        segment.query_qualities = qualitystring_to_array("*" * self.dict_segments_size[seg_id])
        segment.tags = (("SU", ','.join(supp)),)

        bam_file_out.write(segment)

    def tag_bam(self):
        """
        Tags the BAM file with the given dictionary of segment links and segment samples.

        This function takes the `self.bam_segments_file` and uses the `Bam` class to tag it with the
        `self.dict_link_SA_SB` and `self.dict_segments_samples` dictionaries. The resulting tagged BAM file
        is then assigned to `self.bam_segments_file`.

        Parameters:
            self (object): The instance of the class.

        Returns:
            None
        """
        bam = GratoolsBam(bam_path=self.bam_segments_file)
        self.bam_segments_file = bam.tag(self.dict_link_SA_SB, self.dict_segments_samples)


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
            total_segments = sum(1 for _ in AlignmentFile(bam_temp.name, "rb", check_sq=False, threads=self.threads))
            with AlignmentFile(bam_temp.name, "rb", check_sq=False, threads=self.threads) as bam_file_filter:
                for segment in bam_file_filter.fetch(until_eof=True):
                    txt_segment = f"S\t{segment.query_name}\t{segment.query_sequence}\t{segment.get_tag('SU')}"
                    gfa_segments_list.append(txt_segment)
                    # Get samples on segment
                    txt_samples = segment.get_tag('SW')
                    dict_segments_samples[segment.query_name] = txt_samples.replace(',', ';').split(";")
                    # Get sequence
                    dict_segments_sequence[segment.query_name] = segment.query_sequence
        return gfa_segments_list, dict_segments_samples, dict_segments_sequence

    def tag(self, dict_link_SA_SB: dict, dict_segments_samples: dict):
        """
        Add tags to the BAM file with the given dictionary data.

        Parameters:
            dict_link_SA_SB (dict): Dictionary containing link information for SA and SB.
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
                #progress.advance(task_id, advance=1)
                # if segment not in dict_link_SA_SB:
                #     txt_before = txt_after = ""
                # else:
                #     link_info = dict_link_SA_SB[segment.query_name]
                #
                #     # Générer les chaînes pour segments après
                #     txt_after = ",".join((f"({C},{A},{B})" for A, B, C in zip(
                #         link_info.ID_plus,
                #         link_info.Orient_plus,
                #         link_info.OrientKey_plus
                #     )))
                #
                #     # Générer les chaînes pour segments avant
                #     txt_before = ",".join((f"({C},{A},{B})" for A, B, C in zip(
                #         link_info.ID_minus,
                #         link_info.Orient_minus,
                #         link_info.OrientKey_minus
                #     )))
                # add SW tag
                txt_seg_samples = ",".join(dict_segments_samples[segment.query_name])

                # add list of tuple with segment orientation, segment_before id, segment orientation of segment_before id
                # segment.set_tag("SB", f"{txt_before}", replace=False)  # segments before
                # segment.set_tag("SA", f"{txt_after}", replace=False)  # segments after
                segment.set_tag("SW", f"{txt_seg_samples}", replace=False)  # Samples walks
                bam_file_out.write(segment)
        segment_tag_path.rename(self.bam_path)
        self.index_bam()
        return segment_tag_path

    def core_dispensable_ratio(self, output_base_path, nb_samples_gfa, input_as_number, shared_min=1, specific_max=None, filter_len=1):
        """
        Analyze and save segments core and dispensable ratio to CSV files.

        Parameters:
            output_base_path (Path): Base path for the output CSV files.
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
                seg_id = segment.query_name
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
        core_dispensable_ratio_file = output_base_path.parent.joinpath(f"{output_base_path.stem}_shared_by_{shared_min}_specific_to_{specific_max}_filtered_{filter_len}_ratio.csv")
        self.logger.info(f"Saving segments info to {core_dispensable_ratio_file}")
        df_segments.to_csv(core_dispensable_ratio_file, index=False)
        print(df_segments.to_string(index=False))



    def depth_nodes_stat(self, output_base_path, nb_samples_gfa, filter_len=1):
        """
        Display general statistics about segments in the graph

        Parameters:
            output_base_path (Path): Base path for the output CSV files.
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
        df_samples = DataFrame(list(dico_count_samples.items()), columns=['Node_depth', 'Segments'])
        df_samples['Percentage'] = (df_samples['Segments'] / df_samples['Segments'].sum()) * 100

        df_samples_filtered = DataFrame(list(dico_count_samples_filtered.items()),
                                        columns=['Node_depth', 'Filtered_Segments'])
        df_samples = df_samples.merge(df_samples_filtered, on='Node_depth', how='outer').fillna(0)
        df_samples['Filtered_Percentage'] = (df_samples['Filtered_Segments'] / df_samples[
            'Filtered_Segments'].sum()) * 100

        df_samples_sorted = df_samples.sort_values(by='Node_depth').reset_index(drop=True)
        samples_info_file = output_base_path.parent.joinpath(f"{output_base_path.stem}_node_depth_filtered_{filter_len}_stat_samples.csv")
        self.logger.info(f"Saving segments samples info to {samples_info_file}")
        df_samples_sorted.to_csv(samples_info_file, index=False)
        print(df_samples_sorted.to_string(index=False))


    def specific_and_shared_segments(self, samples_list_A=None, samples_list_B=None, filter_len=None):
        """
        Count specific and shared segments based on the provided sample lists.

        Parameters:
            samples_list_A (list): List of samples to check for shared segments.
            samples_list_B (list): List of samples to check for specific segments.
            filter_len (int): Minimum length of segments to be considered.

        Returns:
            None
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
                if seg_length <= filter_len:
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

        if input_as_number:
            if lower_bound > total_samples or upper_bound > total_samples:
                self.logger.error(
                    f"You tried to execute this function with {lower_bound=} and {upper_bound=} "
                    f"but the graph only have {total_samples} individuals, please select a correct number of individuals or use --input_as_percentage mode")
        else:
            lower_bound = round((lower_bound * total_samples) / 100)
            upper_bound = round((upper_bound * total_samples) / 100)
            self.logger.info(f"Parameters : {lower_bound=} individuals; {upper_bound=} individuals;")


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

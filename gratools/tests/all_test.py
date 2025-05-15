import os
import hashlib
import mmap
import shutil
import subprocess
from pathlib import Path
import textwrap
from shutil import rmtree

import pytest
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.syntax import Syntax
from rich.table import Table
from rich.align import Align
from gratools import AsyncGfaDatabase
import aiosqlite
# ———————————————————————————————
# CONFIGURATION
# ———————————————————————————————

GREEN = "\033[32m"
RESET = "\033[0m"

GFA = Path(os.environ.get("GFA", "/shared/home/sravel/glp701/sandbox/gratools/data-gratools/Rice/Og_cactus.gfa.gz"))
THREADS = int(os.environ.get("THREADS", 6))
MD5_DIR = Path(os.environ.get("MD5_DIR", "md5sum_tests"))
FORCE_TEST = os.environ.get("FORCE_TEST", "1") == "1"
CAPTURE_OUTPUT = os.environ.get("CAPTURE_OUTPUT", "1") == "1"
CI_PROJECT_DIR = os.environ.get("CI_PROJECT_DIR", None)

console = Console()

# Flag to allow subsequent tests only if the index test passed
INDEX_PASSED = False

TEST_CONFIGS = [
    ("index -t {}", "md5sum_index.txt"),
    ("list_samples --save -t {}", "md5sum_list_samples.txt"),
    ("list_chr --save -t {}", "md5sum_list_chr.txt"),
    ("list_chr --save --full -t {}", "md5sum_list_chr_full.txt"),
    ("extract_sub_graph -sn CG14 -c CG14_Chr07 --start 10000 --end 15000 --all_samples -t {}", "md5sum_extract.txt"),
    ("get_fasta -sn CG14 -c CG14_Chr07 --start 10000 --end 15000 --all_samples -t {}", "md5sum_get_fasta.txt"),
]

# Dictionary to track failures and totals per command
command_results = {tpl.split()[0]: {"failed": 0, "total": 0} for tpl, _ in TEST_CONFIGS}

# ———————————————————————————————
# UTILITY FUNCTIONS
# ———————————————————————————————

def calculate_md5_mmap(file_path: Path) -> str:
    """Calculate the MD5 hash of a file using memory mapping."""
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mm:
        hash_md5.update(mm)
    return hash_md5.hexdigest()

async def compute_links_checksum_async(db: AsyncGfaDatabase) -> str:
    """Export sorted link data and compute its MD5 asynchronously."""
    # Open a direct connection to run a synchronous query via aiosqlite
    async with aiosqlite.connect(db.db_file.as_posix()) as conn:
        cursor = await conn.execute(
            "SELECT * FROM links ORDER BY seg_id_1, seg_id_2"
        )
        rows = await cursor.fetchall()
    content = "\n".join(map(str, rows))
    return hashlib.md5(content.encode()).hexdigest()

def load_reference_md5(md5_file: Path) -> dict[str, str]:
    """Load reference MD5 hashes from a file."""
    reference = {}
    with open(md5_file, "r") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            md5_hash, name = line.split()
            reference[name] = md5_hash
    return reference

def get_expected_files(md5_file: Path, work_dir: Path) -> list[Path]:
    """Return expected output file paths from MD5 file."""
    reference = load_reference_md5(md5_file)
    return [
        (Path(name) if Path(name).is_absolute() else (work_dir / name).resolve())
        for name in reference
    ]

def execute_gratools(cmd_template: str, md5_file: str, output_dir: Path) -> tuple[list[Path], str]:
    """Run a GraTools command and return expected files and command base."""
    if output_dir.exists():
        rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    base_command = cmd_template.format(THREADS)
    base = base_command.split()[0]
    args = ["gratools"] + base_command.split()
    if base != "index":
        args += ["--outdir", str(output_dir)]
        expected_dir = output_dir
    else:
        expected_dir = GFA.parent
        # Calcule le dossier de sortie “index”
        # GraName = nom du fichier sans suffixes
        gra_name = GFA.name.rsplit('.', maxsplit=len(GFA.suffixes))[0]
        index_dir = GFA.parent / f"{gra_name}_GraTools_INDEX"
        if index_dir.exists():
            rmtree(index_dir)

    args += ["-g", str(GFA)]

    # Display command with Rich, adapted to terminal width
    command_str = " ".join(args)
    terminal_width = shutil.get_terminal_size().columns
    wrapped_command = "\n".join(textwrap.wrap(command_str, width=terminal_width))

    # Centered title
    title = Text(f"\n{'#' * (len(base) + 4)}\n# {base.upper()} #\n{'#' * (len(base) + 4)}\n# Running GraTools Command", style="bold cyan", justify="left")
    console.print(Align.left(title))
    console.print(Syntax(wrapped_command, "bash", theme="monokai"))

    # Stream subprocess output in real-time
    process = subprocess.Popen(
        args,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    # Read stdout and stderr line by line
    stdout_lines = []
    stderr_lines = []

    with process.stdout as out, process.stderr as err:
        if CAPTURE_OUTPUT:
            # Centered title for capture output
            title = Text(f"\n# Command output", style="bold cyan", justify="left")
            console.print(Align.left(title))
            for line in out:
                stdout_lines.append(line)
                console.print(line.rstrip())
        # Check if there are any error lines before displaying the error title
        error_lines = list(err)
        if error_lines:
            # Centered title for capture output
            title = Text(f"\n# Command Error\n\n", style="bold red", justify="left")
            console.print(Align.left(title))
            for line in error_lines:
                stderr_lines.append(line)
                console.print(Panel(line.rstrip(), title="stderr", style="red"))

    process.wait()

    expected_paths = get_expected_files(MD5_DIR / md5_file, expected_dir)
    return expected_paths, base

# ———————————————————————————————
# TESTS
# ———————————————————————————————

@pytest.mark.parametrize(
    "cmd_template, md5_file", TEST_CONFIGS,
    ids=[tpl.split()[0] for tpl, _ in TEST_CONFIGS]
)
@pytest.mark.asyncio
async def test_gratools(cmd_template, md5_file, tmp_path):
    """Test GraTools outputs: record failures but allow full test suite to run."""
    global INDEX_PASSED
    base = cmd_template.split()[0]

    # Skip non-index tests if index failed
    if base != "index" and not INDEX_PASSED and not FORCE_TEST:
        pytest.skip(f"Skipping {base} because index test failed")

    expected_files, _ = execute_gratools(cmd_template, md5_file, tmp_path)
    reference = load_reference_md5(MD5_DIR / md5_file)

    failed = 0
    total = len(expected_files)

    # Centered title for results
    title = Text(f"\n# Test Results", style="bold cyan", justify="left")
    console.print(Align.left(title))

    table = Table(title=f"Results for {base.upper()}")
    table.add_column("File", style="cyan")
    table.add_column("Status", style="magenta", justify="center")
    table.add_column("Details", style="yellow")

    for fp in expected_files:
        if not fp.exists():
            table.add_row(fp.name, "❌ FAILED", "File missing")
            failed += 1
        else:
            if fp.suffix != ".db":
                md5 = calculate_md5_mmap(fp)
            else:
                # Adaptation à la nouvelle API asynchrone
                db = AsyncGfaDatabase(fp)
                # 1) Établit et initialise la connexion (schéma + WAL)
                await db.connect()
                # 2) Crée les index
                await db.create_indexes()
                # 3) Export et MD5 depuis la connexion partagée
                md5 = await compute_links_checksum_async(db)
                # 4) Fermeture propre de la connexion et du worker SQL
                await db.close()

            key = next(k for k in reference if k.endswith(fp.name))
            if md5 == reference[key]:
                table.add_row(fp.name, "✅ PASSED", "MD5 match")
            else:
                table.add_row(fp.name, "❌ FAILED", f"Expected {reference[key]}, got {md5}")
                failed += 1

    console.print(table)

    # Update command-level stats
    command_results[base]["failed"] += failed
    command_results[base]["total"] += total

    # If index and all passed, set flag
    if base == "index" and failed == 0:
        INDEX_PASSED = True
    # Fail this test if any file failed
    if failed > 0 and CI_PROJECT_DIR:
        # copy output to CI artifact
        Path(f"{CI_PROJECT_DIR}/artifacts").mkdir(exist_ok=True, parents=True)
        shutil.copytree(tmp_path, Path(CI_PROJECT_DIR) / "artifacts", dirs_exist_ok=True)
        console.print(f"[red] Copy temporary directory to artifacts {CI_PROJECT_DIR}/artifacts.")

    elif failed >0:
        raise AssertionError(f"{base}: {failed}/{total} tests failed")

    # Clean up if no fail
    elif not failed and tmp_path.exists():
        shutil.rmtree(tmp_path)
        console.print(f"[green]🧹 Cleanup temporary directory: '{tmp_path}'.")

# ———————————————————————————————
# SUMMARY FIXTURE
# ———————————————————————————————

@pytest.fixture(scope="session", autouse=True)
def cleanup_and_summary():
    """
    Fixture to print summary of failures.
    """
    # Before yield: nothing
    yield
    # Print summary
    title = Text(f"\n{'#' * (len('SUMMARY') + 4)}\n# SUMMARY #\n{'#' * (len('SUMMARY') + 4)}", style="bold cyan", justify="left")
    console.print(Align.left(title))
    summary = Table(title="[bold green]Summary of Failures")
    summary.add_column("Command", style="cyan")
    summary.add_column("Failures", style="red", justify="center")
    summary.add_column("Total", style="yellow", justify="center")

    total_failed = 0
    for cmd, stats in command_results.items():
        if stats["failed"]:
            summary.add_row(cmd, str(stats["failed"]), str(stats["total"]))
            total_failed += stats["failed"]
    if summary.row_count:
        console.print(summary)
    else:
        console.print("[bold green]✅ All tests passed.")

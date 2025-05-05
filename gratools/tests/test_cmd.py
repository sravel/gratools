import pytest
import subprocess
from pathlib import Path
from gratools.tests.tests_functions import get_generated_files_from_md5, calculate_md5_mmap, load_reference_md5
import shutil

# find GraTools-output_Og_cactus/Og* -type f -print0 | xargs -0 md5sum > md5sum_list_samples.txt

# Couleurs de texte
BLACK="\033[30m"
RED="\033[31m"
GREEN="\033[32m"
YELLOW="\033[33m"
BLUE="\033[34m"
MAGENTA="\033[35m"
CYAN="\033[36m"
WHITE="\033[37m"
RESET = "\033[0m"

def pytest_addoption(parser):
    """Add custom command-line options to pytest."""
    parser.addoption("--gfa", action="store", default=None, help="GFA file")
    parser.addoption("--command_base", action="store", default=None, help="Base command without -g")
    parser.addoption("--reference_md5_file", action="store", default=None, help="Reference MD5 file")

def pytest_collection_modifyitems(items):
    for item in items:
        # Remplacer "test_cmd.py::" par "-index::"
        new_nodeid = item._nodeid.replace("test_cmd.py::", "")
        item._nodeid = new_nodeid

# add header info
def pytest_report_header(config):
    command = config.getoption("--command_base")
    all_cmd = f"gratools {command} -g {config.getoption('--gfa').strip('"')}"
    return f"{GREEN}Commande testée: '{all_cmd}'{RESET}"


# --- Fixtures and Options ---
@pytest.fixture(scope="session")
def command_options(request):
    """Fixture to retrieve command options from pytest configuration."""
    gfa_file = Path(request.config.getoption("--gfa").strip('"'))
    work_dir = gfa_file.parent
    command_base = request.config.getoption("--command_base")
    reference_md5_file = request.config.getoption("--reference_md5_file").strip('"')
    return work_dir, command_base, gfa_file, reference_md5_file

# Exécute la commande une seule fois avant tous les tests
@pytest.fixture(scope="session", autouse=True)
@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def run_gratools_command(command_options):
    """Fixture pour exécuter la commande une fois avant tous les tests."""
    work_dir, command_base, gfa_file, reference_md5_file = command_options

    # Vérifie que le fichier GFA existe
    assert gfa_file.exists(), f"Le fichier GFA {gfa_file} n'existe pas."

    # Construit la commande complète
    command = ["gratools"] + command_base.split() + ["-g", str(gfa_file)]

    # Exécute la commande en tant que sous-processus
    try:
        result = subprocess.run(
            command,
            cwd=work_dir,
            capture_output=True,
            text=True,
            check=True
        )
    except subprocess.CalledProcessError as e:
        pytest.fail(f"Erreur lors de l'exécution de la commande :\n{e.stderr}")

    return result

# --- Dynamic Parametrization via pytest_generate_tests ---

def pytest_generate_tests(metafunc):
    """Generate test parameters dynamically based on the MD5 reference file."""
    if "output_file" in metafunc.fixturenames:
        # Retrieve options from the config
        gfa_file = Path(metafunc.config.getoption("--gfa").strip('"'))
        work_dir = gfa_file.parent
        reference_md5_file = metafunc.config.getoption("--reference_md5_file").strip('"')
        # Generate the list of files using your utility function
        files = get_generated_files_from_md5(reference_md5_file, work_dir)
        # Récupérer la commande pour l'afficher dans l'ID du test
        command_base = metafunc.config.getoption("--command_base").split(" ")[0]
        # Utiliser les noms de fichiers et la commande dans l'ID
        metafunc.parametrize(
            "output_file",
            files,
            ids=[f"{command_base} - {f.name}" for f in files]
        )

# --- Tests ---
def test_file_exists(run_gratools_command, output_file):
    """Check that the generated file exists."""
    assert output_file.exists(), f"The file {output_file} was not generated!"

def test_file_md5(run_gratools_command, output_file, command_options):
    """Check that the MD5 of the generated file matches the reference."""
    _, _, _, reference_md5_file = command_options
    generated_md5 = calculate_md5_mmap(output_file)
    reference_md5 = load_reference_md5(reference_md5_file)

    # Look for a key in the dictionary that ends with the generated file name
    matching_keys = [key for key in reference_md5 if key.endswith(output_file.name)]
    assert len(matching_keys) == 1, (
        f"Unable to find a unique match for {output_file.name} in the MD5 file. "
        f"Keys found: {matching_keys}"
    )
    expected_md5 = reference_md5[matching_keys[0]]
    assert generated_md5 == expected_md5, f"MD5 mismatch for {output_file.name} (expected: {expected_md5}, got: {generated_md5})"

# --- CLEAN ---
@pytest.fixture(scope="session", autouse=True)
def cleanup_generated_files(command_options):
    """Cleanup generated output files and GraTools-output_* directories after tests are done."""
    work_dir, _, _, reference_md5_file = command_options
    generated_files = get_generated_files_from_md5(reference_md5_file, work_dir)
    if "index" not in generated_files[0].as_posix().lower():
        # Supprimer les fichiers listés dans le fichier MD5
        for file_path in generated_files:
            if file_path.exists():
                try:
                    file_path.unlink()
                    print(f"[CLEANUP] Removed file: {file_path}")
                except Exception as e:
                    print(f"[CLEANUP] Failed to remove file {file_path}: {e}")

        # Supprimer les répertoires de sortie correspondant au pattern GraTools-output_*
        for dir_path in work_dir.iterdir():
            if dir_path.is_dir() and dir_path.name.startswith("GraTools-output_"):
                try:
                    shutil.rmtree(dir_path)
                    print(f"[CLEANUP] Removed directory: {dir_path}")
                except Exception as e:
                    print(f"[CLEANUP] Failed to remove directory {dir_path}: {e}")
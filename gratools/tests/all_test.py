import pytest
from click.testing import CliRunner
from gratools.main import main_command
from pathlib import Path
import hashlib, mmap

# --- Fonctions utilitaires ---
# Function to calculate MD5 using mmap
def calculate_md5_mmap(file_path):
    """Calculate the MD5 checksum of a file using mmap."""
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as mm:
            hash_md5.update(mm)
    return hash_md5.hexdigest()

# Load reference MD5 checksums
def load_reference_md5(md5_file):
    """Load reference MD5 checksums from a file."""
    reference_md5 = {}
    with open(md5_file, "r") as f:
        for line in f:
            line = line.strip()
            if not line:  # Skip empty lines
                continue
            parts = line.split()
            if len(parts) != 2:
                raise ValueError(f"Malformed line in {md5_file}: '{line}'")
            md5, filename = parts
            reference_md5[filename] = md5
    return reference_md5

# Update the list of generated files from the MD5 file
def get_generated_files_from_md5(md5_file, out_dir):
    """Extract generated files from the reference MD5 file."""
    reference_md5 = load_reference_md5(md5_file)
    generated_files = [out_dir / filename for filename in reference_md5.keys()]  # Using Pathlib
    return generated_files


# --- Paramétrage des configurations de tests ---

# Chaque tuple contient : (command_base, reference_md5_file)
test_configs = [
    ("index -t 6", "md5sum_index.txt"),
    ("list_samples --save -t 6", "md5sum_list_samples.txt"),
    ("list_chr --save -t 6", "md5sum_list_chr.txt"),
    ("extract_sub_graph -sn CG14 -c CG14_Chr07 --start 10000 --end 15000 --all_samples -t 6", "md5sum_extract.txt"),
]

# Paramètre commun : le fichier GFA (chemin complet)
GFA_FILE = Path("/shared/home/sravel/glp701/sandbox/gratools/data-gratools/Rice/Og_cactus.gfa.gz")

# Le dossier de travail est le répertoire parent du fichier GFA
WORK_DIR = GFA_FILE.parent

# Déduction du répertoire de sortie à partir du fichier GFA
OUT_DIR = WORK_DIR / f"GraTools-output_{GFA_FILE.stem}"

# --- Fixture pour exécuter la commande une seule fois par configuration ---

@pytest.fixture(scope="function")
def run_command(request):
    """Exécute la commande pour une configuration donnée."""
    config = request.param
    command_base, reference_md5_file = config
    runner = CliRunner()
    # On construit la commande complète avec le fichier GFA
    command = f"{command_base} -g {GFA_FILE}"
    print(f"Commande exécutée : {command}")
    result = runner.invoke(main_command, command.split())
    print(f"Sortie de la commande : {result.output}")
    print(f"Code de sortie : {result.exit_code}")
    assert result.exit_code == 0, f"Erreur lors de l'exécution de la commande: {result.output}"
    return result, reference_md5_file

# --- Fixture pour générer la liste des fichiers de sortie à partir du fichier MD5 ---
# Supposons que get_generated_files_from_md5 prenne (reference_md5_file, WORK_DIR)
@pytest.fixture
def generated_files(run_command):
    _, reference_md5_file = run_command
    return get_generated_files_from_md5(reference_md5_file, WORK_DIR)

# --- Tests paramétrés ---

@pytest.mark.parametrize("run_command", test_configs, indirect=True)
def test_files_exist(run_command, generated_files):
    """Vérifie que tous les fichiers générés existent."""
    for output_file in generated_files:
        assert output_file.exists(), f"Le fichier {output_file} n'a pas été généré !"

@pytest.mark.parametrize("run_command", test_configs, indirect=True)
def test_files_md5(run_command, generated_files):
    """Vérifie que le MD5 de chaque fichier généré correspond à la référence."""
    _, reference_md5_file = run_command
    ref_md5 = load_reference_md5(reference_md5_file)
    for output_file in generated_files:
        generated = calculate_md5_mmap(output_file)
        # On recherche la clé qui se termine par le nom du fichier
        matching_keys = [k for k in ref_md5 if k.endswith(output_file.name)]
        assert len(matching_keys) == 1, (
            f"Correspondance unique non trouvée pour {output_file.name}. Clés trouvées: {matching_keys}"
        )
        expected = ref_md5[matching_keys[0]]
        assert generated == expected, (
            f"MD5 mismatch pour {output_file} (attendu: {expected}, obtenu: {generated})"
        )

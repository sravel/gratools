import pytest
from click.testing import CliRunner
from gratools.main import main_command
from pathlib import Path
from gratools.tests.tests_functions import get_generated_files_from_md5, calculate_md5_mmap, load_reference_md5


# find GraTools-output_Og_cactus/Og* -type f -print0 | xargs -0 md5sum > md5sum_list_samples.txt
# --- Fixtures and Options ---
@pytest.fixture(scope="session")
def command_options(request):
    """Fixture to retrieve command options from pytest configuration."""
    gfa_file = Path(request.config.getoption("--gfa").strip('"'))
    work_dir = gfa_file.parent
    command_base = request.config.getoption("--command_base")
    reference_md5_file = request.config.getoption("--reference_md5_file").strip('"')
    return work_dir, command_base, gfa_file, reference_md5_file

# Run the command once before all tests
@pytest.fixture(scope="session", autouse=True)
@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def run_gratools_command(command_options):
    """Fixture to run the command once before all tests."""
    work_dir, command_base, gfa_file, reference_md5_file = command_options
    print(command_base)
    print(gfa_file)
    print(reference_md5_file)
    runner = CliRunner()

    # Ensure the GFA file exists
    assert gfa_file.exists(), f"The GFA file {gfa_file} does not exist."

    command = f"{command_base} -g {gfa_file}"
    # print(f"Executed command: {command}")

    result = runner.invoke(main_command, command.split())
    # print(f"Command output: {result.output}")
    # print(f"Exit code: {result.exit_code}")

    # Verify that the command executed successfully
    assert result.exit_code == 0, f"Error executing the command: {result.output}"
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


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
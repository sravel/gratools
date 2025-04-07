def pytest_addoption(parser):
    """Add custom command-line options to pytest."""
    parser.addoption("--gfa", action="store", default=None, help="GFA file")
    parser.addoption("--command_base", action="store", default=None, help="Base command without -g")
    parser.addoption("--reference_md5_file", action="store", default=None, help="Reference MD5 file")

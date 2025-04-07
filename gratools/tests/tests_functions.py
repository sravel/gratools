import hashlib
import mmap
from pathlib import Path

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

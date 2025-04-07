
GFA_FILE="/shared/home/sravel/glp701/sandbox/gratools/data-gratools/Rice/Og_cactus.gfa.gz"
pytest test_cmd.py --gfa=$GFA_FILE --command_base="index -t 6" --reference_md5_file="md5sum_index.txt"
pytest test_cmd.py --gfa=$GFA_FILE --command_base="list_samples --save -t 6" --reference_md5_file="md5sum_list_samples.txt"
pytest test_cmd.py --gfa=$GFA_FILE --command_base="list_chr --save -t 6" --reference_md5_file="md5sum_list_chr.txt"
pytest test_cmd.py --gfa=$GFA_FILE --command_base="list_chr --save -t 6 --full" --reference_md5_file="md5sum_list_chr_full.txt"
pytest test_cmd.py --gfa=$GFA_FILE --command_base="extract_sub_graph -sn CG14 -c CG14_Chr07 --start 10000 --end 15000 --all_samples -t 6" --reference_md5_file="md5sum_extract.txt"



























#!/bin/bash

# Define the GFA file path
GFA_FILE="/shared/home/sravel/glp701/sandbox/gratools/data-gratools/Rice/Og_cactus.gfa.gz"

# Array of command bases and corresponding MD5 reference files
declare -a commands=(
    "index -t 6:md5sum_index.txt"
    "list_samples --save -t 6:md5sum_list_samples.txt"
    "list_chr --save -t 6:md5sum_list_chr.txt"
    "extract_sub_graph -sn CG14 -c CG14_Chr07 --start 10000 --end 15000 --all_samples -t 6:md5sum_extract.txt"
)

# Loop over the commands and execute pytest
for cmd in "${commands[@]}"; do
    COMMAND_BASE=$(echo "$cmd" | cut -d':' -f1)
    REFERENCE_MD5_FILE=$(echo "$cmd" | cut -d':' -f2)
    pytest test_cmd.py --gfa="$GFA_FILE" --command_base="$COMMAND_BASE" --reference_md5_file="$REFERENCE_MD5_FILE"
done

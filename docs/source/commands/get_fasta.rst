.. click:: gratools.main:get_fasta
   :prog: gratools get_fasta
   :nested: full

Notes:
- The `--sample` option specifies the linear genome used to locate the desired region within the graph.
- The `--chr` option identifies the chromosome (or walk) within the graph for the provided sample.
- If `--end` is omitted, the region will extend to the end of the chromosome.
- If `--start` and `--end` are omitted, the entire chromosome will be extracted.
- The output is saved as a FASTA file. If multiple samples are specified, a multi-FASTA file will be created.
- Use `--suffix` to append a prefix to output filenames, helping to avoid overwriting files.
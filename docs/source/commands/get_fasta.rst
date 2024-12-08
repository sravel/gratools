.. click:: gratools.main:get_fasta
   :prog: gratools get_fasta
   :nested: full

.. raw:: html

    <b>Notes</b>

* The `--sample` option specifies the linear genome used to locate the desired region within the graph.

* The `--chr` option identifies the chromosome (or walk) within the graph for the provided sample.

* If `--end` is omitted, the region will extend to the end of the chromosome.

* If `--start` and `--end` are omitted, the entire chromosome will be extracted.

* The output is saved as a FASTA file. If multiple samples are specified, a multi-FASTA file will be created.

* Use `--suffix` to append a prefix to output filenames, helping to avoid overwriting files.

* The `--all` option  extract all samples in the graph. **Mutually exclusive** with `--samples_list`.
  If `--samples_list` is not provided, this option is implied by default, and the tool will extract sequences for all the samples in the graph.
  **Default**: `False` (or equivalent to `--only`).

- The `--only` option is by default. It means extracting sequences only for the sample specified with `--sample`.
  This option is **implicit** and **should not be provided** if you only want sequences from one sample.

### Example of Usage

* Extract a sequence for a specific sample and chromosome

.. code-block:: bash

    $ gratools get_fasta -g Og_cactus.gfa.gz --sample CG14 --chr CG14_Chr07 --start 10000 --end 15000
    GLOBAL: Samples progression: ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 1/1
    CG14: End processing         ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
    Saving in Og_cactus_subgraph_CG14-CG14_Chr07-10000-15000.fasta

* Extract a sequence from all samples included in the graph

.. code-block:: bash

    $ gratools get_fasta -g Og_cactus.gfa.gz --sample CG14 --chr CG14_Chr07 --start 10000 --end 15000 --all -t 8
    GLOBAL: Samples progression: ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 4/4
    Og20: End processing         ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
    Og103: End processing        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
    Og182: End processing        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
    Tog5681: End processing      ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
    Saving in Og_cactus_subgraph_CG14-CG14_Chr07-10000-15000.fasta

* Extract a sequence for a list of samples provided in a file

.. code-block:: bash

    $ cat list_samples2extract.txt
    Og20
    Og103

    $ gratools get_fasta -g Og_cactus.gfa.gz --sample CG14 --chr CG14_Chr07 --start 10000 --end 15000  -l list_samples2extract.txt
    GLOBAL: Samples progression: ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 2/2
    Og20: End processing         ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
    Og103: End processing        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
    Saving in Og_cactus_subgraph_CG14-CG14_Chr07-10000-15000.fasta

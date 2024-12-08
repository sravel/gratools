.. click:: gratools.main:get_fasta
   :prog: gratools get_fasta
   :nested: full

.. raw:: html

    <b>Notes</b>
<ul>
<li> The `--sample` option specifies the linear genome used to locate the desired region within the graph.</li>
<li> The `--chr` option identifies the chromosome (or walk) within the graph for the provided sample.</li>
<li> If `--end` is omitted, the region will extend to the end of the chromosome.</li>
<li> If `--start` and `--end` are omitted, the entire chromosome will be extracted.</li>
<li> The output is saved as a FASTA file. If multiple samples are specified, a multi-FASTA file will be created.</li>
<li> Use `--suffix` to append a prefix to output filenames, helping to avoid overwriting files.</li>
</ul>

    <h2>Example of Usage</h2>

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

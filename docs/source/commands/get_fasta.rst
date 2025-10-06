.. _get_fasta_doc:

gratools get_fasta
==================

.. contents:: Table of Contents
   :depth: 2
   :backlinks: entry

The `get_fasta` command extracts sequences from a GFA graph for a specific genomic region and saves them in FASTA format. The region is defined using the coordinates of a single *query sample*, but the command can extract the corresponding sequences for that sample, a list of other samples, or all samples in the graph.

This command is essentially a convenient wrapper around `extract_subgraph` that is optimized for generating FASTA output directly.

Options
-------

.. click:run::
    from gratools.main import main_command as gratools_cmd
    invoke(gratools_cmd, args=["get_fasta"], color='forced')


Usage Examples
--------------

**1. Extracting a sequence for a specific sample and region**
..............................................................

This example extracts the sequence for the sample `CG14` in the region from 10,000 to 15,000 on its chromosome `CG14_Chr07`.

.. code-block:: bash

    $ gratools get_fasta -g Og_cactus.gfa.gz \
        --sample-query CG14 --chrom-query CG14_Chr07 --start-query 10000 --stop-query 15000
    GLOBAL: Samples progression: ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 1/1
    CG14: End processing         ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
    Saving in Og_cactus_subgraph_CG14-CG14_Chr07-10000-15000.fasta

**2. Extracting sequences for all samples in the graph**
........................................................

This command uses the same region defined by `CG14`'s coordinates but extracts the corresponding sequences for **all** samples in the graph using the ``--all-samples`` flag.

.. code-block:: bash

    $ gratools get_fasta -g Og_cactus.gfa.gz \
        --sample-query CG14 --chrom-query CG14_Chr07 --start-query 10000 --stop-query 15000 \
        --all-samples --threads 8
    GLOBAL: Samples progression: ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 4/4
    Og20: End processing         ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
    Og103: End processing        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
    Og182: End processing        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
    Tog5681: End processing      ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
    Saving in Og_cactus_subgraph_CG14-CG14_Chr07-10000-15000.fasta

**3. Extracting sequences for a list of samples from a file**
...............................................................

Here, we provide a file containing a list of sample names to extract using the ``--samples-list`` option.

.. code-block:: bash

        $ cat list_samples2extract.txt
        Og20
        Og103

        $ gratools get_fasta -g Og_cactus.gfa.gz \
            --sample-query CG14 --chrom-query CG14_Chr07 --start-query 10000 --stop-query 15000 \
            --samples-list list_samples2extract.txt
        GLOBAL: Samples progression: ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 2/2
        Og20: End processing         ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
        Og103: End processing        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
        Saving in Og_cactus_subgraph_CG14-CG14_Chr07-10000-15000.fasta

**4. Handling Fragmented Regions with --merge**
.............................................................

In some cases, the graph representation of a region might be fragmented, leading to multiple, disconnected sequences being extracted for a single sample. The ``--merge`` option can help by merging nearby segments within a specified distance, creating a more contiguous FASTA sequence.

This example extracts sequences for all samples, merging any segments that are within 500 bp of each other.

.. code-block:: bash

    $ gratools get_fasta -g my_fragmented_graph.gfa.gz \
        --sample-query RefSample --chrom-query Chr1 --start-query 50000 --stop-query 100000 \
        --all-samples --merge 500

Illustrated Example
-------------------

.. admonition::  Understanding the Process

   1. **Define a Region on a Reference:** You first specify a region of interest using the coordinate system of a *query sample*. For example, `Chr3:1,000,000-1,200,000` on the reference genome.

   2. **Trace Paths in the Pangenome:** GraTools uses this reference path to identify all the segments (nodes) that make up that region.

   3. **Extract Corresponding Sequences:** It then finds the paths that other samples take through this same set of segments. Because of genetic variation, these paths may differ. For instance, another sample might include an extra segment (an insertion) or skip a segment (a deletion) relative to the reference.

   4. **Generate FASTA:** Finally, the command assembles the sequences of the segments for each sample's path into a single FASTA entry.

The following diagram illustrates this process. The query is defined on the **Reference** path. The command then extracts the corresponding, slightly different paths for **Sample A** (which has an insertion) and **Sample B** (which has a deletion).

.. image:: ../png_files/get_fasta_conceptual_diagram.png
   :width: 800
   :alt: Diagram showing FASTA extraction from a pangenome graph for multiple samples.

.. note::
   This image is a conceptual example showing how different sample paths are traced and extracted based on a single reference coordinate system.
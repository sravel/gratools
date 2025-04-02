.. _extract_sub_graph_doc:

gratools extract_sub_graph
==========================

.. contents:: Table of Contents
   :depth: 2
   :backlinks: entry

Options
-------

.. click:run::
    from gratools.main import main_command as gratools_cmd
    invoke(gratools_cmd, args=["extract_sub_graph"])

Usage Examples
--------------

Extracting a subgraph for a specific region
...........................................

    .. code-block:: bash

        $ gratools extract_sub_graph -g Og_cactus.gfa.gz \
                    --sample CG14 --chr CG14_Chr07 --start 100000 --end 150000 -t 4 --all_samples
        ╭──────────────────────────────────────── Global Tracker ──────────────────────────────────────╮
        │ Overall Progress ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 4/4 samples 0:00:04 0:00:00 │
        ╰──────────────────────────────────────────────────────────────────────────────────────────────╯
        ╭──────────────────────────────────────── Samples Tracker ─────────────────────────────────────────────╮
        │ 'Og103': End processing   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 7/7 steps 0:00:04 0:00:00  │
        │ 'Og182': End processing   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 7/7 steps 0:00:04 0:00:00  │
        │ 'Og20': End processing    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 7/7 steps 0:00:04 0:00:00  │
        │ 'Tog5681': End processing ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 7/7 steps 0:00:04 0:00:00  │
        ╰──────────────────────────────────────────────────────────────────────────────────────────────────────╯

        01-13 14:25 |  INFO     | Generated GFA file Og_cactus_subgraph_CG14-CG14_Chr07-100000-150000.gfa.gz

Extracting a subgraph for a specific region and generate a FASTA file from the subgraph
.......................................................................................

    .. code-block:: bash

        $ gratools extract_sub_graph -g Og_cactus.gfa.gz \
                -sn CG14 -c CG14_Chr07 -s 0 -e 50000 --build_fasta --all_samples
        ╭──────────────────────────────────── Global Tracker ──────────────────────────────────────────╮
        │ Overall Progress ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 4/4 samples 0:00:17 0:00:00 │
        ╰──────────────────────────────────────────────────────────────────────────────────────────────╯
        ╭───────────────────────────────────── Samples Tracker ────────────────────────────────────────────────╮
        │ 'Og103': End processing   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 7/7 steps 0:00:04 0:00:00  │
        │ 'Og182': End processing   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 7/7 steps 0:00:08 0:00:00  │
        │ 'Og20': End processing    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 7/7 steps 0:00:12 0:00:00  │
        │ 'Tog5681': End processing ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 7/7 steps 0:00:17 0:00:00  │
        ╰──────────────────────────────────────────────────────────────────────────────────────────────────────╯

        01-13 14:55 |  INFO     | Generated GFA file Og_cactus_subgraph_CG14-CG14_Chr07-0-50000.gfa.gz
        01-13 14:55 |  INFO     | Generated FASTA file: 'Og_cactus_subgraph_CG14-CG14_Chr07-0-50000.fasta'

    .. admonition::  Warning

        Note that the output fasta file will contains sequences from **all samples** of the subgraph (for a more versatile
        method about fasta extraction, please use the ``get_fasta`` subcommand)

Extracting a subgraph for a list of samples provided in a file
..............................................................

    .. code-block:: bash

        $ cat list_sample2extract.txt
            Og182
            Tog5681

        $ gratools extract_sub_graph -g Og_cactus.gfa.gz \
                -sn CG14 -c CG14_Chr07 -s 0 -e 50000 --samples_list list_sample2extract.txt -t 4
        ╭─────────────────────────── Global Tracker ───────────────────────────────────────────────────╮
        │ Overall Progress ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 2/2 samples 0:00:04 0:00:00 │
        ╰──────────────────────────────────────────────────────────────────────────────────────────────╯
        ╭─────────────────────────── Samples Tracker ─────────────────────────────────────────────────────────╮
        │ 'Og182': End processing   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 7/7 steps 0:00:04 0:00:00 │
        │ 'Tog5681': End processing ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 7/7 steps 0:00:04 0:00:00 │
        ╰─────────────────────────────────────────────────────────────────────────────────────────────────────╯

        01-13 15:12 |  INFO     | Generated GFA file Og_cactus_subgraph_CG14-CG14_Chr07-0-50000.gfa.gz

    .. admonition::  Warning

        Note that the name of the output name will have a similar name for a extract of subgraph without a list of sample,
        it will replace a previous subgraph with the same query region.

Illustrated Example
-------------------

.. admonition::  Understanding the Process

   1. **Linear Reference:**  The ``--sample`` and ``--chr`` options specify the linear reference genome and chromosome.  ``--start`` and ``--end`` define the region of interest.

   2. **Pangenome Graph:** The graph contains nodes (sequences) and edges (connections).  The linear reference guides the traversal of the graph.
        Different samples might have variations in this region. The blue path in the graph represents the linear reference path used for extraction.

      .. graphviz:: ../dot_files/pan_graph_sub_extract_sub_graph_1.dot

   3. **Extracted Subgraph:** ``extract_sub_graph`` follows the paths in the graph corresponding to the specified region, generating a GFA.
        The example below shows the extraction for  `sample=reference`, `chromosome=region`, `start=5`, and `end=16`.

      .. graphviz:: ../dot_files/pan_graph_sub_extract_sub_graph_2.dot


    Note that ``extract_sub_graph`` does not cut the nodes. If the query position is in a middle of a node, the all node is extract.
    This choice was made in order to preserve node ids through gratools manipulations.


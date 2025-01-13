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
                    --sample CG14 --chr CG14_Chr07 --start 100000 --end 150000 -t 4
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
                -sn CG14 -c CG14_Chr07 -s 0 -e 50000 --build_fasta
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


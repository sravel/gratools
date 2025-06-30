Welcome to the Quick Start Guide for Gratools! This comprehensive guide is designed to help you get up and running with Gratools quickly and efficiently. Whether you are a seasoned developer or new to the tool, this guide will walk you through the essential steps to install, configure, and start using Gratools for your projects.

This guide will help you quickly get started with Gratools. Follow the steps below to install, configure, and begin using Gratools efficiently. This quick start guide for Gratools will help you get up and running with Gratools in no time.


Install GraTools
================

To install Gratools, follow these steps:

1. Ensure you have Python 3.10 (or higher) and `Bedtools  <https://bedtools.readthedocs.io>`_ installed on your system.
2. Install Gratools using pip:

   .. code-block:: bash

    python3 -m pip install -U pip setuptools build
    python3 -m pip install gratools # not yet on Pypi

3. Verify the installation by running:

   .. code-block:: bash

    gratools --version


Getting commands list and help
==============================

To get a list of available commands and their descriptions, simply type `gratools` in your terminal. This will display all the commands you can use with Gratools.

.. click:run::
    from gratools.main import main_command as gratools_cmd
    invoke(gratools_cmd)

Using GraTools
==============

This section provides a quick overview of some of the key functionalities of Gratools.
Each subsection includes a brief description and an example command to help you get started.

list_chr
--------

Lists the chromosomes per sample in a GFA file in a short or full format

.. code-block:: bash

    $ gratools list_chr -g Og_cactus.gfa.gz
            5 Samples with 2 to 2 Chromosomes per sample in
                           Og_cactus.gfa.gz
    ┏━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━┓
    ┃ SAMPLES ┃ CHROMOSOMES LIST             ┃ CHROMOSOMES NUMBER ┃
    ┡━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━┩
    │ CG14    │ CG14_Chr08, CG14_Chr07       │ 2                  │
    ├─────────┼──────────────────────────────┼────────────────────┤
    │ Og103   │ Og103_Chr08, Og103_Chr07     │ 2                  │
    ├─────────┼──────────────────────────────┼────────────────────┤
    │ Og182   │ Og182_Chr08, Og182_Chr07     │ 2                  │
    ├─────────┼──────────────────────────────┼────────────────────┤
    │ Og20    │ Og20_Chr08, Og20_Chr07       │ 2                  │
    ├─────────┼──────────────────────────────┼────────────────────┤
    │ Tog5681 │ Tog5681_Chr08, Tog5681_Chr07 │ 2                  │
    └─────────┴──────────────────────────────┴────────────────────┘

* For more details, see :ref:`list_chr_doc` in the documentation.


list_samples
------------

Lists samples available in a GFA file

.. code-block:: bash

    $ gratools list_samples -g Og_cactus.gfa.gz
      List of
    Samples in
    Og_cactus.g
       fa.gz
    ┏━━━━━━━━━┓
    ┃ SAMPLES ┃
    ┡━━━━━━━━━┩
    │ CG14    │
    │ Og20    │
    │ Og103   │
    │ Og182   │
    │ Tog5681 │
    └─────────┘

* For more details, see :ref:`list_samples_doc` in the documentation.

stats
-----

* in a short format

.. code-block:: bash

    $ gratools stats -g Og_cactus.gfa.gz

* For more details, see :ref:`stats_doc` in the documentation.

get_fasta
---------

Extracts a specific sequence region across all individuals in a graph based on coordinates specified on a linear genome within the graph

.. code-block:: bash

    $ gratools get_fasta -g Og_cactus.gfa.gz --sample CG14 --chr CG14_Chr07 --start 10000 --end 15000 --all -t 8
    GLOBAL: Samples progression: ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 4/4
    Og20: End processing         ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
    Og103: End processing        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
    Og182: End processing        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
    Tog5681: End processing      ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
    Saving in Og_cactus_subgraph_CG14-CG14_Chr07-10000-15000.fasta

* For more details, see :ref:`get_fasta_doc` in the documentation.

extract_subgraph
-----------------

Extracts a sub graph from all individuals in a graph based on coordinates specified on a linear genome within the graph

.. code-block:: bash

    $ gratools extract_subgraph -g Og_cactus.gfa.gz \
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

* For more details, see :ref:`extract_subgraph_doc` in the documentation.

core_dispensable_ratio
----------------------

Displays the ratio of core and dispensable segments

.. code-block:: bash

    $ gratools core_dispensable_ratio -g Og_cactus.gfa.gz --input_as_number --shared_samples_min 4 --specific_samples_max 2 -f 50 -t 4
    |  INFO     | Number of samples in GFA: 5, shared_min=4, specific_max=2, filter_len=50
    |  INFO     | Saving segments info to Og_cactus.gfa_shared_by_4_specific_to_2_filtered_50_ratio.csv
                    Category  Count Segments  Total Segments  Percentage
               Shared (core)         1162062         2354995       49.34
             Specific (disp)          891345         2354995       37.85
                    Filtered          210046         2354995        8.92
      Shared (core) Filtered          195840          210046       93.24
    Specific (disp) Filtered            8602          210046        4.10


* For more details, see :ref:`core_dispensable_ratio_doc` in the documentation.

get_segment_by_depth
--------------------

List nodes shared between percentages or numbers of individuals

.. code-block:: bash

        $ gratools get_segment_by_depth -g Og_cactus.gfa.gz --input_as_number -low 0 -up 2
        |  INFO     | Parameters: lower=0; upper=2;filter_len=0
        |  INFO     | Generate CSV file Og_cactus_segment_by_depth_between_0-2_individuals.csv
        |  INFO     | Number of segments found: 891345 between 0 and 2 individuals

* For more details, see :ref:`get_segment_by_depth_doc` in the documentation.

depth_nodes_stat
----------------

Display statistics about the node detph

.. code-block:: bash

        $ gratools depth_nodes_stat -g Og_cactus.gfa.gz -f 50 -t 4

                        Depth node statistics
        ┏━━━━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━┓
        ┃ Segment_depth ┃ Segments ┃ Percentage ┃ Filtered_segments ┃ Filtered_Percentage ┃
        ┡━━━━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━┩
        │ 1             │ 575292   │ 24.43      │       1257        │        0.60         │
        │ 2             │ 316053   │ 13.42      │       7345        │        3.50         │
        │ 3             │ 301588   │ 12.81      │       5604        │        2.67         │
        │ 4             │ 501321   │ 21.29      │       11500       │        5.47         │
        │ 5             │ 660741   │ 28.06      │      184340       │        87.76        │
        └───────────────┴──────────┴────────────┴───────────────────┴─────────────────────┘

* For more details, see :ref:`depth_nodes_stat_doc` in the documentation.

Testing GraTools
================

To test GraTools, a test dataset is available for download.

.. code-block:: bash

    # Go to the directory where you want to download data
    # and download the dataset
    wget http://itrop.ird.fr/GraTools/data-gratools.tar.gz
    # Extract the dataset
    tar -zxvf data-gratools.tar.gz

Once extracted, the following graphs can be used to explore GraTools functionalities.

.. code-block:: bash

    data-gratools/
    ├── Bacteria
    │   └── ecoli_MGC_graph.full.gfa
    ├── Bathyprasinos
    │   └── Bathyprasinos_graph.full.gfa.gz
    ├── Human
    │   └── chr1_renamePaths.gfa.gz
    ├── README
    ├── Rice
    │   ├── inversion_duplications_nipponbare.bed
    │   ├── MGC_RiceGraph_Chr8.gfa.gz
    │   ├── NewRiceGraph_MGC.gfa.gz
    │   └── Og_cactus.gfa.gz
    └── SimulatedGraph
        └── SimulatedGraphWSV.gfa

    5 directories, 9 files


+----------------------------------+--------------------+----------------------+----------------------+----------------------+
| GFA filename                     | Model              | #samples             | #chromosomes         | #ref                 |
+==================================+====================+======================+======================+======================+
| ecoli_MGC_graph.full.gfa         | Bacteria           | 13                   | 1/sample             | ?                    |
+----------------------------------+--------------------+----------------------+----------------------+----------------------+
| Bathyprasinos_graph.full.gfa.gz  | Bathyprasinos      | ?                    | ?                    | ?                    |
+----------------------------------+--------------------+----------------------+----------------------+----------------------+
| chr1_renamePaths.gfa.gz          | Human              | ?                    | ?                    | ?                    |
+----------------------------------+--------------------+----------------------+----------------------+----------------------+
| NewRiceGraph_MGC.gfa.gz          | Asian Rice         | 13                   | min 12/sample        | ?                    |
+----------------------------------+--------------------+----------------------+----------------------+----------------------+
| MGC_RiceGraph_Chr8.gfa.gz        | Asian Rice         | 13                   |  1/sample            | ?                    |
+----------------------------------+--------------------+----------------------+----------------------+----------------------+
| Og_cactus.gfa.gz                 | African Rice       | 5                    | min 12/sample        | ?                    |
+----------------------------------+--------------------+----------------------+----------------------+----------------------+
| SimulatedGraphWSV.gfa            | Data Simulation    | 3                    | 1/sample             | ?                    |
+----------------------------------+--------------------+----------------------+----------------------+----------------------+


Troubleshooting
===============

Solutions to common issues users might encounter.
If you encounter issues while using GraTools, here are some tips:

- **Installation problems**: Make sure all dependencies are installed by running:

- **Runtime errors**: Check the error log file (`error.log`) in your working directory for detailed information.

Further Assistance
==================

* For more help, refer to the [official documentation](https://..;) or contact support at `...`.


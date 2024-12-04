==================
Quick Start Guide
==================

This guide will help you quickly get started with Gratools. Follow the steps below to install, configure, and begin using Gratools efficiently.

.. contents:: Table of Contents
   :local:
   :depth: 2


Install GraTools
==================

To install Gratools, follow these steps:

1. Ensure you have Python 3.8 (or higher) and `Bedtools  <https://bedtools.readthedocs.io>`_ installed on your system.
2. Install Gratools using pip:

   .. code-block:: bash

      python3 -m pip install -U pip setuptools build
        python3 -m pip install GraTools # not yet on Pypi

3. Verify the installation by running:

   .. code-block:: bash

      gratools --version


Getting commands list and help
==================

Just type `gratools`

.. code-block:: bash

    Usage: gratools [OPTIONS] COMMAND [ARGS]...

      A tool for analyzing and manipulating pangenome graphs

    Options:
      -v, --version  Show the version and exit.
      -h, --help     Show this message and exit.

    Commands:
      extract_sub_graph             Extract sub GFA files
      get_fasta                     Extracts a specific sequence region (fasta
                                    format)
      segments_info                 Shared and specific nodes
      shell_completion              Generate shell completion scripts.
      show_chr                      Lists chromosomes (and samples) in a GFA file
      show_samples                  Lists samples available in a GFA file
      specific_and_shared_segments  Shared and specific nodes


Using GraTools
==================

show_chr
------------------

Lists the chromosomes per sample in a GFA file

* in a short format

.. code-block:: bash

    $ gratools show_chr -g Og_cactus.gfa.gz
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

* with detailed information, including chromosome start and end positions

.. code-block:: bash

    $ gratools show_chr -g Og_cactus.gfa.gz --full
     5 Samples with 2 to 2 Chromosomes per sample in Og_cactus.gfa.gz
    ┏━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━┓
    ┃ SAMPLES ┃ CHROMOSOMES (can be fragmented) ┃ START    ┃ END      ┃
    ┡━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━┩
    │ CG14    │ CG14_Chr07                      │ 0        │ 26599614 │
    │         │ CG14_Chr08                      │ 0        │ 25472747 │
    ├─────────┼─────────────────────────────────┼──────────┼──────────┤
    │ Og103   │ Og103_Chr07                     │ 23875    │ 12687580 │
    │         │ Og103_Chr07                     │ 12866628 │ 13747795 │
    │         │ Og103_Chr07                     │ 13903795 │ 27060440 │
    │         │ Og103_Chr08                     │ 30268    │ 25689516 │
    ├─────────┼─────────────────────────────────┼──────────┼──────────┤
    │ Og182   │ Og182_Chr07                     │ 16376    │ 26829393 │
    │         │ Og182_Chr08                     │ 11495    │ 25639462 │
    ├─────────┼─────────────────────────────────┼──────────┼──────────┤
    │ Og20    │ Og20_Chr07                      │ 13644    │ 1772164  │
    │         │ Og20_Chr07                      │ 1890766  │ 13326301 │
    │         │ Og20_Chr07                      │ 13432358 │ 26556933 │
    │         │ Og20_Chr08                      │ 33688    │ 25577180 │
    ├─────────┼─────────────────────────────────┼──────────┼──────────┤
    │ Tog5681 │ Tog5681_Chr07                   │ 22457    │ 9322325  │
    │         │ Tog5681_Chr07                   │ 9748285  │ 9764302  │
    │         │ Tog5681_Chr07                   │ 9907780  │ 9939241  │
    │         │ Tog5681_Chr07                   │ 10023782 │ 13034997 │
    │         │ Tog5681_Chr07                   │ 13211081 │ 14101598 │
    │         │ Tog5681_Chr07                   │ 14241787 │ 25016640 │
    │         │ Tog5681_Chr07                   │ 25052306 │ 25203063 │
    │         │ Tog5681_Chr07                   │ 25411687 │ 25413700 │
    │         │ Tog5681_Chr07                   │ 25481734 │ 27557055 │
    │         │ Tog5681_Chr08                   │ 9084     │ 16374127 │
    │         │ Tog5681_Chr08                   │ 16391988 │ 25643255 │
    └─────────┴─────────────────────────────────┴──────────┴──────────┘

* save in a tabular file

.. code-block:: bash

    $ gratools show_chr -g Og_cactus.gfa.gz --full --save

show_samples
------------------

Lists samples available in a GFA file

.. code-block:: bash

    $ gratools show_samples -g Og_cactus.gfa.gz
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


Troubleshooting
==================

If you encounter issues while using Gratools, here are some tips:

- **Installation problems**: Make sure all dependencies are installed by running:



- **Runtime errors**: Check the error log file (`error.log`) in your working directory for detailed information.

Further Assistance
==================

For more help, refer to the [official documentation](https://..;) or contact support at `...`.


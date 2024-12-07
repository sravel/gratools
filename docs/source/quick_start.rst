This guide will help you quickly get started with Gratools. Follow the steps below to install, configure, and begin using Gratools efficiently. his quick start guide for Gratools will help you get up and running with Gratools in no time.

Install GraTools
================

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
==============================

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
==============

**show_chr**

Lists the chromosomes per sample in a GFA file in a short or full format

.. code-block:: bash

    $ gratools show_chr -g Og_cactus.gfa.gz
            2 Samples with 2 to 2 Chromosomes per sample in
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

*For more details, see :ref:`show_chr_doc` in the documentation.*


**show_samples**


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
*For more details, see :ref:`show_samples_doc` in the documentation.*

**get_fasta**

Extracts a specific sequence region across all individuals in a graph based on coordinates specified on a linear genome within the graph

.. code-block:: bash

  $ gratools get_fasta -g data-GraTools-v0/Rice/Og_cactus.gfa.gz --sample CG14 --chr CG14_Chr07 --start 10000 --end 15000
  $ gratools get_fasta -g Og_cactus.gfa.gz --sample CG14 --chr CG14_Chr07 --start 10000 --end 15000
  GLOBAL: Samples progression: ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 4/4
  Og20: End processing         ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
  Og103: End processing        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
  Og182: End processing        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
  Tog5681: End processing      ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100% 5/5
  Saving in Og_cactus_subgraph_CG14-CG14_Chr07-10000-15000.fasta

*For more details, see :ref:`get_fasta_doc` in the documentation.*


Troubleshooting
===============

Solutions to common issues users might encounter.
If you encounter issues while using Gratools, here are some tips:

- **Installation problems**: Make sure all dependencies are installed by running:

- **Runtime errors**: Check the error log file (`error.log`) in your working directory for detailed information.

Further Assistance
==================

For more help, refer to the [official documentation](https://..;) or contact support at `...`.


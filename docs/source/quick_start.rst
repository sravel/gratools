Quick Start Guide
=================

This guide will help you quickly get started with Gratools. Follow the steps below to install, configure, and begin using Gratools efficiently.

.. contents:: Table of Contents
   :local:
   :depth: 2


Install GraTools
-----------

To install Gratools, follow these steps:

1. Ensure you have Python 3.8 (or higher) and `Bedtools  <https://bedtools.readthedocs.io>`_ installed on your system.
2. Install Gratools using pip:

   .. code-block:: bash

      python3 -m pip install -U pip setuptools build
        python3 -m pip install GraTools # not yet on Pypi

3. Verify the installation by running:

   .. code-block:: bash

      gratools --version

GraTools Syntax
-----------

Once installed, you can start using Gratools right away according to the example:

.. code-block:: bash

    gratools [command] [options]

For example, to list the chromosomes per sample in a GFA file

.. code-block:: bash

    gratools show_chr --gfa graph.gfa --full


Getting GraTools help and list of commands
-----------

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

Getting GraTools Version
-----------

Just type `gratools --version`

.. code-block:: bash

    gratools, version 1.0.0



Configuration
-------------

Gratools can be customized to fit your needs. Here are some common configurations:

- **Changing the output directory**: Use the `--output` flag to specify a custom path.
- **Setting default parameters**: Edit the `gratools_config.json` file in your home directory.

Troubleshooting
---------------

If you encounter issues while using Gratools, here are some tips:

- **Installation problems**: Make sure all dependencies are installed by running:

   .. code-block:: bash

      pip install -r requirements.txt

- **Runtime errors**: Check the error log file (`error.log`) in your working directory for detailed information.

Further Assistance
------------------

For more help, refer to the [official documentation](https://yourdocumentationlink.com) or contact support at `support@gratools.org`.


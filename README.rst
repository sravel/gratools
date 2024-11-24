.. image:: ./docs/source/_static/GraTools_logo.png
   :target: https://gratools.readthedocs.io/en/latest/
   :align: center
   :alt: GraTools Logo

|PyPI version fury.io| |PyPI license|

|PyPI pyversions| |Downloads|

.. contents:: Table of Contents
    :depth: 2

About GraTools
=================

**Homepage:** `https://gratools.readthedocs.io/en/latest/ <https://gratools.readthedocs.io/en/latest/>`_

Gratools is a powerful tool for analyzing and handling pangenome graphs quickly, whatever the model 'and therefor the size and the complexity of the GFA file). It allows users to extract sequences or subgraphs, convert graphs into FASTA sequences, and identify shared and specific nodes across samples. With multi-threading support and flexible logging capabilities, Gratools is an efficient solution for pangenome graph analysis. Key commands include:

    * *extract_sub_graph* for filtering regions,
    * *get_fasta* for converting graphs into FASTA format,
    * and *segments_info* for identifying common and specific nodes across samples.

Additionally, it provides essential statistics for chromosomes and samples data, and allows faster processing through multi-threading.

Gratools is mandatory for managing and analyzing pangenome graphs, supporting both the visualization of pangenomic data and the analysis of its embedded genetic variation.

Installation
============

Prerequisite
-----------------------------
* python v?
* `Bedtools <https://bedtools.readthedocs.io>`_


Install GraTools PyPI package
-----------------------------

Simply install the GraTools python package through *pip*:

.. code-block:: bash

    python3 -m pip install -U pip setuptools build
    python3 -m pip install GraTools # not yet on Pypi

Install GraTools DEV version
----------------------------

* Static Version

If you want to test some future feature, you can install the *dev* version with the following commands:

.. code-block:: bash

    python3 -m pip install -U pip setuptools build
    python3 -m pip install gratools@git+https://forge.ird.fr/diade/gratools.git@main

Or, alternatively, you can directly clone this git repository:

* Modifiable version

.. code-block:: bash

    git clone https://forge.ird.fr/diade/gratools.git
    cd gratools
    python3 -m pip install -U pip setuptools build
    python3 -m pip install -e .

Usage of Gratools
=================

Commands available
------------------

.. code-block:: bash

    Usage: gratools [OPTIONS] COMMAND [ARGS]...

    Options:
      -v, --version                   Show the version and exit.
      -t, --threads INTEGER           Number of threads  [default: 1]
      -vv, --verbosity [DEBUG|INFO|WARNING|ERROR|CRITICAL]
                                      Set the logging verbosity level.  [default: DEBUG]
      -l, --log-path DIRECTORY        Path to the log files.  [default: .]
      -h, --help                      Show this message and exit.

    Commands:
      extract_sub_graph             Extract sub GFA files based on genomic positions on an embedded sample
      get_fasta                     Extract fasta from graph files (recover the individual sequences)
      segments_info                 Provide stats on the level of sharing/non-sharing of nodes
      show_chr                      Show sample names and chromosomes on GFA files
      show_samples                  Show sample names on GFA files
      specific_and_shared_segments  Shared and specific nodes

If you want to test a GFA file
-------------

.. code-block:: bash

    wget http://itrop.ird.fr/GraTools/data-gratools.tar.gz
    tar -zxvf data-gratools.tar.gz


.. image:: ./docs/source/_static/tree_data_test.png

+---------------------------+--------------------+----------------------+----------------------+----------------------+
| GFA filename              | Model              | #samples             | #chromosomes         | #ref                 |
+===========================+====================+======================+======================+======================+
| ecoli_MGC_graph.full.gfa  | Bacteria           | 13                   | 1/sample             | ?                    |
+---------------------------+--------------------+----------------------+----------------------+----------------------+
| chr1_renamePaths.gfa.gz   | Human              | ?                    | ?                    | ?                    |
+---------------------------+--------------------+----------------------+----------------------+----------------------+
| NewRiceGraph_MGC.gfa.gz   | Asian Rice         | 13 ()                | min 12/sample        | ?                    |
+---------------------------+--------------------+----------------------+----------------------+----------------------+
| MGC_RiceGraph_Chr8.gfa.gz | Asian Rice         | 13                   |  1/sample            | ?                    |
+---------------------------+--------------------+----------------------+----------------------+----------------------+
| Og_cactus.gfa.gz          | African Rice       | 5                    | min 12/sample        | ?                    |
+---------------------------+--------------------+----------------------+----------------------+----------------------+


Citation
========

https://forge.ird.fr/diade/gratools

Maintainer
==========

* Sébastien RAVEL (PHIM, CIRAD), sebastien.ravel@cirad.fr
* Christine TRANCHANT (DIADE, IRD), christine.tranchant@ird.fr

Authors
=======

* Sébastien RAVEL (PHIM, CIRAD)
* Camille CARRETTE (DIADE, IRD/SYNGENTA)
* Nina MARTHE (DIADE, IRD)
* Mohamed MOURDAS (DIADE, IRD)
* François SABOT (DIADE, IRD)
* Christine TRANCHANT (DIADE, IRD)

Thanks
======

Thanks to Cécile Triay for this beautiful logo. Thanks to the  `i-trop plateform <https://bioinfo.ird.fr>`_, especially Ndomassi Tando, for the support.

License
=======

Licencied under GLPLv3.

Intellectual property belongs to `IRD <https://www.ird.fr>`_ , `CIRAD <https://www.cirad.fr/>`_ and previously cited authors.


.. |PyPI pyversions| image:: https://img.shields.io/pypi/pyversions/gratools.svg
   :target: https://pypi.python.org/pypi/gratools/


.. |readthedocs| image:: https://pbs.twimg.com/media/E5oBxcRXoAEBSp1.png
   :target: https://gratools.readthedocs.io/en/latest
   :width: 400px

.. |Downloads| image:: https://img.shields.io/pypi/dm/gratools?color=orange&logo=gratools-pypi
   :target: https://pypi.org/project/gratools
   :alt: PyPi downloads

.. |PyPI version fury.io| image:: https://badge.fury.io/py/gratools.svg
   :target: https://pypi.python.org/pypi/gratools/

.. |PyPI license| image:: https://img.shields.io/pypi/l/gratools.svg
   :target: https://pypi.python.org/pypi/gratools/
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

Gratools is a powerful tool for scientists working with pangenome graphs, specifically designed to handle GFA files. It allows users to extract subgraphs, convert graphs into FASTA sequences, and analyze shared and specific nodes across samples. With multi-threading support and flexible logging capabilities, Gratools is an efficient solution for pangenome graph analysis. Key commands include extract_sub_graph for filtering regions, get_fasta for converting graphs into FASTA format, and segments_info for identifying common and specific nodes across samples. Additionally, it provides essential statistics for chromosome and sample data and facilitates faster processing with multi-threading. Gratools is indispensable for managing and analyzing pangenome graphs, supporting both the visualization of pangenomic data and the analysis of genetic variation.

Installation
============

Install GraTools PyPI package
-----------------------------

First, install the GraTools python package with pip.

.. code-block:: bash
    python3 -m pip install -U pip setuptools build
    python3 -m pip install GraTools # not yet on Pypi

Install GraTools DEV version
----------------------------

If you want to test some future feature, you can install dev version with command line:

.. code-block:: bash

    python3 -m pip install -U pip setuptools build
    python3 -m pip install gratools@git+https://forge.ird.fr/diade/gratools.git@main

Install GraTools for developer version
--------------------------------------

* Clone the git repository


.. code-block:: bash

   git clone https://forge.ird.fr/diade/gratools.git
    cd PATH_2_GRATOOLS_DIRECTORY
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
      extract_sub_graph             Extract sub GFA files
      get_fasta                     Extract fasta from graph files
      segments_info                 Shared and specific nodes
      show_chr                      Show sample names and chromosomes on GFA files
      show_samples                  Show sample names on GFA files
      specific_and_shared_segments  Shared and specific nodes

Data test GFA
-------------

.. code-block:: bash

    wget http://itrop.ird.fr/GraTools/data-gratools.tar.gz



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
* Camille CARRETTE (DIADE/SYNGENTA, IRD)
* Nina MARTHE (DIADE, IRD)
* Mohamed MOURDAS (DIADE, IRD)
* François SABOT (DIADE, IRD)
* Christine TRANCHANT (DIADE, IRD)

Thanks
======

Thanks to Cécile Triay for this beautiful logo. Thank to i-trop plateform, specially Ndomassi Tando for the support.

License
=======

Licencied under GLPLv3.

Intellectual property belongs to `IRD <https://www.ird.fr>`_ , `CIRAD <https://www.cirad.fr/>`_ and authors.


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
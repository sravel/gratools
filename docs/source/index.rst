.. GraTools documentation master file, created by
   sphinx-quickstart on Fri Aug  2 13:48:06 2024.
   You can adapt this file completely to your liking, but it should at least
   contain the root `toctree` directive.

GraTools: a powerful tool for analyzing pangenome graphs
========================================================

.. image:: ./_static/GraTools_logo.png
   :target: ./_static/GraTools_logo.png
   :alt: GraTools Logo

What's GraTools ?
-----------------

GraTools offered  **a set of commands for analyzing and handling pangenome graphs quickly, whatever the model' and therefore the size
and the complexity of the GFA file.**

For example, GraTools allows to extract sequences or subgraphs, convert graphs into FASTA sequences, and identify shared and specific nodes across samples.
It also provides essential statistics for chromosomes and samples data.
With multi-threading support and flexible logging capabilities, Gratools is an efficient solution for pangenome graph analysis.

Gratools is developed at IRD and CIRAD within the PANEEC/DIADE and PHIM teams.


Getting Started with Gratools
-----------------------------

This quick start guide for Gratools will help you get up and running with Gratools in no time. It covers the following topics:

1. **Installation**: Step-by-step instructions to install Gratools on your system.
2. **Basic Usage**: Learn the core functionalities and run your first analysis with Gratools.
3. **Troubleshooting**: Solutions to common issues users might encounter.

Click the following link to dive into the details:  :doc:`quick_start`

.. toctree::
   :caption: Quick Start Guide
   :name: Quick Start Guide
   :maxdepth: 1

   quick_start.rst


How to use GraTools commands ?
------------------------------

Gratools is composed of multiple commands that can be invoked according the following syntax:

.. code-block:: bash

   gratools [command] [options]

For example, to list the chromosomes per sample in a GFA file

.. code-block:: bash

   gratools show_chr --gfa graph.gfa --full


.. toctree::
   :caption: GraTools Usage
   :name: GraTools Usage
   :maxdepth: 2

   commands/gratools_all
   commands/show_samples
   commands/show_chr
   commands/extract_sub_graph
   commands/get_fasta
   commands/segments_info
   commands/specific_and_shared_segments
   commands/shell_completion


.. toctree::
   :caption: Gratools for developers
   :name: Gratools for developers
   :maxdepth: 1

   module.rst


Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`



License
=======

GraTools is freely avalaible under a GLPL license (Version 3).

Intellectual property belongs to `IRD <https://www.ird.fr>`_ , `CIRAD <https://www.cirad.fr/>`_ and previously cited authors.

Authors
=======

* Sébastien RAVEL (PHIM, CIRAD)
* Camille CARRETTE (DIADE, IRD/SYNGENTA)
* Nina MARTHE (DIADE, IRD)
* Mohamed MOURDAS (DIADE, IRD)
* François SABOT (DIADE, IRD)
* Christine TRANCHANT (DIADE, IRD)

Acknowledgments
===============

Thanks to Cécile Triay for the logo. Thanks to the  `i-trop plateform <https://bioinfo.ird.fr>`_, especially Ndomassi Tando, for the support.


Mailing list
============

If you have questions, requests, or bugs to report, please email to the gratools mailing list
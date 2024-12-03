.. GraTools documentation master file, created by
   sphinx-quickstart on Fri Aug  2 13:48:06 2024.
   You can adapt this file completely to your liking, but it should at least
   contain the root `toctree` directive.

Welcome to GraTools's documentation!
====================================

.. image:: ./_static/GraTools_logo.png
   :target: ./_static/GraTools_logo.png
   :alt: GraTools Logo

About this package
------------------

GraTools is a powerful tool for analyzing and handling pangenome graphs quickly, whatever the model 'and therefor the size and the complexity of the GFA file). It allows users to extract sequences or subgraphs, convert graphs into FASTA sequences, and identify shared and specific nodes across samples. With multi-threading support and flexible logging capabilities, Gratools is an efficient solution for pangenome graph analysis. Key commands include:

    * *extract_sub_graph* for filtering regions,
    * *get_fasta* for converting graphs into FASTA format,
    * and *segments_info* for identifying common and specific nodes across samples.

Additionally, it provides essential statistics for chromosomes and samples data, and allows faster processing through multi-threading.

GraTools is mandatory for managing and analyzing pangenome graphs, supporting both the visualization of pangenomic data and the analysis of its embedded genetic variation.


How to use GraTools commands ?
------------------

Gratools is composed of multiple commands that can be invoked according the following syntax :

.. code-block:: bash
gratools [command] [options]

For example, to list the chromosomes per sample in a GFA file
.. code-block:: bash
gratools show_chr --gfa graph.gfa --full


.. toctree::
   :caption: GraTools Usage
   :name: GraTools
   :maxdepth: 2

   click.rst


.. toctree::
   :caption: Module
   :name: module
   :maxdepth: 2

   module.rst


Indices and tables
==================

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`

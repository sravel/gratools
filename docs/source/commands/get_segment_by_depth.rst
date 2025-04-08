.. _get_segment_by_depth_doc:

gratools get_segment_by_depth
=============================

.. contents:: Table of Contents
   :depth: 2
   :backlinks: entry

Options
-------

.. click:run::
    from gratools.main import main_command as gratools_cmd
    invoke(gratools_cmd, args=["get_segment_by_depth"], color='forced')

Usage Examples
--------------

List nodes shared between percentages or numbers of individuals
......................................................

.. code-block:: bash

        $ gratools get_segment_by_depth -g Og_cactus.gfa.gz --input_as_number -low 0 -up 2
        02-13 15:22 |  INFO     | Parameters: lower=0; upper=2;filter_len=0
        02-13 15:23 |  INFO     | Generate CSV file Og_cactus_segment_by_depth_between_0-2_individuals.csv
        02-13 15:23 |  INFO     | Number of segments found: 891345 between 0 and 2 individuals

Illustrated Example
-------------------

.. admonition::  Understanding the Process

   1. **Linear Reference:**  The ``--sample`` and ``--chr`` options specify the linear reference genome and chromosome.  ``--start`` and ``--end`` define the region of interest.

      .. graphviz:: ../dot_files/sequences.dot

   2. **Get the segments in core genome:** The following command ``get_segment_by_depth --input_as_number –min 4 –max 6`` 

      .. image:: ../png_files/get_segment_diagram_1.png.png
        :width: 500
        :alt: Core_dispensable_ratio command example

   3. **Get the segments in dispensable genome:** ``get_fasta`` follows the paths in the graph corresponding to the specified region, generating a FASTA sequence for each selected sample.  The example below shows the extraction for  `sample=reference`, `chromosome=region`, `start=4`, and `end=18`.

      .. image:: ../png_files/get_segment_diagram_2.png.png
        :width: 500
        :alt: Core_dispensable_ratio command example


   The following diagram illustrates how the linear reference guides sequence extraction from the pangenome graph:

      .. graphviz:: ../dot_files/sub_sequences.dot
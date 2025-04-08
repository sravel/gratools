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
...............................................................

.. code-block:: bash

        $ gratools get_segment_by_depth -g Og_cactus.gfa.gz --input_as_number -low 0 -up 2
        02-13 15:22 |  INFO     | Parameters: lower=0; upper=2;filter_len=0
        02-13 15:23 |  INFO     | Generate CSV file Og_cactus_segment_by_depth_between_0-2_individuals.csv
        02-13 15:23 |  INFO     | Number of segments found: 891345 between 0 and 2 individuals

Illustrated Example
-------------------

.. admonition::  Understanding the Process

   1. **Input mode :** The user can specify the number or percentage to indicate the amount of individuals. With ``--input_as_percentage``, the user can specify -min 0 and -max 20, then the nodes that are in 20% or less individuals of the graph will be extract as a list. With ``--input_as_number`` the user specifies the exact low and up number of individuals that nodes are shared in will be extract.

   2. **Get the segments in core genome:** The following command ``get_segment_by_depth --input_as_number –low 4 –up 6`` will extract nodes that are shared between 4 and 6 individuals in the graph.

      .. image:: ../png_files/get_segment_diagram_2.png
        :width: 500
        :alt: get_segment command example 1

   3. **Get the segments in dispensable genome:** The following command ``get_segment_by_depth --input_as_number –low 0 –up 2`` will extract nodes that are shared between 0 and 2 individuals in the graph.

      .. image:: ../png_files/get_segment_diagram_1.png
        :width: 500
        :alt: get_segment command example 2

   4. **Length filter :** The ``--filter_len`` (``-f``) applies a filter to nodes that are below the value specified by the user in integer format.
.. _core_dispensable_ratio_doc:

gratools core_dispensable_ratio
===============================

.. contents:: Table of Contents
   :depth: 2
   :backlinks: entry

Options
-------

.. click:run::
    from gratools.main import main_command as gratools_cmd
    invoke(gratools_cmd, args=["core_dispensable_ratio"], color='forced')


Usage Examples
--------------

Displays the ratio of core and dispensable segments
......................................................

.. code-block:: bash

    $ gratools core_dispensable_ratio -g Og_cactus.gfa.gz --input_as_number --shared_samples_min 4 --specific_samples_max 2 -f 50 -t 4
    02-14 15:39 |  INFO     | Number of samples in GFA: 5, shared_min=4, specific_max=2, filter_len=50
    02-14 15:39 |  INFO     | Saving segments info to Og_cactus.gfa_shared_by_4_specific_to_2_filtered_50_ratio.csv
                    Category  Count Segments  Total Segments  Percentage
               Shared (core)         1162062         2354995       49.34
             Specific (disp)          891345         2354995       37.85
                    Filtered          210046         2354995        8.92
      Shared (core) Filtered          195840          210046       93.24
    Specific (disp) Filtered            8602          210046        4.10

Illustrated Example
-------------------

.. admonition::  Understanding the Process

   1. **The shared min and specific max options**  The ``--shared_samples_min`` and ``--specific_samples_max`` options specify the amount of individual that the user consider to be the core and dispensable genome.

      .. image:: ../png_files/core_dispensable_ratio_test_2.png
        :width: 300
        :alt: Une belle image

   2. **Pangenome Graph:** The graph contains nodes (sequences) and edges (connections).  The linear reference guides the traversal of the graph. Different samples might have variations in this region. The blue path in the graph represents the linear reference path used for extraction.

      .. image:: ../png_files/core_dispensable_ratio_test.png
        :width: 300
        :alt: Une belle image

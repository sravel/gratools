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

   1. **The shared min and specific max options :**  The ``--shared_samples_min`` (``-sh``) and ``--specific_samples_max`` (``-sp``) options specify the number of individuals that the user considers to be the core and dispensable genome.

   2. **Input mode :** The user can specify the number or percentage to indicate the amount of individuals. With ``--input_as_percentage``, the user can specify -sh 10 and -sp 90, then the nodes that are in 90% or more individuals of the graphs will be considered in the core genome and those in 10% or less will be in the dispensable genome. With ``--input_as_number`` the user specifies the exact number to consider as the number of individuals that are core and dispensable in the graph.

   3. **Example :** For the command ``Gratools Core_dispensable_ratio --input_in_number --specific_samples_max 2 --shared_samples_min 4``, the minimum number of individuals that the user considers to be the core genome is 4 and the maximum number of individuals that the user considers to be the dispensable genome is 2.

      .. image:: ../png_files/core_dispensable_ratio_diagram.png
        :width: 500
        :alt: Core_dispensable_ratio command example

   4. **Length filter :** The ``--filter_len`` (``-f``) applies a filter to nodes that are below the value specified by the user in integer format.

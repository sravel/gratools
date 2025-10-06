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

**1. Using Absolute Numbers for Thresholds**
..............................................

The following example calculates the ratio for a GFA containing 5 samples. Segments are considered "core" if they are shared by at least 4 samples (``--shared-min 4``) and "dispensable" if they are present in 2 or fewer samples (``--specific-max 2``). A length filter is also applied to only consider segments of 50 bp or longer (``--filter-len 50``).

.. code-block:: bash

    $ gratools core_dispensable_ratio -g Og_cactus.gfa.gz --input-as-number \
        --shared-min 4 --specific-max 2 --filter-len 50 --threads 4

    ─────────────────────────────────────────── Summary ──────────────────────────────────────
    Total segments in GFA: 2,354,995
    Total segments analyzed: 2,354,995
    Total segments passing length filter (≥ 50bp): 210,046 (8.92%)

                             Core vs. Dispensable Segments — Og_cactus
    ╭────────────────────────────────────────────────────┬───────────┬───────────┬────────────╮
    │ Category                                           │     Count │     Total │ Percentage │
    ├────────────────────────────────────────────────────┼───────────┼───────────┼────────────┤
    │ Shared (Core) - Raw                                │ 1,162,062 │ 2,354,995 │     49.34% │
    │ Specific (Dispensable) - Raw                       │   891,345 │ 2,354,995 │     37.85% │
    │ Shared (Core) - Filtered (Length >= 50bp)          │   195,840 │   210,046 │     93.24% │
    │ Specific (Dispensable) - Filtered (Length >= 50bp) │     8,602 │   210,046 │      4.10% │
    │ Segments Filtered Out by Length                    │ 2,144,949 │ 2,354,995 │     91.08% │
    ╰────────────────────────────────────────────────────┴───────────┴───────────┴────────────╯

**2. Using Percentages for Thresholds**
........................................

This example demonstrates how to use percentages to define core and dispensable segments. In a GFA with many samples, this is often more convenient. We define "core" as segments present in at least 95% of samples and "dispensable" as those in 5% or fewer.

.. code-block:: bash

    $ gratools core_dispensable_ratio -g my_large_pangenome.gfa.gz --input-as-percentage \
        --shared-min 95 --specific-max 5 --threads 8

.. note::
    GraTools will automatically calculate the absolute number of samples corresponding to these percentages based on the total number of samples found in the GFA.

.. admonition:: Understanding the Output Table

    -   **Shared (Core) - Raw:** The number of core segments as a percentage of **all segments** in the GFA.
    -   **Specific (Dispensable) - Raw:** The number of dispensable segments as a percentage of **all segments** in the GFA.
    -   **Shared (Core) - Filtered:** The number of core segments that also meet the length filter, as a percentage of **only the filtered segments**. This shows the composition of the longer segments.
    -   **Specific (Dispensable) - Filtered:** The number of dispensable segments that meet the length filter, as a percentage of **only the filtered segments**.
    -   **Segments Filtered Out by Length:** The total number and percentage of segments that were excluded from the "Filtered" analysis because they were shorter than the ``--filter-len`` value.

Visualizing the Results
-----------------------

The output table provides a detailed breakdown of the core and dispensable segments. To better visualize these ratios, you can create pie charts from the output percentages.

For example, using the results from the first example, you could generate two pie charts:

1.  **Composition of the entire pangenome (Raw):** This chart would show the proportion of core, dispensable, and intermediate segments across all segments in the GFA.
2.  **Composition of long segments (Filtered):** This chart would show the same proportions, but only for the segments that passed the length filter.

.. image:: ../png_files/core_dispensable_ratio_pie_charts.png
   :width: 800
   :alt: Example pie charts for core/dispensable ratio

.. note::
   This image is a conceptual example. You would generate similar charts using the output from your own data with a plotting tool like Python's Matplotlib or R's ggplot2.

Illustrated Example
-------------------

.. admonition::  Understanding the Process

    1. **The `shared-min` and `specific-max` options:** The ``--shared-min`` (``-sm``) and ``--specific-max`` (``-spm``) options specify the number of samples a segment must be found in to be considered part of the "core" or "dispensable" genome, respectively.

    2. **Input mode:** The user must specify whether the thresholds are absolute numbers or percentages.

      - With ``--input-as-percentage``, the user can specify ``--shared-min 90%`` and ``--specific-max 10%``. Segments present in 90% or more of the samples will be considered "core," and those in 10% or less will be considered "dispensable."

      - With ``--input-as-number``, the user specifies the exact number of samples.

    3. **Example:** For the command ``gratools core_dispensable_ratio --input-as-number --specific-max 2 --shared-min 4``, the minimum number of samples for a segment to be "core" is 4, and the maximum number of samples for it to be "dispensable" is 2.

      .. image:: ../png_files/core_dispensable_ratio_diagram.png
        :width: 500
        :alt: Core_dispensable_ratio command example

    4. **Length filter:** The ``--filter-len`` (``-fl``) option applies a filter to exclude segments shorter than the specified value from the "filtered" analysis.

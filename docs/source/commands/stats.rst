.. _stats_doc:

gratools stats
===============

.. contents:: Table of Contents
   :depth: 2
   :backlinks: entry

Options
-------

.. click:run::
    from gratools.main import main_command as gratools_cmd
    invoke(gratools_cmd, args=["stats"], color='forced')


Usage Examples
--------------

* in a short format

.. code-block:: bash

    $ gratools stats -g Og_cactus.gfa.gz


Stats explained
---------------

Graph Stats
...........


.. list-table:: Graph Stats
   :header-rows: 1
   :widths: 30 70

   * - Metric
     - Description
   * - Walks Count
     - Total number of walks parsed from the graph file.
   * - Samples Count
     - Number of distinct samples, computed from the walk lines.
   * - Segments Count
     - Total number of segments in the graph.
   * - Links Count
     - Total number of links connecting the segments.
   * - Segments/Links Ratio
     - Ratio of segments to links, indicating graph connectivity (Segments Count / Links Count).
   * - Graph Size [bp]
     - Total length of all nodes (sum of segment lengths).
   * - Input Genomes Size [bp]
     - Combined length of all paths represented in the graph.
   * - Compress Ratio
     - Ratio of input genomes size to graph size, showing the level of compression.
   * - Graph Density
     - Edge density calculated as: (2 × Links Count) / (Segments Count × (Segments Count − 1)).

Segment Stats
.............

.. list-table:: Segment Stats
   :header-rows: 1
   :widths: 30 70

   * - Metric
     - Description
   * - Average Segment Length [bp]
     - Mean segment length calculated as (Graph Size / Segments Count).
   * - Median Segment Length
     - Median segment length computed on all segment lengths.
   * - Top 5% Avg Segment Length
     - Average length of the top 5% longest segments.
   * - Top 5% Median Segment Length
     - Median length of the top 5% longest segments.

Bins (Segment Length)
.....................

.. list-table:: Bins (Segment Length)
   :header-rows: 1
   :widths: 30 70

   * - Metric
     - Description
   * - 0–500
     - Number of segments with lengths between 0 and 500 bp.
   * - 500–1000
     - Number of segments with lengths between 500 and 1000 bp.
   * - 1000–2000
     - Number of segments with lengths between 1000 and 2000 bp.
   * - 2000+
     - Number of segments longer than 2000 bp.

Similarity & Depth
..................

.. list-table:: Similarity & Depth
   :header-rows: 1
   :widths: 30 70

   * - Metric
     - Description
   * - Similarity Mean
     - Mean number of unique samples or paths traversing each segment (computed from the sample occurrences per segment).
   * - Similarity Median
     - Median number of unique samples or paths per node.
   * - Similarity Std
     - Standard deviation of the similarity values across nodes.
   * - Depth Mean
     - Average depth (total occurrences) per segment in all paths.
   * - Depth Median
     - Median depth per segment.
   * - Depth Std
     - Standard deviation of the depth values.

Links Stats
...........

.. list-table:: Links Stats
   :header-rows: 1
   :widths: 30 70

   * - Metric
     - Description
   * - Max Degree
     - Maximum number of links connected to any one segment.
   * - Average Degree
     - Average number of links per segment, computed as (2 × Links Count) / Segments Count.
   * - Inverted Links
     - Number of links with reversed orientation (e.g., + → −).
   * - Negative Links
     - Number of links with negative-to-negative orientation.
   * - Self Links
     - Number of links that connect a segment to itself

Graph Structure
...............

.. list-table:: Graph Structure
   :header-rows: 1
   :widths: 30 70

   * - Metric
     - Description
   * - Connected Components Count
     - Number of connected subgraphs in the graph.
   * - Largest Connected Component Length [bp]
     - Total sequence length of the largest connected component.
   * - Dead Ends Count
     - Number of segments with only one connection.
   * - Disconnected Components Count
     - Number of connected components excluding the largest one.
   * - Total Length of Disconnected Components [bp]
     - Sum of the sequence lengths for all disconnected components.
   * - Isolated Components Count
     - Number of segments with no connecting links.
   * - Bubbles Count
     - Number of bubble structures (alternative paths) in the graph.


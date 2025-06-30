.. _depth_nodes_stat_doc:

gratools depth_nodes_stat
=============================

.. contents:: Table of Contents
   :depth: 2
   :backlinks: entry

Options
-------

.. click:run::
    from gratools.main import main_command as gratools_cmd
    invoke(gratools_cmd, args=["depth_nodes_stat"], color='forced')

Usage Examples
--------------

Display statistics about the node depth
.......................................

.. code-block:: bash

        $ gratools depth_nodes_stat -g Og_cactus.gfa.gz -f 50 -t 4

                        Depth node statistics
        ┏━━━━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━┓
        ┃ Segment_depth ┃ Segments ┃ Percentage ┃ Filtered_segments ┃ Filtered_Percentage ┃
        ┡━━━━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━┩
        │ 1             │ 575292   │ 24.43      │       1257        │        0.60         │
        │ 2             │ 316053   │ 13.42      │       7345        │        3.50         │
        │ 3             │ 301588   │ 12.81      │       5604        │        2.67         │
        │ 4             │ 501321   │ 21.29      │       11500       │        5.47         │
        │ 5             │ 660741   │ 28.06      │      184340       │        87.76        │
        └───────────────┴──────────┴────────────┴───────────────────┴─────────────────────┘

.. admonition:: Columns explanation

    1. **Segment_depth** is the depth of the nodes described in the corresponding columns. For example, line 1 describes nodes that only 1 individual passes through.
    2. **Segments** is a number of segments
    3. **Percentage** is a percentage of segments based on the total number of segments.
    4. **Filtered_Segments** is a number of segments longer than the filter specified by the user.
    5. **Filtered_Percentage** is a percentage of segment longer than the filter specified by the user based on the total number of segments.

.. admonition:: Filter option

    The ``--filter_len`` (``-f``) is an integer used for the last two columns of the results table. The example above present a filter of 50 wich mean that the Filtered_Segments and Filtered_Percentage are about segments of 50 base or more.
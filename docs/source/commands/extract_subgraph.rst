.. _extract_subgraph_doc:

gratools extract_subgraph
==========================

.. contents:: Table of Contents
   :depth: 2
   :backlinks: entry

Options
-------

.. click:run::
   from gratools.main import main_command as gratools_cmd
   invoke(gratools_cmd, args=["extract_subgraph"], color='forced')

Usage Examples
--------------

Extracting a subgraph for a specific region
...........................................

.. code-block:: bash

    $ gratools extract_subgraph --gfa Og_cactus.gfa.gz \
                    --sample-query CG14 --chrom-query CG14_Chr07 --start-query 100000 --stop-query 150000 --threads 4 --all-samples
    ╭──────────────────────────────────────── Global Tracker ──────────────────────────────────────╮
    │ Overall Progress ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 4/4 samples 0:00:04 0:00:00 │
    ╰──────────────────────────────────────────────────────────────────────────────────────────────╯
    ╭──────────────────────────────────────── Samples Tracker ─────────────────────────────────────────────╮
    │ 'Og103': End processing   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 7/7 steps 0:00:04 0:00:00  │
    │ 'Og182': End processing   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 7/7 steps 0:00:04 0:00:00  │
    │ 'Og20': End processing    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 7/7 steps 0:00:04 0:00:00  │
    │ 'Tog5681': End processing ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 7/7 steps 0:00:04 0:00:00  │
    ╰──────────────────────────────────────────────────────────────────────────────────────────────────────╯
    01-13 14:25 |  INFO     | Generated GFA file Og_cactus_subgraph_CG14-CG14_Chr07-100000-150000.gfa.gz

Extracting a subgraph for a specific region and generate a FASTA file from the subgraph
.......................................................................................

.. code-block:: bash

    $ gratools extract_subgraph --gfa Og_cactus.gfa.gz \
                --sample-query CG14 --chrom-query CG14_Chr07 --start-query 0 --stop-query 50000 --build-fasta --all-samples
    ╭──────────────────────────────────── Global Tracker ──────────────────────────────────────────╮
    │ Overall Progress ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 4/4 samples 0:00:17 0:00:00 │
    ╰──────────────────────────────────────────────────────────────────────────────────────────────╯
    ╭───────────────────────────────────── Samples Tracker ────────────────────────────────────────────────╮
    │ 'Og103': End processing   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 7/7 steps 0:00:04 0:00:00  │
    │ 'Og182': End processing   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 7/7 steps 0:00:08 0:00:00  │
    │ 'Og20': End processing    ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 7/7 steps 0:00:12 0:00:00  │
    │ 'Tog5681': End processing ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 7/7 steps 0:00:17 0:00:00  │
    ╰──────────────────────────────────────────────────────────────────────────────────────────────────────╯
    01-13 14:55 |  INFO     | Generated GFA file Og_cactus_subgraph_CG14-CG14_Chr07-0-50000.gfa.gz
    01-13 14:55 |  INFO     | Generated FASTA file: 'Og_cactus_subgraph_CG14-CG14_Chr07-0-50000.fasta'

.. admonition:: Warning

    Note that the output fasta file will contains sequences from **all samples** of the subgraph (for a more versatile
    method about fasta extraction, please use the ``get_fasta`` subcommand)

Extracting a subgraph for a list of samples provided in a file
..............................................................

.. code-block:: bash

    $ cat list_sample2extract.txt
        Og182
        Tog5681
    $ gratools extract_subgraph --gfa Og_cactus.gfa.gz \
                --sample-query CG14 --chrom-query CG14_Chr07 --start-query 0 --stop-query 50000 --samples-list list_sample2extract.txt --threads 4
    ╭─────────────────────────── Global Tracker ───────────────────────────────────────────────────╮
    │ Overall Progress ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 2/2 samples 0:00:04 0:00:00 │
    ╰──────────────────────────────────────────────────────────────────────────────────────────────╯
    ╭─────────────────────────── Samples Tracker ─────────────────────────────────────────────────────────╮
    │ 'Og182': End processing   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 7/7 steps 0:00:04 0:00:00 │
    │ 'Tog5681': End processing ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 100.0% 7/7 steps 0:00:04 0:00:00 │
    ╰─────────────────────────────────────────────────────────────────────────────────────────────────────╯
    01-13 15:12 |  INFO     | Generated GFA file Og_cactus_subgraph_CG14-CG14_Chr07-0-50000.gfa.gz

.. admonition:: Warning

    Note that the name of the output name will have a similar name for a extract of subgraph without a list of sample,
    it will replace a previous subgraph with the same query region.

Illustrated Example
-------------------

.. admonition:: Understanding the Process

   1. **Linear Reference:**  The ``--sample-query`` and ``--chrom-query`` options specify the linear reference genome and chromosome.
      ``--start-query`` and ``--stop-query`` define the region of interest.

   2. **Pangenome Graph:** The graph contains nodes (sequences) and edges (connections).  The linear reference guides the traversal of the graph.
      Different samples might have variations in this region. The blue path in the graph represents the linear reference path used for extraction.

      .. graphviz:: ../dot_files/pan_graph_sub_extract_subgraph_1.dot

   3. **Extracted Subgraph:** ``extract_subgraph`` follows the paths in the graph corresponding to the specified region, generating a GFA.
      The example below shows the extraction for  `sample=reference`, `chromosome=region`, `start=5`, and `end=16`.

      .. graphviz:: ../dot_files/pan_graph_sub_extract_subgraph_2.dot


    Note that ``extract_subgraph`` does not cut the nodes. If the query position is in a middle of a node, the all node is extract.
    This choice was made in order to preserve node ids through gratools manipulations.


GFA exemple of merge option
---------------------------

The ``--merge``, ``-d`` option is to controlling how close two features must be in order to merge.
if -1 (default value) it use 10% of len of the query size.
cf https://bedtools.readthedocs.io/en/latest/content/tools/merge.html#d-controlling-how-close-two-features-must-be-in-order-to-merge

So considering GFA bellow:

.. code-block:: python

    H	VN:Z:1.1	RS:Z:genomeA
    S	1	ACGTA
    S	2	CGTAC
    S	3	GTACG
    S	4	TACGT
    S	5	AAAAA
    S	6	CCCCC
    S	7	GGGGG
    S	8	TTTTT
    S	9	AACCG
    S	10	GTTAA
    S	11	CCGGT
    S	12	TAACC
    S	13	GGTTA
    S	14	ACCGG
    S	15	TTAAC
    S	16	CGGTT
    S	17	AACGT
    S	18	ACCGT
    S	19	ACGGT
    S	20	ACGTT
    S	21	TGCAT
    S	22	GCATG
    S	23	CATGC
    S	24	ATGCA
    S	25	AACAA
    S	26	AAGAA
    S	27	AATAA
    S	28	CCACC
    S	29	CCTCC
    S	30	CCGCC
    W	genomeA	0	genomeA_chr1	0	150	>1>2>3>4>5>6>7>8>9>10>11>12>13>14>15>16>17>18>19>20>21>22>23>24>25>26>27>28>29>30
    W	genomeB	0	genomeB_chr1	0	140	>1>2>3>4>5>6>7>8>9>11>12>13>14>15>16>17>18>19>21>22>23>24>25>26>27>28>29>30
    W	genomeC	0	genomeC_chr1_1	0	100	>1>2>3>4>5>6>7>8>9>10>11>12>13>14>15>16>17>18>19>20
    W	genomeC	0	genomeC_chr1_2	0	100	>10>11>12>13>14>15>16>17>18>19>20>21>22>23>24>25>26>27>28>29>30
    W	genomeD	0	genomeD_chr1	0	150	>1>2>3>4>5>6>7>8>9<20<19<18<17<16<15<14<13<12<11<10>21>22>23>24>25>26>27>28>29>30
    W	genomeE	0	genomeE_chr1	0	205	>1>2>3>4>5>6>7>8>9>10>11>12>13>14>15>16>17>18>19>20>21>22>23>24>25>10>11>12>13>14>15>16>17>18>19>20>26>27>28>29>30
    W	genomeF	0	genomeF_chr1	0	260	>1>2>3>4>5>10>11>12>13>14>15>16>17>18>19>20>6>7>8>9>10>11>12>13>14>15>16>17>18>19>20>21>22>23>24>25>10>11>12>13>14>15>16>17>18>19>20>26>27>28>29>30
    W	genomeG	0	genomeG_chr1	0	205	>1>2>3>4>5>6>7>8>9>10>11>12>13>14>15>16>17>18>19>20>21>22>23>24>25<20<19<18<17<16<15<14<13<12<11<10>26>27>28>29>30
    W	genomeH	0	genomeH_chr1	0	195	>1>2>3>4>5>6>7>8>9>10>11>12>13>14>15>16>17>18>19>21>22>23>24>25>11>12>13>14>15>16>17>18>19>20>26>27>28>29>30
    W	genomeI	0	genomeI_chr1	0	195	>1>2>3>4>5>6>7>8>9>11>12>13>14>15>16>17>18>19>20>21>22>23>24>25>10>11>12>13>14>15>16>17>18>19>26>27>28>29>30
    W	genomeJ	0	genomeJ_chr1	0	195	>1>2>3>4>5>6>7>8>9>10>11>12>13>14>15>16>17>18>19>21>22>23>24>25<20<19<18<17<16<15<14<13<12<11>26>27>28>29>30

if you request is

.. code-block:: bash

    gratools extract_subgraph -gfa all_test.gfa --sample-query genomeA --chrom-query genomeA_chr1 --start-query 45 --stop-query 100 --all-samples

.. code-block:: bash

    gratools extract_subgraph -gfa all_test.gfa --sample-query genomeA --chrom-query genomeA_chr1 --start-query 45 --stop-query 100 --all-samples -d 10000
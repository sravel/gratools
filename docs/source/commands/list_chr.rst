.. _list_chr_doc:

gratools list_chr
=================

.. contents:: Table of Contents
   :depth: 2
   :backlinks: entry

Options
-------

.. click:run::
    from gratools.main import main_command as gratools_cmd
    invoke(gratools_cmd, args=["list_chr"], color='forced')


Usage Examples
--------------

* in a short format

.. code-block:: bash

    $ gratools list_chr -g Og_cactus.gfa.gz
            5 Samples with 2 to 2 Chromosomes per sample in
                           Og_cactus.gfa.gz
    ┏━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━┓
    ┃ SAMPLES ┃ CHROMOSOMES LIST             ┃ CHROMOSOMES NUMBER ┃
    ┡━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━┩
    │ CG14    │ CG14_Chr08, CG14_Chr07       │ 2                  │
    ├─────────┼──────────────────────────────┼────────────────────┤
    │ Og103   │ Og103_Chr08, Og103_Chr07     │ 2                  │
    ├─────────┼──────────────────────────────┼────────────────────┤
    │ Og182   │ Og182_Chr08, Og182_Chr07     │ 2                  │
    ├─────────┼──────────────────────────────┼────────────────────┤
    │ Og20    │ Og20_Chr08, Og20_Chr07       │ 2                  │
    ├─────────┼──────────────────────────────┼────────────────────┤
    │ Tog5681 │ Tog5681_Chr08, Tog5681_Chr07 │ 2                  │
    └─────────┴──────────────────────────────┴────────────────────┘

* with detailed information, including chromosome start and end positions

.. code-block:: bash

    $ gratools list_chr -g Og_cactus.gfa.gz --full
     5 Samples with 2 to 2 Chromosomes per sample in Og_cactus.gfa.gz
    ┏━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━┳━━━━━━━━━━┓
    ┃ SAMPLES ┃ CHROMOSOMES (can be fragmented) ┃ START    ┃ END      ┃
    ┡━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━╇━━━━━━━━━━┩
    │ CG14    │ CG14_Chr07                      │ 0        │ 26599614 │
    │         │ CG14_Chr08                      │ 0        │ 25472747 │
    ├─────────┼─────────────────────────────────┼──────────┼──────────┤
    │ Og103   │ Og103_Chr07                     │ 23875    │ 12687580 │
    │         │ Og103_Chr07                     │ 12866628 │ 13747795 │
    │         │ Og103_Chr07                     │ 13903795 │ 27060440 │
    │         │ Og103_Chr08                     │ 30268    │ 25689516 │
    ├─────────┼─────────────────────────────────┼──────────┼──────────┤
    │ Og182   │ Og182_Chr07                     │ 16376    │ 26829393 │
    │         │ Og182_Chr08                     │ 11495    │ 25639462 │
    ├─────────┼─────────────────────────────────┼──────────┼──────────┤
    │ Og20    │ Og20_Chr07                      │ 13644    │ 1772164  │
    │         │ Og20_Chr07                      │ 1890766  │ 13326301 │
    │         │ Og20_Chr07                      │ 13432358 │ 26556933 │
    │         │ Og20_Chr08                      │ 33688    │ 25577180 │
    ├─────────┼─────────────────────────────────┼──────────┼──────────┤
    │ Tog5681 │ Tog5681_Chr07                   │ 22457    │ 9322325  │
    │         │ Tog5681_Chr07                   │ 9748285  │ 9764302  │
    │         │ Tog5681_Chr07                   │ 9907780  │ 9939241  │
    │         │ Tog5681_Chr07                   │ 10023782 │ 13034997 │
    │         │ Tog5681_Chr07                   │ 13211081 │ 14101598 │
    │         │ Tog5681_Chr07                   │ 14241787 │ 25016640 │
    │         │ Tog5681_Chr07                   │ 25052306 │ 25203063 │
    │         │ Tog5681_Chr07                   │ 25411687 │ 25413700 │
    │         │ Tog5681_Chr07                   │ 25481734 │ 27557055 │
    │         │ Tog5681_Chr08                   │ 9084     │ 16374127 │
    │         │ Tog5681_Chr08                   │ 16391988 │ 25643255 │
    └─────────┴─────────────────────────────────┴──────────┴──────────┘

* save in a tabular file

.. code-block:: bash

    $ gratools list_chr -g Og_cactus.gfa.gz --full --save



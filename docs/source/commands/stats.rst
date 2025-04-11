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
    invoke(gratools_cmd, args=["index"], color='forced')


Usage Examples
--------------

* in a short format

.. code-block:: bash

    $ gratools index -g Og_cactus.gfa.gz


* If you want to used `GraDiv <https://forge.ird.fr/phim/pg-stats>`_ you need to add --index_links option

.. code-block:: bash

    $ gratools index -g Og_cactus.gfa.gz --index_links


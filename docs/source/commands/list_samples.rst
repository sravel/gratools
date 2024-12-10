.. _list_samples_doc:

.. click:: gratools.main:list_samples
   :prog: gratools list_samples
   :nested: full


.. click:run::
    from gratools.main import main_command as gratools_cmd
    invoke(gratools_cmd, args=["list_samples"])

.. raw:: html

    <h2>Example of Usage</h2>

.. code-block:: bash

    $ gratools list_samples -g Og_cactus.gfa.gz
      List of
    Samples in
    Og_cactus.g
       fa.gz
    ┏━━━━━━━━━┓
    ┃ SAMPLES ┃
    ┡━━━━━━━━━┩
    │ CG14    │
    │ Og20    │
    │ Og103   │
    │ Og182   │
    │ Tog5681 │
    └─────────┘

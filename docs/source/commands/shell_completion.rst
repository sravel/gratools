.. click:: gratools.main:shell_completion
   :prog: gratools shell_completion
   :nested: full



.. click:run::
    from gratools.main import main_command as gratools_cmd
    invoke(gratools_cmd, args=["shell_completion"])
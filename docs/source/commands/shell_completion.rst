.. _shell_completion_doc:

gratools shell_completion
=========================

.. contents:: Table of Contents
   :depth: 2
   :backlinks: entry

Options
-------

.. click:run::
    from gratools.main import main_command as gratools_cmd
    invoke(gratools_cmd, args=["shell_completion"])

Usage Examples
--------------

1. Generate the completion script

    .. code-block:: bash

        $ gratools shell_completion --shell bash --output ~/
        Completion script for bash generated: gratools-completion.bash
        To enable completion, add the following line to your bash configuration file:

        # Add completion for gratools
        if [ -f "/home/pingouin/gratools-completion.bash" ]; then
            . "/home/pingouin/gratools-completion.bash"
        fi

        Then re-source your .bashrc or .zshrc

2. Add the displayed lines at the end of your shell configuration file. The above lines must be
copied exactly as show and added to the appropriate configuration file for your shell :

- For Bash: Add the lines to ~/.bashrc.

- For Zsh: Add the lines to ~/.zshrc.


Note: In the example, the user is pingouin, and the path /home/pingouin/gratools-completion.bash is specific to that user.
You must replace pingouin with your own username or adjust the path as necessary.

3. Reload your shell configuration file to apply the changes

e.g. bash

    .. code-block:: bash
        source ~/.bashrc


4. Test the autocompletion with `tab`

- to list/complete command names: Start typing the command and then press tab to complete it

    .. code-block:: bash

        $ [tranchant@node22 tranchant]$ gratools list_
        list_chr      list_samples

- to list/complete available options

    .. code-block:: bash
    [tranchant@node22 tranchant]$ gratools get_fasta --
    --sample        --start         --samples_list  --gfa           --threads       --log-path
    --chr           --end           --all           --prefix        --verbosity     --help


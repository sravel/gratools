from cloup import command, option
from subprocess import check_output
from pathlib import Path
import click
from rich.live import Live
from rich.panel import Panel
from time import sleep
from random import choice
from .useful_function import CustomCommand
from .logger_config import shared_console

@command("shell_completion", cls=CustomCommand,
         short_help="Generate shell completion scripts",
         help="""Generate shell completion scripts to enable autocompletion for gratools commands and options in your
         terminal (Bash, Zsh, or Fish). Autocompletion allows you to type part of a command and press Tab to complete or
         display suggestions.
              For more details, see the full documentation:
              https://gratools.readthedocs.io/en/latest/commands/shell_completion.html""",
         no_args_is_help=True)
@option('--shell', type=click.Choice(['bash', 'zsh', 'fish']), required=True,
        help='Specify the shell type you are using (bash, zsh, or fish)')
@option('--output', type=click.Path(writable=True, resolve_path=True),
        help='Set the path to save the generated completion script. If not specified, the script will be saved in the current directory')
def shell_completion(ctx, **kwargs):
    """Generate shell completion scripts."""
    filename = Path(f'gratools-completion.{kwargs.get('shell')}')
    if kwargs.get('output'):
        filename = Path(kwargs.get('output')) / filename.name
    completion_script = check_output(f"_GRATOOLS_COMPLETE={kwargs.get('shell')}_source gratools", shell=True, text=True)

    with filename.open('w') as f:
        f.write(completion_script)

    click.echo(f"Completion script for {kwargs.get('shell')} generated: {filename}")
    click.echo(f"To enable completion, add the following line to your {kwargs.get('shell')} configuration file (e.g., ~/.bashrc):")
    if kwargs.get('shell') in ['bash', 'zsh']:
        click.echo(fr"""
# Add completion for gratools
if [ -f "{filename.resolve()}" ]; then
    . "{filename.resolve()}"
fi
Then reload your .bashrc or .zshrc
        """)
    elif kwargs.get('shell') == 'fish':
        fish_completion_path = Path.home() / '.config/fish/completions/gratools.fish'
        fish_completion_path.parent.mkdir(parents=True, exist_ok=True)
        with fish_completion_path.open('w') as f:
            f.write(completion_script)
        click.echo(f"""
        # Add completion for gratools
        The completion script has been saved to {fish_completion_path}
        """)

@click.command(name="secret", hidden=True)
def secret_command():
    """A secret command that displays an ASCII animation."""
    display_text = r"""
        ____                 __________               ____
      6MMMMMb/               MMMMMMMMMM               `MM
     8P    YM               /   MM     \               MM
    6M      Y ___  __    ___    MM   _____     _____   MM   ____
    MM        `MM 6MM  6MMMMb   MM  6MMMMMb   6MMMMMb  MM  6MMMMb\
    MM         MM69 " 8M'  `Mb  MM 6M'   `Mb 6M'   `Mb MM MM'    `
    MM     ___ MM'        ,oMM  MM MM     MM MM     MM MM YM.
    MM     `M' MM     ,6MM9'MM  MM MM     MM MM     MM MM  YMMMMb
    YM      M  MM     MM'   MM  MM MM     MM MM     MM MM      `Mb
     8b    d9  MM     MM.  ,MM  MM YM.   ,M9 YM.   ,M9 MM L    ,MM
      YMMMMM9  _MM_    `YMMM9'Yb_MM_ YMMMMM9   YMMMMM9 _MM_MYMMMM9
        \                                    /                /
        /''A''\          /''''''\           /     /''''A'''''\
   ..GC|       |..ATG...C...CG...T....TAG..'..GC|            |..
        \..C../      \.............../            \...TATA.../
        """

    def random_color():
        colors = ["bright_red", "bright_green", "bright_blue", "bright_yellow", "bright_magenta", "bright_cyan", "bright_white"]
        return choice(colors)

    with Live(Panel(""), refresh_per_second=10, screen=True) as live:
        display_frame = ""
        frames = display_text.split('\n')
        for frame in frames:
            color = random_color()
            display_frame += f"[{color}] {frame.rstrip()} [/{color}]\n"
            live.update(Panel(display_frame, height=len(frames)+5))
            sleep(0.2)
        final_message = f"{display_frame}\n🎉  🎊 Tu as trouvé l'easter egg !  🎈 🎁 \n"

        for _ in range(5):
            live.update(Panel(final_message, height=len(frames)+5))
            sleep(0.5)
            live.update(Panel( f"{display_frame}\n", height=len(frames)+5))
            sleep(0.5)
        live.update(Panel(final_message, height=len(frames)+5))
        sleep(1.5)

    shared_console.print(final_message)

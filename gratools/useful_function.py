from click_extra import Group, Command
from click import style, BadParameter
from .__init__ import header_tool
from rich.text import Text
from rich.theme import Theme
from .logger_config import shared_console

class CustomCommand(Command):
    """Custom command to add a specific header to the help."""

    def get_help(self, ctx):
        # Add the specific header to subcommands
        shared_console.print(f"{header_tool}")
        original_help = super().get_help(ctx)
        return f"{original_help}\n"

class CustomGroup(Group):
    """Custom group to add a header and manage subcommands."""

    def command(self, *args, **kwargs):
        # Override to use CustomCommand for all subcommands
        kwargs.setdefault("cls", CustomCommand)
        return super().command(*args, **kwargs)

    def get_help(self, ctx):
        # Add the header for the main group
        shared_console.print(f"{header_tool}")
        original_help = super().get_help(ctx)
        return f"{original_help}\n"

def validate_percentage_or_int(ctx, param, value):
    """
    Validate that the input value is either a valid percentage (0-1) or an integer.

    Parameters
    ----------
    ctx : click.Context
        The click context.
    param : click.Parameter
        The click parameter being validated.
    value : str
        The input value to validate.

    Returns
    -------
    int or float
        The validated value as an integer or a float representing a percentage.

    Raises
    ------
    BadParameter
        If the input value is not a valid integer or percentage.
    """
    try:
        # Try to convert to float first
        float_value = float(value)
        if float_value.is_integer():
            # If the float is an integer, return it as an int
            return int(float_value)
        elif 0 <= float_value <= 1:
            # If the float is a valid percentage, return it as a float
            return float_value
        else:
            raise BadParameter(f"{value} is not a valid percentage (0-1).")
    except ValueError:
        raise BadParameter(f"{value} is not a valid integer or percentage.")

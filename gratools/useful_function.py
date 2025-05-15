from __future__ import annotations
from click.shell_completion import CompletionItem
from click_extra import Group, Command
from click import BadParameter
from .logger_config import shared_console
from cloup import Context, HelpFormatter, HelpTheme, Style

# ===========================
# CONTEXT & FORMATTING
# ===========================
CONTEXT_SETTINGS = Context.settings(
    help_option_names=('-h', '--help'),
    ignore_unknown_options=False,
    align_option_groups=True,
    align_sections=True,
    show_constraints=True,
    formatter_settings=HelpFormatter.settings(
        max_width=120,
        col1_max_width=30,
        col2_min_width=60,
        indent_increment=2,
        col_spacing=1,
        row_sep=None,
        theme=HelpTheme.dark().with_(
            invoked_command=Style(fg='bright_yellow'),
            command_help=Style(fg='bright_cyan'),
            heading=Style(fg='green', bold=True),
            constraint=Style(fg='magenta'),
            section_help=Style(fg='red'),
            col1=Style(fg='bright_cyan'),
            col2=Style(fg='white'),
            epilog=Style(fg="bright_white", italic=True)
        )
    )
)

class CustomCommand(Command):
    """Custom command to add a specific header to the help."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("context_settings", CONTEXT_SETTINGS)  # Apply settings
        super().__init__(*args, **kwargs)

    def get_help(self, ctx) -> str:
        """
        Add the specific header to subcommands and return the help text.

        Args:
            ctx: The click context.

        Returns:
            str: The help text with the added header.
        """
        from .__init__ import header_tool
        shared_console.print(header_tool)
        original_help = super().get_help(ctx)
        return f"{original_help}\n"

class CustomGroup(Group):
    """Custom group to add a header and manage subcommands."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("context_settings", CONTEXT_SETTINGS)  # Apply settings
        super().__init__(*args, **kwargs)

    def command(self, *args, **kwargs):
        """
        Override to use CustomCommand for all subcommands.

        Args:
            *args: Additional arguments.
            **kwargs: Additional keyword arguments.

        Returns:
            Callable: The decorated command function.
        """
        kwargs.setdefault("cls", CustomCommand)
        return super().command(*args, **kwargs)

    def get_help(self, ctx) -> str:
        """
        Add the header for the main group and return the help text.

        Args:
            ctx: The click context.

        Returns:
            str: The help text with the added header.
        """
        from .__init__ import header_tool
        shared_console.print(header_tool)
        original_help = super().get_help(ctx)
        return f"{original_help}\n"

def validate_percentage_or_int(ctx, param, value: str) -> int | float:
    """
    Validate that the input value is either a valid percentage (0-1) or an integer.

    Args:
        ctx (click.Context): The click context.
        param (click.Parameter): The click parameter being validated.
        value (str): The input value to validate.

    Returns:
        int or float: The validated value as an integer or a float representing a percentage.

    Raises:
        BadParameter: If the input value is not a valid integer or percentage.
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

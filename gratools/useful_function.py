from click_extra import Group, Command
from click import style, BadParameter
from .__init__ import header_tool
from rich.text import Text
from rich.theme import Theme
from rich.console import Console

class CustomCommand(Command):
    """Commande personnalisée pour ajouter un en-tête à l'aide."""

    def get_help(self, ctx):
        # Ajout de l'en-tête spécifique aux sous-commandes
        console = Console()
        console.print(f"{header_tool}")
        original_help = super().get_help(ctx)
        return f"{original_help}\n"

class CustomGroup(Group):
    """Groupe personnalisé pour ajouter un en-tête et gérer les sous-commandes."""

    def command(self, *args, **kwargs):
        # Surcharge pour utiliser CustomCommand pour toutes les sous-commandes
        kwargs.setdefault("cls", CustomCommand)
        return super().command(*args, **kwargs)

    def get_help(self, ctx):
        # Ajout de l'en-tête pour le groupe principal
        console = Console()
        console.print(f"{header_tool}")
        original_help = super().get_help(ctx)
        return f"{original_help}\n"

def validate_percentage_or_int(ctx, param, value):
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


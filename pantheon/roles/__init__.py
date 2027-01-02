"""Built-in Pantheon roles (the gods)."""

from pantheon.roles.apollo import Apollo
from pantheon.roles.athena import Athena
from pantheon.roles.chronos import Chronos
from pantheon.roles.hephaestus import Hephaestus
from pantheon.roles.iris import Iris
from pantheon.roles.mnemosyne import Mnemosyne
from pantheon.roles.themis import Themis

_BUILTIN_ROLES = {
    "hephaestus": Hephaestus,
    "athena": Athena,
    "apollo": Apollo,
    "iris": Iris,
    "chronos": Chronos,
    "mnemosyne": Mnemosyne,
    "themis": Themis,
}


def register_default_roles() -> dict:
    """Return the dict of built-in role classes."""
    return dict(_BUILTIN_ROLES)


__all__ = [
    "Hephaestus",
    "Athena",
    "Apollo",
    "Iris",
    "Chronos",
    "Mnemosyne",
    "Themis",
    "register_default_roles",
]

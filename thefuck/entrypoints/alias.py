import six
from ..conf import settings
from ..const import ALIAS_FROM_SETTINGS
from ..logs import warn
from ..shells import shell
from ..utils import get_alias, which


def resolve_alias_name(name):
    """`--alias`/`--setup` without a value use the configured word."""
    if not name or name == ALIAS_FROM_SETTINGS:
        return get_alias()
    return name


def _get_alias(known_args):
    if six.PY2:
        warn("The Fuck will drop Python 2 support soon, more details "
             "https://github.com/nvbn/thefuck/issues/685")

    alias_name = resolve_alias_name(known_args.alias)
    alias = shell.app_alias(alias_name)

    if known_args.enable_experimental_instant_mode:
        if six.PY2:
            warn("Instant mode requires Python 3")
        elif not which('script'):
            warn("Instant mode requires `script` app")
        else:
            return shell.instant_mode_alias(alias_name)

    return alias


def print_alias(known_args):
    settings.init(known_args)
    print(_get_alias(known_args))

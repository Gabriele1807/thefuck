from pprint import pformat
import os
import sys
from difflib import SequenceMatcher
from .. import logs, types, const
from ..conf import settings
from ..corrector import get_corrected_commands
from ..exceptions import EmptyCommand
from ..ui import select_command
from ..utils import get_alias, get_all_executables


def _is_alias_call(command, alias):
    """`True` for `fuck`, `fuck -y`, ... (and typos like `fuk`)."""
    if command.split(' ')[0] == alias:
        return True
    return SequenceMatcher(a=alias, b=command).ratio() >= const.DIFF_WITH_ALIAS


def _get_history_from_shell():
    """Newest-first history passed by the shell integration."""
    if os.environ.get('TF_HISTORY'):
        return os.environ['TF_HISTORY'].split('\n')[::-1]
    if os.environ.get('TF_HISTORY_FILE'):  # cmd.exe
        from ..shells import shell
        return shell.get_history()[::-1]
    return None


def _get_raw_command(known_args):
    if known_args.force_command:
        return [known_args.force_command]

    history = _get_history_from_shell()
    if history is None:
        return known_args.command

    alias = get_alias()
    executables = get_all_executables()
    for command in history:
        command = command.strip()
        if command and (not _is_alias_call(command, alias)
                        or command in executables):
            return [command]
    return []


def fix_command(known_args):
    """Fixes previous command. Used when `thefuck` called without arguments."""
    settings.init(known_args)
    with logs.debug_time('Total'):
        logs.debug(u'Run with settings: {}'.format(pformat(settings)))
        raw_command = _get_raw_command(known_args)

        try:
            command = types.Command.from_raw_script(raw_command)
        except EmptyCommand:
            logs.debug('Empty command, nothing to do')
            if os.environ.get('TF_SHELL') == 'cmd':
                logs.failed(u'Nothing to fix: no previous command in this '
                            u'Command Prompt session. (In PowerShell? Then '
                            u'its profile is not loaded: open a new window '
                            u'or run `thefuck --setup` again.)')
            return

        corrected_commands = get_corrected_commands(command)
        selected_command = select_command(corrected_commands)

        if selected_command:
            selected_command.run(command)
        else:
            sys.exit(1)

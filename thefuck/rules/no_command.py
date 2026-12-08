# -*- coding: utf-8 -*-
from thefuck.utils import get_all_executables, get_close_matches, \
    get_valid_history_without_current, get_closest, which
from thefuck.specific.sudo import sudo_support

# "command not found" as printed by POSIX shells, cmd.exe and PowerShell
# (Windows prints it in the language of the system).
NOT_FOUND_PATTERNS = (
    'not found',
    'is not recognized as',  # cmd, PowerShell
    u'non è riconosciuto',  # cmd (it)
    'non riconosciuto',  # PowerShell (it)
    'nicht gefunden',  # cmd (de)
    'nicht als Name',  # PowerShell (de)
    'pas reconnu',  # fr
    'no se reconoce',  # es
    u'não é reconhecido',  # pt
)


def _is_not_found(output):
    return any(pattern in output for pattern in NOT_FOUND_PATTERNS)


@sudo_support
def match(command):
    return (not which(command.script_parts[0])
            and _is_not_found(command.output)
            and bool(get_close_matches(command.script_parts[0],
                                       get_all_executables())))


def _get_used_executables(command):
    for script in get_valid_history_without_current(command):
        yield script.split(' ')[0]


@sudo_support
def get_new_command(command):
    old_command = command.script_parts[0]

    # One from history:
    already_used = get_closest(
        old_command, _get_used_executables(command),
        fallback_to_first=False)
    if already_used:
        new_cmds = [already_used]
    else:
        new_cmds = []

    # Other from all executables:
    new_cmds += [cmd for cmd in get_close_matches(old_command,
                                                  get_all_executables())
                 if cmd not in new_cmds]

    return [command.script.replace(old_command, cmd, 1) for cmd in new_cmds]


priority = 3000

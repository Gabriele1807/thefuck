# -*- coding: utf-8 -*-
"""Fixes typos using the dictionaries in `thefuck/dictionaries.py`.

Unlike `git_not_command`, this doesn't need git (or npm...) to suggest the
right word: `git branc` or `npm isntall` are fixed from the dictionary alone,
and `dri` becomes `dir` even in cmd, where `no_command` can't see built-ins.

"""
import difflib
import re
from thefuck import dictionaries

# Before every other rule (default 1000) so that this one wins: with
# `require_confirmation = False` the first correction is run at once.
priority = 500

_CUTOFF = 0.85


def _replace_first_word(script, old, new):
    return re.sub(r'^' + re.escape(old) + r'(?=\s|$)', new, script, count=1)


def _replace_subcommand(script, tool, old, new):
    return re.sub(r'^(' + re.escape(tool) + r')\s+' + re.escape(old) + r'(?=\s|$)',
                  lambda m: m.group(1) + ' ' + new, script, count=1)


def _fix(script):
    """Returns the fixed script, or `None` when there is nothing to fix."""
    stripped = script.strip()
    if stripped in dictionaries.WHOLE_COMMAND_TYPOS:
        return dictionaries.WHOLE_COMMAND_TYPOS[stripped]

    parts = stripped.split()
    if not parts:
        return None
    first = parts[0]

    if first in dictionaries.COMMAND_TYPOS:
        return _replace_first_word(stripped, first,
                                   dictionaries.COMMAND_TYPOS[first])

    if first not in dictionaries.TOOLS or len(parts) < 2:
        return None

    sub = parts[1]
    if sub.startswith('-') or sub in dictionaries.TOOLS[first]:
        return None

    typos = dictionaries.SUBCOMMAND_TYPOS.get(first, {})
    if sub in typos:
        fixed = typos[sub]
    else:
        matches = difflib.get_close_matches(
            sub, dictionaries.TOOLS[first], n=1, cutoff=_CUTOFF)
        if not matches:
            return None
        fixed = matches[0]

    return _replace_subcommand(stripped, first, sub, fixed)


def match(command):
    return _fix(command.script) is not None


def get_new_command(command):
    return [_fix(command.script)]

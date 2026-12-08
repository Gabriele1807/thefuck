# -*- coding: utf-8 -*-
"""Fixes typos using the dictionaries in `thefuck/dictionaries.py`.

Unlike `git_not_command`, this doesn't need git (or npm...) to suggest the
right word: `git branc` or `npm isntall` are fixed from the dictionary alone,
and `dri` becomes `dir` even in cmd, where `no_command` can't see built-ins.

"""
import difflib
import re
from thefuck import dictionaries
from thefuck.utils import which

# Before every other rule (default 1000) so that this one wins: with
# `require_confirmation = False` the first correction is run at once.
priority = 500

_CUTOFF = 0.85
# Shorter words are too ambiguous for the similarity search (`ls` is close
# to `lfs`): they only get fixed by the explicit maps.
_MIN_FUZZY_LENGTH = 3


def _is_subsequence(word, candidate):
    """`dir` is a subsequence of `direct`: the typo only lacks letters."""
    letters = iter(candidate)
    return all(letter in letters for letter in word)


def _score(word, candidate):
    """How likely `word` is a typo of `candidate` (0 to 1)."""
    if word[0] == candidate[0] and _is_subsequence(word, candidate):
        # missing letters: `dri`... `dr` -> `dir`, `comt` -> `commit`.
        # Between candidates the one that needs fewer letters wins.
        return 0.8 + 0.1 * len(word) / len(candidate)
    if sorted(word) == sorted(candidate):
        return 0.9  # two letters swapped: `dri` -> `dir`
    return difflib.SequenceMatcher(None, word, candidate).ratio()


def _best_guess(word, candidates):
    """The only candidate close enough to `word`, or `None` when there is
    none or when two are equally close (then nothing is guessed)."""
    scored = sorted(((_score(word, candidate), candidate)
                     for candidate in set(candidates)
                     if candidate != word
                     and candidate not in dictionaries.FUZZY_EXCLUDED),
                    reverse=True)
    if not scored or scored[0][0] < _CUTOFF:
        return None
    if len(scored) > 1 and scored[1][0] >= scored[0][0]:
        return None
    return scored[0][1]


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

    if first not in dictionaries.COMMANDS:
        # A program that exists is never "corrected".
        if len(first) >= _MIN_FUZZY_LENGTH and not which(first):
            fixed = _best_guess(first, dictionaries.COMMANDS)
            if fixed:
                return _replace_first_word(stripped, first, fixed)
        return None

    if first not in dictionaries.TOOLS or len(parts) < 2:
        return None

    sub = parts[1]
    if sub.startswith('-') or sub in dictionaries.TOOLS[first]:
        return None

    typos = dictionaries.SUBCOMMAND_TYPOS.get(first, {})
    if sub in typos:
        fixed = typos[sub]
    elif len(sub) >= _MIN_FUZZY_LENGTH:
        fixed = _best_guess(sub, dictionaries.TOOLS[first])
    else:
        fixed = None
    if not fixed:
        return None

    return _replace_subcommand(stripped, first, sub, fixed)


def match(command):
    return _fix(command.script) is not None


def get_new_command(command):
    return [_fix(command.script)]

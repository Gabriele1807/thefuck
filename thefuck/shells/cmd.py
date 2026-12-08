import io
import os
import subprocess
from ..const import ARGUMENT_PLACEHOLDER
from ..system import get_console_encoding
from ..utils import DEVNULL, memoize
from .generic import Generic
from .powershell import split_without_escapes

# First line of every wrapper written by `thefuck --setup`, used to recognise
# (and safely replace or delete) our own files.
WRAPPER_MARK = u'rem thefuck-wrapper: managed by `thefuck --setup`, do not edit'


class Cmd(Generic):
    """Windows Command Prompt (`cmd.exe`).

    cmd has no functions, so the alias is a `<alias>.cmd` batch file placed
    in a folder in `PATH` by `thefuck --setup`. The batch file runs in the
    interactive cmd process itself, so a fixed `cd` really changes folder:

    1. dumps the session history (`doskey /history`) to a temp file;
    2. runs thefuck with stdout redirected to another temp file;
    3. reads the fixed command back and runs it after `endlocal`.

    """
    friendly_name = 'Command Prompt (cmd.exe)'

    def app_alias(self, alias_name):
        return u'\r\n'.join([
            u'@echo off',
            WRAPPER_MARK,
            u'setlocal',
            u'set "TF_SHELL=cmd"',
            u'set "TF_ALIAS={name}"',
            u'set "PYTHONIOENCODING="',
            u'set "TF_HISTORY_FILE=%TEMP%\\thefuck-%RANDOM%%RANDOM%.history"',
            u'set "TF_OUTPUT_FILE=%TEMP%\\thefuck-%RANDOM%%RANDOM%.out"',
            u'doskey /history > "%TF_HISTORY_FILE%"',
            u'call thefuck {placeholder} %* > "%TF_OUTPUT_FILE%"',
            u'set "TF_CMD="',
            u'set /p TF_CMD=< "%TF_OUTPUT_FILE%"',
            u'del /q "%TF_HISTORY_FILE%" "%TF_OUTPUT_FILE%" > nul 2>&1',
            u'if not defined TF_CMD (endlocal & exit /b 1)',
            u'endlocal & %TF_CMD%',
            u'']).format(name=alias_name, placeholder=ARGUMENT_PLACEHOLDER)

    def _get_history_file_name(self):
        return os.environ.get('TF_HISTORY_FILE', '')

    def _get_history_lines(self):
        history_file_name = self._get_history_file_name()
        if not history_file_name or not os.path.isfile(history_file_name):
            return

        encoding = get_console_encoding() or 'utf-8'
        with io.open(history_file_name, 'r', encoding=encoding,
                     errors='replace') as history_file:
            lines = history_file.read().splitlines()

        from ..conf import settings
        if settings.history_limit:
            lines = lines[-settings.history_limit:]

        for line in lines:
            line = line.strip()
            if line:
                yield line

    @memoize
    def get_aliases(self):
        """doskey macros (`doskey ll=dir /w $*`) work like aliases."""
        try:
            output = subprocess.check_output(['doskey', '/macros'],
                                             stderr=DEVNULL)
        except (OSError, subprocess.CalledProcessError):
            return {}

        encoding = get_console_encoding() or 'utf-8'
        aliases = {}
        for line in output.decode(encoding, errors='replace').splitlines():
            name, sep, value = line.partition('=')
            if sep and name.strip():
                value = value.replace('$*', '').strip()
                aliases[name.strip()] = value
        return aliases

    def split_command(self, command):
        return split_without_escapes(command)

    def quote(self, s):
        return subprocess.list2cmdline([s]) if s else u'""'

    def get_builtin_commands(self):
        return ['assoc', 'call', 'cd', 'chdir', 'cls', 'color', 'copy',
                'date', 'del', 'dir', 'echo', 'endlocal', 'erase', 'exit',
                'for', 'ftype', 'goto', 'if', 'md', 'mkdir', 'mklink', 'move',
                'path', 'pause', 'popd', 'prompt', 'pushd', 'rd', 'rem',
                'ren', 'rename', 'rmdir', 'set', 'setlocal', 'shift', 'start',
                'time', 'title', 'type', 'ver', 'verify', 'vol']

    def how_to_configure(self):
        # Configured by `thefuck --setup`, see `logs.how_to_configure_alias`.
        return None

    def _get_version(self):
        output = subprocess.check_output(['cmd', '/c', 'ver'], stderr=DEVNULL)
        return output.decode(get_console_encoding() or 'utf-8',
                             errors='replace').strip()

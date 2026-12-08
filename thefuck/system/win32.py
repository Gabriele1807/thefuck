import os
import sys
import msvcrt
from .. import const


def get_console_encoding():
    """Returns the code page of the attached console (e.g. `cp850`).

    `cmd.exe` reads files (`set /p`) and native programs write to pipes
    using this code page, not UTF-8 nor the ANSI code page Python uses
    for files by default.

    """
    try:
        import ctypes
        code_page = ctypes.windll.kernel32.GetConsoleOutputCP()
    except Exception:
        return None
    return 'cp{}'.format(code_page) if code_page else None


def _configure_cmd_output():
    """The `cmd.exe` wrapper redirects our stdout to a file and reads it
    back with `set /p`, which decodes it with the console code page."""
    if os.environ.get('TF_SHELL') != 'cmd' or sys.stdout is None \
            or sys.stdout.isatty() or not hasattr(sys.stdout, 'reconfigure'):
        return

    encoding = get_console_encoding()
    if encoding:
        try:
            sys.stdout.reconfigure(encoding=encoding, errors='replace')
        except LookupError:
            pass


def init_output():
    import colorama
    if sys.version_info < (3, 6):
        import win_unicode_console
        win_unicode_console.enable()
    _configure_cmd_output()
    colorama.init()


def get_key():
    ch = msvcrt.getwch()
    if ch in ('\x00', '\xe0'):  # arrow or function key prefix?
        ch = msvcrt.getwch()  # second call returns the actual key code

    if ch in const.KEY_MAPPING:
        return const.KEY_MAPPING[ch]
    if ch == 'H':
        return const.KEY_UP
    if ch == 'P':
        return const.KEY_DOWN

    return ch


def open_command(arg):
    return 'cmd /c start "" ' + arg


try:
    from pathlib import Path
except ImportError:
    from pathlib2 import Path


def _expanduser(self):
    return self.__class__(os.path.expanduser(str(self)))


# pathlib's expanduser fails on windows, see http://bugs.python.org/issue19776
Path.expanduser = _expanduser

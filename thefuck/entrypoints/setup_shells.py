"""`thefuck --setup [WORD]` and `thefuck --uninstall`.

Makes the alias (`fuck` or any word you like) available in every future
session of every shell found on the machine:

* bash, zsh, fish and PowerShell: a marked block in their startup script
  (`~/.bashrc`, `~/.zshrc`, `config.fish`, PowerShell `profile.ps1`);
* Windows Command Prompt: a `<word>.cmd` wrapper in a folder that gets
  added to the user `PATH`.

Running it again replaces the previous configuration (e.g. to change the
word), `--uninstall` removes everything it added.

"""
import base64
import codecs
import locale
import os
import re
import subprocess
import sys
import sysconfig
from .. import logs
from ..conf import settings
from ..shells import Bash, Cmd, Generic, Powershell, shell as current_shell
from ..shells.cmd import WRAPPER_MARK
from .alias import resolve_alias_name

IS_WINDOWS = sys.platform == 'win32'

BLOCK_START = u'# >>> thefuck >>>'
BLOCK_END = u'# <<< thefuck <<<'
BLOCK_NOTE = (u'# Added by `thefuck --setup`, '
              u'remove it with `thefuck --uninstall`.')

_ALIAS_RE = re.compile(r'^[A-Za-z][A-Za-z0-9_-]{0,31}$')


class SetupError(Exception):
    pass


# --------------------------------------------------------------------------
# Small helpers


def _expand(path):
    return os.path.normpath(os.path.expandvars(os.path.expanduser(path)))


def _which(program):
    from shutil import which
    return which(program)


def _bold(text):
    import colorama
    return u'{}{}{}'.format(logs.color(colorama.Style.BRIGHT), text,
                            logs.color(colorama.Style.RESET_ALL))


def _print_status(ok, name, detail):
    import colorama
    if ok:
        mark = u'{} ok {}'.format(logs.color(colorama.Fore.GREEN),
                                  logs.color(colorama.Style.RESET_ALL))
    else:
        mark = u'{}fail{}'.format(logs.color(colorama.Fore.RED),
                                  logs.color(colorama.Style.RESET_ALL))
    print(u'  [{}] {:<28} {}'.format(mark, name, detail))


def _confirm(question, assume_yes, default):
    """Asks a yes/no question; `--yes` answers yes, no terminal answers
    the default."""
    if assume_yes:
        return True
    if not sys.stdin or not sys.stdin.isatty():
        return default
    suffix = u' [Y/n] ' if default else u' [y/N] '
    try:
        answer = input(question + suffix).strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return False
    if not answer:
        return default
    return answer in ('y', 'yes', 's', 'si', u'sì')


# --------------------------------------------------------------------------
# Text files: keep their encoding (PowerShell profiles may be UTF-16 or ANSI)
# and line endings.


def read_text(path):
    """Returns `(text, encoding, newline)`, text always uses `\\n`."""
    # New files: CRLF only for PowerShell on Windows, bash (Git Bash too)
    # breaks on `\r`.
    default_newline = u'\r\n' if IS_WINDOWS and path.lower().endswith(
        '.ps1') else u'\n'
    try:
        with open(path, 'rb') as file_:
            data = file_.read()
    except (IOError, OSError):
        return u'', 'utf-8', default_newline

    if data.startswith(codecs.BOM_UTF8):
        encoding = 'utf-8-sig'
    elif data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        encoding = 'utf-16'
    else:
        try:
            data.decode('utf-8')
            encoding = 'utf-8'
        except UnicodeDecodeError:
            encoding = locale.getpreferredencoding(False) or 'latin-1'

    text = data.decode(encoding, errors='replace')
    if u'\r\n' in text:
        newline = u'\r\n'
    elif u'\n' in text:
        newline = u'\n'
    else:
        newline = default_newline
    return text.replace(u'\r\n', u'\n'), encoding, newline


def write_text(path, text, encoding='utf-8', newline=u'\n'):
    directory = os.path.dirname(path)
    if directory and not os.path.isdir(directory):
        os.makedirs(directory)
    with open(path, 'wb') as file_:
        file_.write(text.replace(u'\n', newline).encode(encoding))


def remove_block(text):
    """Removes our marked block (and the blank lines we put around it)."""
    lines = text.split(u'\n')
    result = []
    inside = False
    for line in lines:
        stripped = line.strip()
        if not inside and stripped == BLOCK_START:
            inside = True
            while result and not result[-1].strip():
                result.pop()
        elif inside:
            if stripped == BLOCK_END:
                inside = False
        else:
            result.append(line)

    if inside:
        raise SetupError(u'found "{}" without "{}", please fix the file '
                         u'by hand'.format(BLOCK_START, BLOCK_END))

    text = u'\n'.join(result).rstrip(u'\n')
    return text + u'\n' if text else u''


def add_block(text, body):
    """Puts `body` in our marked block at the end of `text`, replacing a
    previous block."""
    base = remove_block(text).rstrip(u'\n')
    block = u'\n'.join([BLOCK_START, BLOCK_NOTE, body.strip(u'\n'),
                        BLOCK_END])
    return (base + u'\n\n' if base else u'') + block + u'\n'


def find_old_setup(text):
    """Line numbers of thefuck configurations not made by `--setup`."""
    found = []
    inside = False
    for number, line in enumerate(text.split(u'\n'), 1):
        stripped = line.strip()
        if stripped == BLOCK_START:
            inside = True
        elif stripped == BLOCK_END:
            inside = False
        elif not inside and not stripped.startswith(u'#') \
                and u'thefuck' in stripped and u'--alias' in stripped:
            found.append(number)
    return found


# --------------------------------------------------------------------------
# Windows: user PATH (HKCU\Environment) and the cmd.exe wrapper folder


def _norm_dir(path):
    return os.path.normcase(os.path.normpath(
        os.path.expandvars(path.strip().strip('"')))).rstrip('\\/')


def _broadcast_environment_change():
    """Tells Explorer (and so new terminals) that the environment changed."""
    try:
        import ctypes
        from ctypes import wintypes
        result = wintypes.DWORD()
        ctypes.windll.user32.SendMessageTimeoutW(
            0xFFFF, 0x001A, 0, u'Environment', 0x0002, 5000,
            ctypes.byref(result))
    except Exception:
        pass


def _update_user_path(directory, add, prepend=False):
    """Adds/removes `directory` to/from the user `PATH` (persistent).

    Returns `True` when the registry changed.

    """
    import winreg

    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment', 0,
                        winreg.KEY_READ | winreg.KEY_WRITE) as key:
        try:
            value, value_type = winreg.QueryValueEx(key, 'Path')
        except OSError:
            value, value_type = u'', winreg.REG_EXPAND_SZ
        if value_type not in (winreg.REG_SZ, winreg.REG_EXPAND_SZ):
            raise SetupError(u'unexpected type of the user PATH in the '
                             u'registry, add {} to PATH by hand'
                             .format(directory))

        entries = [entry for entry in value.split(u';') if entry.strip()]
        target = _norm_dir(directory)
        present = [entry for entry in entries if _norm_dir(entry) == target]

        if add and present:
            return False
        if not add and not present:
            return False

        if add:
            entries = [directory] + entries if prepend \
                else entries + [directory]
        else:
            entries = [entry for entry in entries
                       if _norm_dir(entry) != target]

        winreg.SetValueEx(key, 'Path', 0, value_type, u';'.join(entries))

    _broadcast_environment_change()
    return True


def _add_to_current_path(directory, prepend=False):
    """So checks made by this process see the change."""
    entries = os.environ.get('PATH', '').split(os.pathsep)
    if _norm_dir(directory) not in [_norm_dir(e) for e in entries if e]:
        entries = [directory] + entries if prepend else entries + [directory]
        os.environ['PATH'] = os.pathsep.join(entries)


def get_wrapper_dir():
    """Folder for the `cmd.exe` wrappers: `%LOCALAPPDATA%\\thefuck\\bin`."""
    base = os.environ.get('LOCALAPPDATA') \
        or os.path.join(os.path.expanduser('~'), 'AppData', 'Local')
    return os.path.join(base, 'thefuck', 'bin')


def is_wrapper(path):
    try:
        with open(path, 'rb') as file_:
            head = file_.read(512)
    except (IOError, OSError):
        return False
    return WRAPPER_MARK.encode('ascii') in head


# --------------------------------------------------------------------------
# Targets: one per shell


class ProfileTarget(object):
    """A shell that runs a startup script where we keep our block."""

    def __init__(self, name, path, body, reload):
        self.name = name
        self._path = path
        self._body = body
        self.reload = reload

    @property
    def path(self):
        return _expand(self._path)

    def install(self, alias, assume_yes):
        path = self.path
        text, encoding, newline = read_text(path)
        new_text = add_block(text, self._body(alias))
        if new_text != text:
            write_text(path, new_text, encoding, newline)

        old_lines = find_old_setup(new_text)
        if old_lines:
            logs.warn(u'{} has an older thefuck configuration (line {}), '
                      u'you can delete it: `{}` is configured by the block '
                      u'at the end of the file.'.format(
                          path, ', '.join(str(n) for n in old_lines), alias))
        return path

    def uninstall(self):
        path = self.path
        if not os.path.isfile(path):
            return None
        text, encoding, newline = read_text(path)
        new_text = remove_block(text)
        if new_text == text:
            return None
        write_text(path, new_text, encoding, newline)
        return path


class PowershellTarget(ProfileTarget):
    """PowerShell loads `$PROFILE.CurrentUserAllHosts` (`profile.ps1`) in
    every host: console, Windows Terminal, VS Code, ISE..."""

    def __init__(self, executable, name):
        super(PowershellTarget, self).__init__(
            name=name, path=None, body=Powershell().app_alias,
            reload=u'. $PROFILE.CurrentUserAllHosts')
        self.executable = executable
        self._profile = None

    def run(self, script, timeout=60):
        encoded = base64.b64encode(script.encode('utf-16-le')).decode('ascii')
        try:
            output = subprocess.check_output(
                [self.executable, '-NoLogo', '-NoProfile', '-NonInteractive',
                 '-EncodedCommand', encoded],
                stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=timeout)
        except (OSError, subprocess.SubprocessError):
            return None
        return output.decode('ascii', errors='replace').strip()

    @property
    def path(self):
        if self._profile is None:
            self._profile = self._find_profile()
        return self._profile

    def _find_profile(self):
        # Asking PowerShell handles Documents redirected to OneDrive and
        # non-ASCII user names (hence base64).
        output = self.run(u'[Convert]::ToBase64String([Text.Encoding]::UTF8'
                          u'.GetBytes($PROFILE.CurrentUserAllHosts))')
        if output:
            try:
                path = base64.b64decode(output.split()[-1]).decode('utf-8')
                if path.strip():
                    return path.strip()
            except (ValueError, UnicodeDecodeError):
                pass

        if IS_WINDOWS:
            folder = 'WindowsPowerShell' if self.executable == 'powershell' \
                else 'PowerShell'
            return os.path.join(os.path.expanduser('~'), 'Documents', folder,
                                'profile.ps1')
        return _expand('~/.config/powershell/profile.ps1')

    def install(self, alias, assume_yes):
        path = super(PowershellTarget, self).install(alias, assume_yes)
        if IS_WINDOWS:
            self._check_execution_policy(assume_yes)
        return path

    def _check_execution_policy(self, assume_yes):
        """With the default `Restricted` policy of Windows PowerShell the
        profile (so the alias) is silently never loaded."""
        policy = (self.run(u'Get-ExecutionPolicy') or u'').strip().lower()
        if policy == 'allsigned':
            logs.warn(u'{}: the execution policy is AllSigned, the profile '
                      u'{} must be signed to be loaded.'.format(
                          self.name, self.path))
            return
        if policy != 'restricted':
            return

        command = (u'Set-ExecutionPolicy -Scope CurrentUser '
                   u'-ExecutionPolicy RemoteSigned -Force')
        print(u'{}: running scripts is disabled (execution policy '
              u'"Restricted"), so the profile with the alias would never be '
              u'loaded.'.format(self.name))
        if _confirm(u'Allow local scripts for your user only '
                    u'(RemoteSigned, the default of PowerShell 7)?',
                    assume_yes, default=True):
            self.run(command)
            policy = (self.run(u'Get-ExecutionPolicy') or u'').lower()
            if policy == 'restricted':
                logs.warn(u'{}: the execution policy is enforced by your '
                          u'organization (Group Policy), the alias can\'t be '
                          u'loaded.'.format(self.name))
            else:
                print(u'{}: execution policy set to RemoteSigned for your '
                      u'user.'.format(self.name))
        else:
            logs.warn(u'{}: the alias will work after you run: {}'.format(
                self.name, command))


class CmdTarget(object):
    """`<alias>.cmd` in `%LOCALAPPDATA%\\thefuck\\bin`, added to the user
    `PATH` so every new Command Prompt finds it."""
    name = u'Command Prompt (cmd)'
    reload = u'open a new Command Prompt window'

    def __init__(self, directory=None):
        self.directory = directory or get_wrapper_dir()

    def _remove_wrappers(self):
        removed = []
        if not os.path.isdir(self.directory):
            return removed
        for file_name in os.listdir(self.directory):
            path = os.path.join(self.directory, file_name)
            if file_name.lower().endswith('.cmd') and is_wrapper(path):
                os.remove(path)
                removed.append(path)
        return removed

    def install(self, alias, assume_yes):
        if not os.path.isdir(self.directory):
            os.makedirs(self.directory)
        self._remove_wrappers()

        path = os.path.join(self.directory, alias + '.cmd')
        with open(path, 'wb') as wrapper:
            wrapper.write(Cmd().app_alias(alias).encode('ascii'))

        # Prepended: wins over old `fuck.bat`/`fuck.exe` in the user PATH.
        if IS_WINDOWS:
            _update_user_path(self.directory, add=True, prepend=True)
        _add_to_current_path(self.directory, prepend=True)
        return path

    def uninstall(self):
        removed = self._remove_wrappers()
        if os.path.isdir(self.directory) and not os.listdir(self.directory):
            os.rmdir(self.directory)
            parent = os.path.dirname(self.directory)
            if not os.listdir(parent):
                os.rmdir(parent)
        path_changed = IS_WINDOWS and \
            _update_user_path(self.directory, add=False)
        if removed or path_changed:
            return u', '.join(removed) or self.directory
        return None


def _has_git_bash():
    git = _which('git')
    if not git:
        return False
    git_root = os.path.dirname(os.path.dirname(git))
    return os.path.isfile(os.path.join(git_root, 'bin', 'bash.exe'))


def _posix_target(name, path, eval_line, reload):
    return ProfileTarget(name=name, path=path,
                         body=lambda alias: eval_line.format(alias=alias),
                         reload=reload)


def _bash_target():
    path = Bash().how_to_configure().path
    return _posix_target(u'Bash', path,
                         u'eval "$(thefuck --alias {alias})"',
                         u'source {}'.format(path))


def _zsh_target():
    path = os.path.join(os.environ.get('ZDOTDIR', '~'), '.zshrc')
    return _posix_target(u'Zsh', path,
                         u'eval "$(thefuck --alias {alias})"',
                         u'source {}'.format(path))


def _fish_target():
    config_home = os.environ.get('XDG_CONFIG_HOME', '~/.config')
    path = os.path.join(config_home, 'fish', 'config.fish')
    return _posix_target(u'Fish', path,
                         u'thefuck --alias {alias} | source',
                         u'source {}'.format(path))


def get_targets(for_uninstall=False):
    """Shells to configure: the installed ones (or, to uninstall, every one
    that may have been configured)."""
    def exists(path):
        return os.path.isfile(_expand(path))

    targets = []
    if IS_WINDOWS:
        targets.append(CmdTarget())
        if for_uninstall or _which('powershell'):
            targets.append(PowershellTarget('powershell',
                                            u'Windows PowerShell'))
        if for_uninstall or _which('pwsh'):
            targets.append(PowershellTarget('pwsh', u'PowerShell 7+'))
        if for_uninstall or _has_git_bash() or exists('~/.bashrc'):
            targets.append(_posix_target(u'Git Bash', '~/.bashrc',
                                         u'eval "$(thefuck --alias {alias})"',
                                         u'source ~/.bashrc'))
        return targets

    login_shell = os.path.basename(os.environ.get('SHELL', ''))
    current = type(current_shell).__name__.lower()

    bash = _bash_target()
    if for_uninstall or exists(bash.path) or login_shell == 'bash' \
            or current == 'bash':
        targets.append(bash)

    zsh = _zsh_target()
    if for_uninstall or exists(zsh.path) or login_shell == 'zsh' \
            or current == 'zsh':
        targets.append(zsh)

    fish = _fish_target()
    if for_uninstall or exists(fish.path) or _which('fish'):
        targets.append(fish)

    if for_uninstall or _which('pwsh'):
        targets.append(PowershellTarget('pwsh', u'PowerShell'))

    return targets


# --------------------------------------------------------------------------
# Checks


def validate_alias(alias):
    """Returns why `alias` can't be used, or `None`."""
    if not _ALIAS_RE.match(alias):
        return (u'use up to 32 letters, digits, "-" or "_", starting with a '
                u'letter')
    builtins = set(Generic().get_builtin_commands()
                   + Cmd().get_builtin_commands()
                   + Powershell().get_builtin_commands())
    if alias.lower() == 'thefuck' or alias.lower() in builtins:
        return u'it is already a shell or thefuck command'
    return None


def find_conflict(alias):
    """An existing program called like the alias, which it would hide."""
    found = _which(alias)
    if not found:
        return None
    if IS_WINDOWS and (is_wrapper(found) or _norm_dir(
            os.path.dirname(found)) == _norm_dir(get_wrapper_dir())):
        return None
    if _is_thefuck_script(found):
        return None
    return found


def _is_thefuck_script(path):
    """Old `fuck` scripts made by thefuck itself (pip entry point or the
    `fuck.bat`/`fuck.ps1` of older Windows versions)."""
    try:
        with open(path, 'rb') as file_:
            content = file_.read(1024 * 1024)
    except (IOError, OSError):
        return False
    return b'thefuck' in content


def _scripts_dirs():
    """Folders where pip may have put the `thefuck` executable."""
    dirs = [sysconfig.get_path('scripts')]
    try:
        scheme = sysconfig.get_preferred_scheme('user')
    except AttributeError:  # Python < 3.10
        scheme = 'nt_user' if os.name == 'nt' else 'posix_user'
    try:
        dirs.append(sysconfig.get_path('scripts', scheme))
    except KeyError:
        pass
    if sys.argv and sys.argv[0]:
        dirs.append(os.path.dirname(os.path.abspath(sys.argv[0])))
    return [d for d in dirs if d]


def find_thefuck_dir():
    """Returns `(folder of the thefuck executable, is it in PATH)`."""
    found = _which('thefuck')
    if found:
        return os.path.dirname(found), True
    names = ['thefuck.exe', 'thefuck-script.py'] if IS_WINDOWS \
        else ['thefuck']
    for directory in _scripts_dirs():
        for name in names:
            if os.path.isfile(os.path.join(directory, name)):
                return directory, False
    return None, False


def _ensure_thefuck_in_path():
    directory, in_path = find_thefuck_dir()
    if in_path:
        return
    if directory is None:
        logs.warn(u'`thefuck` is not in PATH and I could not find it: the '
                  u'alias needs it, reinstall with `pip install --user .`')
    elif IS_WINDOWS:
        try:
            _update_user_path(directory, add=True)
        except Exception as e:
            logs.warn(u'Could not add {} to PATH ({}), please add it by '
                      u'hand: the alias needs `thefuck`.'.format(directory, e))
            return
        _add_to_current_path(directory)
        print(u'Added {} (where `thefuck` is installed) to your PATH.'
              .format(directory))
    else:
        logs.warn(u'`thefuck` is in {0} that is not in PATH, add '
                  u'`export PATH="{0}:$PATH"` to your shell config.'
                  .format(directory))


def find_other_commands(alias, path=None, wrapper_dir=None):
    """Other `<alias>.exe/.bat/.cmd/...` in `PATH`: in a new cmd window the
    system PATH comes before the user one, so they may win over our
    wrapper (e.g. the `fuck.bat` of older thefuck versions)."""
    path = os.environ.get('PATH', '') if path is None else path
    ours = _norm_dir(wrapper_dir or get_wrapper_dir())
    extensions = (os.environ.get('PATHEXT') or '.COM;.EXE;.BAT;.CMD') \
        .split(';')
    found = []
    for directory in path.split(os.pathsep):
        if not directory.strip() or _norm_dir(directory) == ours:
            continue
        for extension in extensions:
            candidate = os.path.join(directory.strip().strip('"'),
                                     alias + extension.lower())
            if os.path.isfile(candidate) and candidate not in found:
                found.append(candidate)
    return found


def _check_shadowing(alias, assume_yes):
    for found in find_other_commands(alias):
        if _is_thefuck_script(found) and _confirm(
                u'{} is left over from an older thefuck and may run instead '
                u'of the new `{}` in cmd. Delete it?'.format(found, alias),
                assume_yes, default=True):
            try:
                os.remove(found)
                continue
            except OSError as e:
                logs.warn(u'Could not delete {}: {}'.format(found, e))
        logs.warn(u'{} may run instead of `{}` in cmd if its folder comes '
                  u'first in PATH, rename or delete it if that happens.'
                  .format(found, alias))


def _current_shell_hint(results):
    """How to use the alias right away in the terminal running setup."""
    name = type(current_shell).__name__
    for target, ok, _ in results:
        if not ok:
            continue
        if name == 'Powershell' and isinstance(target, PowershellTarget):
            return target.reload
        if name == 'Cmd' and isinstance(target, CmdTarget):
            return target.reload
        if name in ('Bash', 'Zsh', 'Fish') and target.name in (
                name, u'Git Bash'):
            return target.reload
    return None


# --------------------------------------------------------------------------
# Entry points


def setup(known_args):
    settings.init(known_args)
    assume_yes = bool(getattr(known_args, 'yes', False))
    alias = resolve_alias_name(known_args.setup)

    error = validate_alias(alias)
    if error:
        logs.failed(u'Can\'t use "{}": {}.'.format(alias, error))
        return 1

    conflict = find_conflict(alias)
    if conflict and not _confirm(
            u'`{}` is already a program ({}), the alias will hide it. '
            u'Continue?'.format(alias, conflict), assume_yes, default=False):
        return 1

    print(u'Setting up {} in every shell...'.format(_bold(alias)))
    results = []
    for target in get_targets():
        try:
            detail = target.install(alias, assume_yes)
            results.append((target, True, detail))
        except Exception as e:
            results.append((target, False, u'{}'.format(e)))

    for target, ok, detail in results:
        _print_status(ok, target.name, detail)

    if not any(ok for _, ok, _ in results):
        logs.failed(u'No shell could be configured.')
        return 1

    settings.save_setting('alias', alias)
    _ensure_thefuck_in_path()
    if IS_WINDOWS:
        _check_shadowing(alias, assume_yes)

    print(u'\nDone! Open a new terminal, and after a command fails just '
          u'type {}.'.format(_bold(alias)))
    hint = _current_shell_hint(results)
    if hint:
        print(u'To use it in this terminal right now: {}'.format(
            _bold(hint)))
    print(u'Change the word any time with {}, remove everything with {}.'
          .format(_bold(u'thefuck --setup <word>'),
                  _bold(u'thefuck --uninstall')))
    return 0


def uninstall(known_args):
    settings.init(known_args)
    print(u'Removing thefuck from every shell...')
    failed = False
    removed_any = False
    for target in get_targets(for_uninstall=True):
        try:
            detail = target.uninstall()
        except Exception as e:
            failed = True
            _print_status(False, target.name, u'{}'.format(e))
            continue
        if detail:
            removed_any = True
            _print_status(True, target.name, u'removed from {}'.format(
                detail))

    if not removed_any and not failed:
        print(u'Nothing to remove.')
    print(u'Restart your terminals to apply. To remove the program too: '
          u'{}'.format(_bold(u'pip uninstall thefuck')))
    return 1 if failed else 0

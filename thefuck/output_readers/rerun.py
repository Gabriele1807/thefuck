import os
import six
from subprocess import Popen, PIPE, STDOUT
from psutil import AccessDenied, Process, TimeoutExpired
from .. import logs
from ..conf import settings
from ..system import get_console_encoding


def _kill_process(proc):
    """Tries to kill the process otherwise just logs a debug message, the
    process will be killed when thefuck terminates.

    :type proc: Process

    """
    try:
        proc.kill()
    except AccessDenied:
        logs.debug(u'Rerun: process PID {} ({}) could not be terminated'.format(
            proc.pid, proc.exe()))


def _wait_output(popen, is_slow):
    """Returns `True` if we can get output of the command in the
    `settings.wait_command` time.

    Command will be killed if it wasn't finished in the time.

    :type popen: Popen
    :rtype: bool

    """
    proc = Process(popen.pid)
    try:
        proc.wait(settings.wait_slow_command if is_slow
                  else settings.wait_command)
        return True
    except TimeoutExpired:
        for child in proc.children(recursive=True):
            _kill_process(child)
        _kill_process(proc)
        return False


def _decode(output):
    """Native Windows programs write to pipes using the console code page
    (e.g. `cp850`), not UTF-8."""
    try:
        return output.decode('utf-8')
    except UnicodeDecodeError:
        encoding = get_console_encoding()
        if encoding:
            try:
                return output.decode(encoding, errors='replace')
            except LookupError:
                pass
        return output.decode('utf-8', errors='replace')


def _is_slow(expanded):
    from ..shells import shell

    try:
        parts = shell.split_command(expanded)
    except Exception:
        parts = expanded.split()
    return bool(parts) and parts[0] in settings.slow_commands


def get_output(script, expanded):
    """Runs the script and obtains stdin/stderr.

    :type script: str
    :type expanded: str
    :rtype: str | None

    """
    env = dict(os.environ)
    env.update(settings.env)

    from ..shells import shell

    is_slow = _is_slow(expanded)
    args, use_shell = shell.get_rerun_args(expanded)
    if six.PY2 and use_shell:
        args = args.encode('utf-8')

    with logs.debug_time(u'Call: {}; with env: {}; is slow: {}'.format(
            script, env, is_slow)):
        result = Popen(args, shell=use_shell, stdin=PIPE,
                       stdout=PIPE, stderr=STDOUT, env=env)
        if _wait_output(result, is_slow):
            output = _decode(result.stdout.read())
            logs.debug(u'Received output: {}'.format(output))
            return output
        else:
            logs.debug(u'Execution timed out!')
            return None

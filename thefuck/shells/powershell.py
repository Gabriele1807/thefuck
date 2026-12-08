import base64
import os
import shlex
from subprocess import Popen, PIPE
from ..const import ARGUMENT_PLACEHOLDER
from ..utils import DEVNULL
from .generic import Generic


def split_without_escapes(command):
    """Splits a command like `shlex` does but keeps backslashes, so
    Windows paths (`cd C:\\Users`) survive."""
    lexer = shlex.shlex(command, posix=True)
    lexer.whitespace_split = True
    lexer.escape = ''
    lexer.commenters = ''
    try:
        return list(lexer)
    except ValueError:
        return command.split()


class Powershell(Generic):
    friendly_name = 'PowerShell'

    @property
    def executable(self):
        """`pwsh` (PowerShell 7+) or `powershell` (Windows PowerShell)."""
        if os.environ.get('TF_SHELL') == 'pwsh' or os.name != 'nt':
            return 'pwsh'
        return 'powershell'

    def app_alias(self, alias_name):
        # `[datetime]::Now` and not `Get-Date` for Add-History: Windows
        # PowerShell 5.1 rejects dates wrapped in a PSObject.
        # Plain ASCII on purpose: Windows PowerShell 5.1 reads profiles
        # without BOM using the ANSI code page. Every statement ends with `;`
        # because `iex "$(thefuck --alias)"` joins the lines with spaces.
        return u'''function {name} {{
    $tfHistory = (Get-History -Count 1).CommandLine;
    if ([string]::IsNullOrWhiteSpace($tfHistory)) {{
        Write-Host 'Nothing to fix: no previous command in this session.';
        return;
    }};
    $tfSaved = @($env:TF_ALIAS, $env:TF_SHELL, $env:TF_HISTORY, $env:PYTHONIOENCODING);
    $tfEncoding = [Console]::OutputEncoding;
    $env:TF_ALIAS = '{name}';
    $env:TF_SHELL = if ($PSVersionTable.PSEdition -eq 'Core') {{ 'pwsh' }} else {{ 'powershell' }};
    $env:TF_HISTORY = $tfHistory;
    $env:PYTHONIOENCODING = 'utf-8';
    try {{
        try {{ [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false; }} catch {{ }};
        $tfCommand = (thefuck {placeholder} @args) -join "`n";
    }} finally {{
        try {{ [Console]::OutputEncoding = $tfEncoding; }} catch {{ }};
        $env:TF_ALIAS = $tfSaved[0];
        $env:TF_SHELL = $tfSaved[1];
        $env:TF_HISTORY = $tfSaved[2];
        $env:PYTHONIOENCODING = $tfSaved[3];
        [Console]::ResetColor();
    }};
    if (-not [string]::IsNullOrWhiteSpace($tfCommand)) {{
        try {{ [Microsoft.PowerShell.PSConsoleReadLine]::AddToHistory($tfCommand); }} catch {{ }};
        $tfStart = [datetime]::Now;
        try {{
            Invoke-Expression $tfCommand;
        }} finally {{
            try {{
                Add-History -ErrorAction Stop -InputObject ([pscustomobject]@{{ CommandLine = $tfCommand; ExecutionStatus = [System.Management.Automation.Runspaces.PipelineState]::Completed; StartExecutionTime = $tfStart; EndExecutionTime = [datetime]::Now }});
            }} catch {{ }};
        }};
    }};
}};
'''.format(name=alias_name, placeholder=ARGUMENT_PLACEHOLDER)

    def and_(self, *commands):
        # `&&` only exists since PowerShell 7, this works everywhere:
        # a; if ($?) { b; if ($?) { c } }
        result = commands[-1]
        for command in reversed(commands[:-1]):
            result = u'{}; if ($?) {{ {} }}'.format(command, result)
        return result

    def or_(self, *commands):
        result = commands[-1]
        for command in reversed(commands[:-1]):
            result = u'{}; if (-not $?) {{ {} }}'.format(command, result)
        return result

    def split_command(self, command):
        return split_without_escapes(command)

    def quote(self, s):
        if s and all(c.isalnum() or c in '-_./\\:=+,@' for c in s):
            return s
        return u"'{}'".format(s.replace(u"'", u"''"))

    def get_rerun_args(self, script):
        # `-EncodedCommand` avoids every quoting issue of the command line.
        encoded = base64.b64encode(script.encode('utf-16-le')).decode('ascii')
        return [self.executable, '-NoLogo', '-NoProfile', '-NonInteractive',
                '-EncodedCommand', encoded], False

    def get_builtin_commands(self):
        return ['cd', 'chdir', 'cls', 'clear', 'copy', 'cp', 'del', 'dir',
                'echo', 'erase', 'exit', 'gci', 'gc', 'gl', 'kill', 'ls',
                'md', 'mkdir', 'move', 'mv', 'popd', 'ps', 'pushd', 'pwd',
                'rd', 'ren', 'rm', 'rmdir', 'set', 'sl', 'type', 'where']

    def how_to_configure(self):
        # Configured by `thefuck --setup`, see `logs.how_to_configure_alias`.
        return None

    def _get_version(self):
        """Returns the version of the current shell"""
        try:
            proc = Popen(
                ['powershell.exe', '$PSVersionTable.PSVersion'],
                stdout=PIPE,
                stderr=DEVNULL)
            version = proc.stdout.read().decode('utf-8').rstrip().split('\n')
            return '.'.join(version[-1].split())
        except IOError:
            proc = Popen(['pwsh', '--version'], stdout=PIPE, stderr=DEVNULL)
            return proc.stdout.read().decode('utf-8').split()[-1]

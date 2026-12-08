# Installs The Fuck (Windows-friendly fork) for the current user and sets it
# up in every shell: cmd, Windows PowerShell, PowerShell 7 and Git Bash.
#
#   irm https://raw.githubusercontent.com/Gabriele1807/thefuck/master/install.ps1 | iex
#
# Use your own word instead of `fuck`:
#
#   $env:THEFUCK_ALIAS = 'bro'; irm https://raw.githubusercontent.com/Gabriele1807/thefuck/master/install.ps1 | iex
#
# Optional: $env:THEFUCK_SOURCE to install from another URL or a local folder.
# No administrator rights needed.

& {
    # Not 'Stop': in Windows PowerShell 5.1 it turns any line that pip
    # writes to stderr (even a warning) into a fatal error.
    $ErrorActionPreference = 'Continue'

    $source = $env:THEFUCK_SOURCE
    if (-not $source) {
        $source = 'https://github.com/Gabriele1807/thefuck/archive/refs/heads/master.zip'
    }
    $alias = $env:THEFUCK_ALIAS

    # `py` (the Python launcher) first: the `python.exe` in WindowsApps may
    # only be a shortcut to the Microsoft Store.
    $candidates = @(
        @{ Exe = 'py'; Args = @('-3') },
        @{ Exe = 'python'; Args = @() },
        @{ Exe = 'python3'; Args = @() }
    )
    $python = $null
    foreach ($candidate in $candidates) {
        if (-not (Get-Command $candidate.Exe -CommandType Application -ErrorAction SilentlyContinue)) { continue }
        try {
            $ok = & $candidate.Exe @($candidate.Args) -c 'import sys; print(sys.version_info >= (3, 7))' 2>$null
            if ($LASTEXITCODE -eq 0 -and "$ok".Trim() -eq 'True') {
                $python = $candidate
                break
            }
        } catch { }
    }

    if (-not $python) {
        Write-Host 'Python 3.7+ was not found.' -ForegroundColor Red
        Write-Host 'Install it from https://www.python.org/downloads/ (tick "Add python.exe to PATH")'
        Write-Host 'or with: winget install Python.Python.3.13 -- then run this script again in a new window.'
        return
    }

    Write-Host "Installing The Fuck from $source ..." -ForegroundColor Cyan
    & $python.Exe @($python.Args) -m pip install --user --upgrade --disable-pip-version-check $source
    if ($LASTEXITCODE -ne 0) {
        Write-Host 'pip install failed, see the errors above.' -ForegroundColor Red
        return
    }

    Write-Host ''
    Write-Host 'Configuring your shells ...' -ForegroundColor Cyan
    $setup = @('-m', 'thefuck', '--setup')
    if ($alias) { $setup += $alias }
    # -y answers yes to the questions, e.g. allowing local scripts for this
    # user when PowerShell has them disabled (otherwise the profile with the
    # alias would never be loaded).
    $setup += '-y'
    & $python.Exe @($python.Args) @setup
}

# -*- coding: utf-8 -*-
"""Dictionaries used by the `typo_dictionary` rule.

Each tool lists its real sub-commands, so anything else is a typo. The
`*_TYPOS` maps are for the typos people make most often (they win over the
similarity search). Words here are case-sensitive, lowercase as typed.

To add a word, append it to the right list or map. Keep the lists to words
the tool really accepts, otherwise valid commands could be "corrected".

"""

# ------------------------------------------------------------------ commands

# First word of the command: the program itself, or a Windows built-in
# that is not an executable on PATH (so the normal `no_command` rule can't
# see it).
COMMAND_TYPOS = {
    # git / node family
    'gti': 'git', 'gitt': 'git', 'gir': 'git', 'igt': 'git',
    'nmp': 'npm', 'nop': 'npm', 'npmm': 'npm', 'mpn': 'npm',
    'ndoe': 'node', 'nodd': 'node', 'noed': 'node', 'nodee': 'node',
    'yran': 'yarn', 'yarnn': 'yarn', 'yanr': 'yarn',
    'pnmp': 'pnpm', 'pnpmm': 'pnpm',
    'dcoker': 'docker', 'dokcer': 'docker', 'dockr': 'docker',
    'doker': 'docker', 'dokcr': 'docker',
    'pyhton': 'python', 'pytohn': 'python', 'pyton': 'python',
    'pythno': 'python', 'pthon': 'python',
    'pyhton3': 'python3', 'pytohn3': 'python3',
    'piip': 'pip', 'ppi': 'pip',
    'wiget': 'winget', 'wingete': 'winget',
    # Windows cmd built-ins
    'dri': 'dir', 'dirr': 'dir', 'diir': 'dir',
    'clr': 'cls', 'clss': 'cls', 'claer': 'cls',
    'ipconfg': 'ipconfig', 'ipconifg': 'ipconfig', 'ipcofnig': 'ipconfig',
    'notpad': 'notepad', 'nootpad': 'notepad', 'notepd': 'notepad',
    'exlporer': 'explorer', 'explorre': 'explorer', 'expolrer': 'explorer',
    'powershel': 'powershell', 'powrshell': 'powershell', 'powershll': 'powershell',
    'copi': 'copy', 'coyp': 'copy', 'cpoy': 'copy',
    'tyep': 'type', 'typee': 'type',
    'ecoh': 'echo', 'ecgo': 'echo',
    'mkdri': 'mkdir', 'mkidr': 'mkdir', 'mdkir': 'mkdir',
    'taskkil': 'taskkill', 'taskikll': 'taskkill', 'taskkll': 'taskkill',
}

# Whole-command typos that are not a single word fix.
WHOLE_COMMAND_TYPOS = {
    'cd..': 'cd ..',
    'cd...': 'cd ..\\..',
}

# ------------------------------------------------------ tools and sub-commands

GIT = [
    'add', 'am', 'annotate', 'apply', 'archive', 'bisect', 'blame', 'branch',
    'bundle', 'cat-file', 'checkout', 'cherry', 'cherry-pick', 'citool',
    'clean', 'clone', 'commit', 'config', 'count-objects', 'describe', 'diff',
    'difftool', 'fetch', 'format-patch', 'fsck', 'gc', 'grep', 'gui', 'help',
    'init', 'log', 'ls-files', 'ls-remote', 'ls-tree', 'merge', 'mergetool',
    'mv', 'notes', 'pull', 'push', 'range-diff', 'rebase', 'reflog', 'remote',
    'repack', 'replace', 'reset', 'restore', 'revert', 'rev-parse', 'rm',
    'shortlog', 'show', 'show-branch', 'sparse-checkout', 'stash', 'status',
    'submodule', 'switch', 'tag', 'worktree', 'write-tree', 'whatchanged',
    'maintenance', 'lfs', 'hash-object', 'prune', 'update-index',
    'update-ref', 'var', 'version', 'bugreport', 'diagnose', 'filter-branch',
    'subtree',
]

NPM = [
    'access', 'add', 'adduser', 'audit', 'bugs', 'cache', 'ci', 'completion',
    'config', 'dedupe', 'deprecate', 'diff', 'dist-tag', 'docs', 'doctor',
    'edit', 'exec', 'explain', 'explore', 'find-dupes', 'fund', 'get', 'help',
    'help-search', 'hook', 'info', 'init', 'install', 'install-ci-test',
    'install-test', 'link', 'login', 'logout', 'ls', 'org', 'outdated', 'owner',
    'pack', 'ping', 'pkg', 'prefix', 'profile', 'prune', 'publish', 'query',
    'rebuild', 'repo', 'restart', 'root', 'run', 'run-script', 'sbom', 'search',
    'set', 'shrinkwrap', 'star', 'stars', 'start', 'stop', 'team', 'test',
    'token', 'uninstall', 'unpublish', 'unstar', 'update', 'version', 'view',
    'whoami', 'x', 'create', 'i', 'it', 'ln', 'rm', 'r', 'un', 'up', 't',
    'tst',
]

YARN = [
    'access', 'add', 'audit', 'autoclean', 'bin', 'cache', 'check', 'config',
    'create', 'exec', 'generate-lock-entry', 'global', 'help', 'import', 'info',
    'init', 'install', 'licenses', 'link', 'list', 'login', 'logout', 'node',
    'outdated', 'owner', 'pack', 'policies', 'publish', 'remove', 'run',
    'tag', 'team', 'unlink', 'upgrade', 'upgrade-interactive', 'version',
    'versions', 'why', 'workspace', 'workspaces', 'build', 'dev', 'start',
    'test', 'serve', 'lint',
]

PNPM = [
    'add', 'audit', 'approve-builds', 'bin', 'cache', 'config', 'create',
    'dedupe', 'deploy', 'dlx', 'env', 'exec', 'fetch', 'import', 'init',
    'install', 'install-test', 'link', 'list', 'ls', 'licenses', 'outdated',
    'pack', 'patch', 'prune', 'publish', 'rebuild', 'remove', 'rm', 'root',
    'run', 'self-update', 'setup', 'start', 'store', 'stop', 'test', 'uninstall',
    'unlink', 'up', 'update', 'why', 'i', 'dev', 'build', 'lint',
]

DOCKER = [
    'attach', 'build', 'builder', 'buildx', 'commit', 'compose', 'container',
    'context', 'cp', 'create', 'diff', 'events', 'exec', 'export', 'history',
    'image', 'images', 'import', 'info', 'inspect', 'kill', 'load', 'login',
    'logout', 'logs', 'manifest', 'network', 'node', 'pause', 'plugin', 'port',
    'ps', 'pull', 'push', 'rename', 'restart', 'rm', 'rmi', 'run', 'save',
    'search', 'secret', 'service', 'stack', 'start', 'stats', 'stop', 'swarm',
    'system', 'tag', 'top', 'trust', 'unpause', 'update', 'version', 'volume',
    'wait', 'scout', 'sbom', 'init',
]

PIP = [
    'cache', 'check', 'config', 'debug', 'download', 'freeze', 'hash', 'help',
    'index', 'inspect', 'install', 'list', 'show', 'search', 'uninstall',
    'wheel', 'lock',
]

WINGET = [
    'install', 'uninstall', 'search', 'show', 'upgrade', 'list', 'source',
    'settings', 'export', 'import', 'validate', 'hash', 'pin', 'configure',
    'repair', 'download', 'features', 'news',
]

TOOLS = {
    'git': GIT,
    'npm': NPM,
    'yarn': YARN,
    'pnpm': PNPM,
    'docker': DOCKER,
    'pip': PIP,
    'winget': WINGET,
}

# --------------------------------------------------------- sub-command typos

SUBCOMMAND_TYPOS = {
    'git': {
        'stauts': 'status', 'statsu': 'status', 'sttus': 'status',
        'staus': 'status', 'stat': 'status', 'stats': 'status',
        'brnach': 'branch', 'bracnh': 'branch', 'brnch': 'branch',
        'branc': 'branch', 'brach': 'branch', 'bransh': 'branch',
        'comit': 'commit', 'commti': 'commit', 'commmit': 'commit',
        'commiit': 'commit', 'cmmit': 'commit', 'cmomit': 'commit',
        'chekout': 'checkout', 'checkot': 'checkout', 'chackout': 'checkout',
        'chekcout': 'checkout', 'checout': 'checkout', 'chechout': 'checkout',
        'psuh': 'push', 'puhs': 'push', 'pussh': 'push', 'psh': 'push',
        'pish': 'push', 'ptush': 'push',
        'pul': 'pull', 'pulll': 'pull', 'puill': 'pull', 'ppull': 'pull',
        'fecth': 'fetch', 'feth': 'fetch', 'ftech': 'fetch', 'fetc': 'fetch',
        'merg': 'merge', 'mrege': 'merge', 'meger': 'merge', 'megre': 'merge',
        'rebsae': 'rebase', 'rebas': 'rebase', 'rebaes': 'rebase',
        'dif': 'diff', 'dfif': 'diff', 'difff': 'diff', 'dff': 'diff',
        'lgo': 'log', 'logg': 'log', 'lgg': 'log', 'loog': 'log',
        'aad': 'add', 'ad': 'add', 'adk': 'add',
        'stahs': 'stash', 'stsah': 'stash', 'statsh': 'stash',
        'rset': 'reset', 'reste': 'reset', 'resett': 'reset', 'rest': 'reset',
        'clon': 'clone', 'cloen': 'clone', 'clnoe': 'clone', 'clome': 'clone',
        'remtoe': 'remote', 'remoet': 'remote', 'remot': 'remote',
        'tagg': 'tag', 'taag': 'tag',
        'swtich': 'switch', 'swith': 'switch', 'swtch': 'switch',
        'resotre': 'restore', 'restroe': 'restore', 'restor': 'restore',
        'shwo': 'show', 'sshow': 'show', 'sho': 'show',
        'cerry': 'cherry', 'cherr': 'cherry',
        'bisct': 'bisect', 'blme': 'blame', 'bleam': 'blame',
        'rbase': 'rebase', 'revret': 'revert', 'reverrt': 'revert',
        'fetchh': 'fetch', 'pushh': 'push', 'committ': 'commit',
    },
    'npm': {
        'isntall': 'install', 'instal': 'install', 'intsall': 'install',
        'insatll': 'install', 'istall': 'install', 'intall': 'install',
        'insall': 'install', 'installl': 'install', 'instll': 'install',
        'inastll': 'install', 'instaal': 'install', 'nstall': 'install',
        'unistall': 'uninstall', 'uninstal': 'uninstall',
        'unisntall': 'uninstall', 'uninstll': 'uninstall',
        'updte': 'update', 'udpate': 'update', 'upadte': 'update',
        'upate': 'update', 'udate': 'update',
        'rn': 'run', 'rum': 'run', 'ur': 'run', 'urn': 'run', 'ruun': 'run',
        'strat': 'start', 'sart': 'start', 'statr': 'start',
        'tset': 'test', 'tets': 'test', 'tsst': 'test', 'tesst': 'test',
        'publsih': 'publish', 'pubish': 'publish', 'pubilsh': 'publish',
        'outdate': 'outdated', 'ouptdated': 'outdated', 'outdaetd': 'outdated',
        'lsit': 'ls', 'isnatll': 'install', 'addd': 'add',
    },
    'yarn': {
        'instal': 'install', 'intall': 'install', 'intsall': 'install',
        'isntall': 'install', 'instll': 'install',
        'remvoe': 'remove', 'remov': 'remove', 'rmeove': 'remove',
        'ad': 'add', 'adddd': 'add',
        'strat': 'start', 'sart': 'start',
        'buidl': 'build', 'biuld': 'build', 'bulid': 'build',
        'tset': 'test', 'tets': 'test',
        'updte': 'upgrade', 'udpate': 'upgrade', 'upgarde': 'upgrade',
    },
    'pnpm': {
        'instal': 'install', 'intall': 'install', 'intsall': 'install',
        'isntall': 'install', 'insatll': 'install',
        'ad': 'add', 'adddd': 'add',
        'remvoe': 'remove', 'remov': 'remove',
        'updte': 'update', 'udpate': 'update', 'upadte': 'update',
        'strat': 'start', 'sart': 'start',
        'tset': 'test', 'tets': 'test',
        'buidl': 'build', 'biuld': 'build', 'bulid': 'build',
    },
    'docker': {
        'biuld': 'build', 'buidl': 'build', 'bulid': 'build',
        'psa': 'ps', 'pss': 'ps',
        'imgaes': 'images', 'imags': 'images', 'imagse': 'images',
        'logsl': 'logs', 'lgos': 'logs', 'logss': 'logs',
        'rum': 'run', 'urn': 'run', 'ruen': 'run',
        'stpo': 'stop', 'sotp': 'stop',
        'pul': 'pull', 'puill': 'pull', 'pulll': 'pull',
        'psuh': 'push', 'puhs': 'push',
        'exce': 'exec', 'exeec': 'exec',
        'compsoe': 'compose', 'compoes': 'compose',
        'rmii': 'rmi',
        'contianer': 'container', 'continaer': 'container',
    },
    'pip': {
        'instal': 'install', 'isntall': 'install', 'intsall': 'install',
        'insatll': 'install', 'intall': 'install',
        'unistall': 'uninstall', 'uninstal': 'uninstall', 'unisntall': 'uninstall',
        'freez': 'freeze', 'fraeze': 'freeze', 'freeeze': 'freeze',
        'lsit': 'list',
        'sohw': 'show', 'shwo': 'show',
        'serch': 'search', 'seach': 'search',
    },
    'winget': {
        'instal': 'install', 'isntall': 'install', 'intsall': 'install',
        'insatll': 'install', 'intall': 'install',
        'unistall': 'uninstall', 'uninstal': 'uninstall',
        'upgrdae': 'upgrade', 'upgarde': 'upgrade', 'upgrad': 'upgrade',
        'sarch': 'search', 'serach': 'search', 'seach': 'search',
        'lsit': 'list',
    },
}

# ------------------------------------------------- every command, for fuzzy typos

# Commands a typo can be "close" to, when the typo isn't in the maps above.
# Lowercase. A typed word that is already on PATH is never changed, so
# listing a program here is harmless.
COMMANDS = sorted(set(list(TOOLS) + [
    # Windows cmd built-ins
    'assoc', 'attrib', 'break', 'call', 'cd', 'chcp', 'chdir', 'cls', 'cmd',
    'color', 'copy', 'date', 'del', 'dir', 'echo', 'endlocal', 'erase',
    'exit', 'fc', 'find', 'findstr', 'for', 'format', 'ftype', 'goto',
    'help', 'icacls', 'if', 'label', 'md', 'mkdir', 'mklink', 'more', 'move',
    'path', 'pause', 'popd', 'print', 'prompt', 'pushd', 'rd', 'rmdir',
    'rename', 'ren', 'replace', 'robocopy', 'set', 'setlocal', 'shift',
    'sort', 'start', 'subst', 'time', 'title', 'tree', 'type', 'ver',
    'verify', 'vol', 'where', 'xcopy',
    # Windows tools
    'ipconfig', 'ping', 'tracert', 'nslookup', 'netstat', 'taskkill',
    'tasklist', 'shutdown', 'systeminfo', 'hostname', 'whoami', 'net', 'sc',
    'reg', 'regedit', 'notepad', 'explorer', 'calc', 'mspaint', 'msconfig',
    'taskmgr', 'control', 'cleanmgr', 'diskpart', 'chkdsk', 'sfc',
    'powershell', 'pwsh', 'wt', 'setx', 'certutil', 'msiexec', 'choco',
    'winget', 'curl', 'tar', 'ssh', 'scp', 'sysdm',
    # PowerShell cmdlets and aliases
    'get-childitem', 'get-content', 'set-location', 'get-location',
    'get-process', 'stop-process', 'get-help', 'remove-item', 'copy-item',
    'move-item', 'new-item', 'get-item', 'clear-host', 'invoke-webrequest',
    'invoke-restmethod', 'test-path', 'get-command', 'select-string',
    'measure-object', 'out-file', 'get-date', 'get-service', 'start-service',
    'stop-service', 'get-childitem', 'gci', 'gc', 'gl', 'gp', 'iwr', 'irm',
    'ni', 'rni', 'sl', 'sls', 'ii', 'iex',
    # Development tools
    'git', 'npm', 'npx', 'node', 'yarn', 'pnpm', 'python', 'python3', 'py',
    'pip', 'pip3', 'docker', 'docker-compose', 'kubectl', 'java', 'javac',
    'mvn', 'gradle', 'go', 'cargo', 'rustc', 'gcc', 'g++', 'make', 'cmake',
    'tsc', 'eslint', 'prettier', 'jest', 'code', 'gh', 'ng', 'vite', 'next',
    'deno', 'bun', 'php', 'ruby', 'gem', 'bundle', 'dotnet', 'az', 'aws',
    'gcloud', 'terraform', 'helm', 'firebase', 'vercel', 'netlify', 'heroku',
    # Linux / macOS
    'ls', 'cat', 'grep', 'sed', 'awk', 'find', 'chmod', 'chown', 'sudo',
    'apt', 'apt-get', 'yum', 'dnf', 'brew', 'unzip', 'gzip', 'wget', 'pwd',
    'mkdir', 'rm', 'cp', 'mv', 'touch', 'less', 'head', 'tail', 'kill',
    'top', 'df', 'du', 'ps', 'man', 'which', 'echo', 'clear', 'history',
    'export', 'source', 'alias', 'nano', 'vim', 'open', 'xargs', 'diff',
]))

# Commands that change or delete something. A typo is never *guessed* into
# one of these (`git sta` must not become `git stash`); the explicit typo
# maps above still fix the words they list.
FUZZY_EXCLUDED = frozenset([
    'stash', 'reset', 'clean', 'rm', 'restore', 'push',
    'rebase', 'merge', 'revert', 'prune', 'gc', 'reflog', 'filter-branch',
    'mv', 'remove', 'uninstall', 'unpublish', 'publish', 'deprecate',
    'del', 'erase', 'rd', 'rmdir', 'rmi', 'format', 'shutdown', 'taskkill',
    'reg', 'regedit', 'diskpart', 'chkdsk', 'sc', 'net', 'msiexec', 'move',
    'rename', 'ren', 'cp', 'kill', 'stop', 'sudo', 'chmod', 'chown', 'sl',
    'stop-process', 'stop-service', 'remove-item', 'move-item', 'copy-item',
    'rni', 'ni', 'iex', 'irm', 'iwr', 'stop', 'down',
])

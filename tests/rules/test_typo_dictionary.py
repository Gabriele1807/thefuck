# -*- coding: utf-8 -*-
import pytest
from thefuck.rules.typo_dictionary import match, get_new_command, priority
from thefuck.types import Command


@pytest.mark.parametrize('script, fixed', [
    ('git branc', 'git branch'),
    ('git stauts', 'git status'),
    ('git stat', 'git status'),
    ('git comit -m "fix it"', 'git commit -m "fix it"'),
    ('git lgo -n 3', 'git log -n 3'),
    ('git checkotu main', 'git checkout main'),
    ('git pul origin main', 'git pull origin main'),
    ('gti status', 'git status'),
    ('npm isntall express', 'npm install express'),
    ('npm rn build', 'npm run build'),
    ('nmp i', 'npm i'),
    ('pnpm strat', 'pnpm start'),
    ('docker biuld -t app .', 'docker build -t app .'),
    ('pyhton app.py', 'python app.py'),
    ('dri', 'dir'),
    ('clr', 'cls'),
    ('cd..', 'cd ..'),
    # missing letters
    ('dri', 'dir'),
    ('mkdr', 'mkdir'),
    ('ipconf', 'ipconfig'),
    ('git comt', 'git commit'),
    ('git brch', 'git branch'),
    ('npm instl', 'npm install'),
    ('git sta', 'git status'),  # `stash` is never guessed
    ('git stats', 'git status'),
])
def test_fixes(script, fixed):
    command = Command(script, '')
    assert match(command)
    assert get_new_command(command) == [fixed]


@pytest.mark.parametrize('script', [
    'git push',
    'git commit -m "a b"',
    'git --version',
    'git ls',  # not a git command, but close to `lfs`: leave it alone
    'npm run dev',
    'yarn add x',
    'ls -la',
    'git xyzzy',
    'docker',
    '',
    # too short, ambiguous, or the typo is a real command
    'dr',
    'git ls',
    'del x',
    'rmdr',
    'gcc x',
    'git del',
    'git pus',  # `push` is never guessed
])
def test_no_match(script):
    assert not match(Command(script, ''))


def test_runs_before_other_rules():
    assert priority < 1000

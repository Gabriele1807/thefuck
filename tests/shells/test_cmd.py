# -*- coding: utf-8 -*-

import pytest
from thefuck.shells import Cmd
from thefuck.shells.cmd import WRAPPER_MARK


@pytest.mark.usefixtures('no_memoize')
class TestCmd(object):
    @pytest.fixture
    def shell(self):
        return Cmd()

    def test_app_alias(self, shell):
        alias = shell.app_alias('bro')
        assert alias.startswith('@echo off\r\n' + WRAPPER_MARK)
        assert 'set "TF_ALIAS=bro"' in alias
        assert 'set "TF_SHELL=cmd"' in alias
        assert 'doskey /history' in alias
        assert 'call thefuck THEFUCK_ARGUMENT_PLACEHOLDER %*' in alias
        # the fixed command runs in the interactive cmd, after endlocal
        assert alias.rstrip().endswith('endlocal & %TF_CMD%')
        alias.encode('ascii')

    def test_and_or(self, shell):
        assert shell.and_('a', 'b') == 'a && b'
        assert shell.or_('a', 'b') == 'a || b'

    @pytest.mark.parametrize('command, parts', [
        ('cd C:\\Users\\me', ['cd', 'C:\\Users\\me']),
        ('dir "C:\\Program Files"', ['dir', 'C:\\Program Files']),
        ('git commit -m "a b"', ['git', 'commit', '-m', 'a b'])])
    def test_split_command(self, shell, command, parts):
        assert shell.split_command(command) == parts

    @pytest.mark.parametrize('arg, quoted', [
        ('simple', 'simple'),
        ('with space', '"with space"'),
        ('', '""')])
    def test_quote(self, shell, arg, quoted):
        assert shell.quote(arg) == quoted

    def test_get_history(self, shell, os_environ, tmp_path):
        history = tmp_path.joinpath('history')
        history.write_bytes(u'dir\r\n  \r\ngti status\r\nfuck\r\n'
                            .encode('utf-8'))
        os_environ['TF_HISTORY_FILE'] = str(history)
        assert shell.get_history() == ['dir', 'gti status', 'fuck']

    def test_get_history_with_limit(self, shell, os_environ, tmp_path,
                                    settings):
        settings.history_limit = 2
        history = tmp_path.joinpath('history')
        history.write_bytes(b'a\r\nb\r\nc\r\n')
        os_environ['TF_HISTORY_FILE'] = str(history)
        assert shell.get_history() == ['b', 'c']

    def test_get_history_without_file(self, shell, os_environ):
        assert shell.get_history() == []

    def test_get_aliases(self, shell, mocker):
        mocker.patch('thefuck.shells.cmd.subprocess.check_output',
                     return_value=b'll=dir /w $*\r\ngs=git status\r\n')
        assert shell.get_aliases() == {'ll': 'dir /w', 'gs': 'git status'}

    def test_get_aliases_without_doskey(self, shell, mocker):
        mocker.patch('thefuck.shells.cmd.subprocess.check_output',
                     side_effect=OSError)
        assert shell.get_aliases() == {}

    def test_how_to_configure(self, shell):
        assert shell.how_to_configure() is None

    def test_rerun_args(self, shell):
        assert shell.get_rerun_args('dir') == ('dir', True)

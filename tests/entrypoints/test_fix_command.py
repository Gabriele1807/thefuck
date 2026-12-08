import pytest
from mock import Mock
from thefuck.entrypoints.fix_command import _get_raw_command


class TestGetRawCommand(object):
    @pytest.fixture(autouse=True)
    def executables(self, mocker):
        return mocker.patch(
            'thefuck.entrypoints.fix_command.get_all_executables',
            return_value=['git', 'ls'])

    def test_from_force_command_argument(self):
        known_args = Mock(force_command='git brunch')
        assert _get_raw_command(known_args) == ['git brunch']

    def test_from_command_argument(self, os_environ):
        os_environ['TF_HISTORY'] = None
        known_args = Mock(force_command=None,
                          command=['sl'])
        assert _get_raw_command(known_args) == ['sl']

    @pytest.mark.parametrize('history, result', [
        ('git br', 'git br'),
        ('git br\nfcuk', 'git br'),
        ('git br\nfcuk\nls', 'ls'),
        ('git br\nfcuk\nls\nfuk', 'ls')])
    def test_from_history(self, os_environ, history, result):
        os_environ['TF_HISTORY'] = history
        known_args = Mock(force_command=None,
                          command=None)
        assert _get_raw_command(known_args) == [result]

    @pytest.mark.parametrize('history, alias, result', [
        ('git br\nfuck -y', 'fuck', 'git br'),
        ('git br\nbro', 'bro', 'git br'),
        ('git br\nbro -r', 'bro', 'git br'),
        ('cd C:\\Users\nbro', 'bro', 'cd C:\\Users')])
    def test_from_history_with_custom_alias(self, os_environ, history, alias,
                                            result):
        os_environ['TF_HISTORY'] = history
        os_environ['TF_ALIAS'] = alias
        known_args = Mock(force_command=None, command=None)
        assert _get_raw_command(known_args) == [result]

    @pytest.mark.usefixtures("no_memoize")
    def test_from_history_file(self, os_environ, tmp_path, set_shell):
        from thefuck.shells import Cmd

        set_shell(Cmd)
        history_file = tmp_path.joinpath('history')
        history_file.write_text(u'dir\r\ngti status\r\nfuck\r\n')
        os_environ['TF_HISTORY_FILE'] = str(history_file)
        known_args = Mock(force_command=None, command=[])
        assert _get_raw_command(known_args) == ['gti status']

    @pytest.mark.usefixtures("no_memoize")
    def test_from_empty_history_file(self, os_environ, tmp_path, set_shell):
        from thefuck.shells import Cmd

        set_shell(Cmd)
        history_file = tmp_path.joinpath('history')
        history_file.write_text(u'fuck\r\n')
        os_environ['TF_HISTORY_FILE'] = str(history_file)
        known_args = Mock(force_command=None, command=[])
        assert _get_raw_command(known_args) == []

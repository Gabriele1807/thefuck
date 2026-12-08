# -*- coding: utf-8 -*-

import pytest
from thefuck.shells import Powershell


@pytest.mark.usefixtures('isfile', 'no_memoize', 'no_cache')
class TestPowershell(object):
    @pytest.fixture
    def shell(self):
        return Powershell()

    @pytest.fixture(autouse=True)
    def Popen(self, mocker):
        mock = mocker.patch('thefuck.shells.powershell.Popen')
        return mock

    def test_and_(self, shell):
        assert shell.and_('ls', 'cd') == 'ls; if ($?) { cd }'
        assert shell.and_('a', 'b', 'c') == 'a; if ($?) { b; if ($?) { c } }'

    def test_or_(self, shell):
        assert shell.or_('ls', 'cd') == 'ls; if (-not $?) { cd }'

    @pytest.mark.parametrize('command, parts', [
        ('cd C:\\Users\\me', ['cd', 'C:\\Users\\me']),
        ('git commit -m "a message"', ['git', 'commit', '-m', 'a message']),
        ("echo 'single'", ['echo', 'single']),
        ('broken "quote', ['broken', '"quote'])])
    def test_split_command(self, shell, command, parts):
        assert shell.split_command(command) == parts

    @pytest.mark.parametrize('arg, quoted', [
        ('simple', 'simple'),
        ('C:\\Program Files\\x', "'C:\\Program Files\\x'"),
        ("it's", "'it''s'"),
        ('', "''")])
    def test_quote(self, shell, arg, quoted):
        assert shell.quote(arg) == quoted

    def test_rerun_args(self, shell, os_environ):
        import base64

        os_environ['TF_SHELL'] = 'pwsh'
        args, use_shell = shell.get_rerun_args(u'echo "hi"')
        assert not use_shell
        assert args[0] == 'pwsh'
        assert base64.b64decode(args[-1]).decode('utf-16-le') == u'echo "hi"'

    def test_app_alias(self, shell):
        assert 'function fuck' in shell.app_alias('fuck')
        assert 'function FUCK' in shell.app_alias('FUCK')
        assert 'thefuck' in shell.app_alias('fuck')
        assert "$env:TF_ALIAS = 'bro'" in shell.app_alias('bro')
        assert 'THEFUCK_ARGUMENT_PLACEHOLDER' in shell.app_alias('fuck')

    def test_app_alias_survives_joined_lines(self, shell):
        # `iex "$(thefuck --alias)"` joins the output lines with spaces, so
        # every line must end a statement or open/close a block.
        for line in shell.app_alias('fuck').splitlines():
            line = line.strip()
            if line:
                assert line.endswith(('{', ';')), line

    def test_app_alias_is_ascii(self, shell):
        # Windows PowerShell 5.1 reads BOM-less profiles as ANSI
        shell.app_alias('fuck').encode('ascii')

    def test_how_to_configure(self, shell):
        assert shell.how_to_configure() is None

    @pytest.mark.parametrize('side_effect, expected_version, call_args', [
        ([b'''Major  Minor  Build  Revision
-----  -----  -----  --------
5      1      17763  316     \n'''], 'PowerShell 5.1.17763.316', ['powershell.exe']),
        ([IOError, b'PowerShell 6.1.2\n'], 'PowerShell 6.1.2', ['powershell.exe', 'pwsh'])])
    def test_info(self, side_effect, expected_version, call_args, shell, Popen):
        Popen.return_value.stdout.read.side_effect = side_effect
        assert shell.info() == expected_version
        assert Popen.call_count == len(call_args)
        assert all([Popen.call_args_list[i][0][0][0] == call_arg for i, call_arg in enumerate(call_args)])

    def test_get_version_error(self, shell, Popen):
        Popen.return_value.stdout.read.side_effect = RuntimeError
        with pytest.raises(RuntimeError):
            shell._get_version()
        assert Popen.call_args[0][0] == ['powershell.exe', '$PSVersionTable.PSVersion']

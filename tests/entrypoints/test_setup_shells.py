# -*- coding: utf-8 -*-
import codecs
import os
import pytest
from mock import Mock
from thefuck.entrypoints import setup_shells
from thefuck.entrypoints.setup_shells import (
    BLOCK_END, BLOCK_START, CmdTarget, ProfileTarget, add_block,
    find_old_setup, is_wrapper, read_text, remove_block, validate_alias,
    write_text)


class TestBlocks(object):
    def test_add_to_empty(self):
        text = add_block(u'', u'eval "$(thefuck --alias bro)"')
        assert text.startswith(BLOCK_START + u'\n')
        assert u'eval "$(thefuck --alias bro)"\n' + BLOCK_END + u'\n' in text

    def test_add_keeps_user_content(self):
        text = add_block(u'export A=1\n', u'body')
        assert text.startswith(u'export A=1\n\n' + BLOCK_START)

    def test_add_replaces_previous_block(self):
        once = add_block(u'export A=1\n', u'old body')
        twice = add_block(once, u'new body')
        assert u'old body' not in twice
        assert twice.count(BLOCK_START) == 1
        assert twice == add_block(u'export A=1\n', u'new body')

    def test_add_moves_block_to_the_end(self):
        text = add_block(u'a\n', u'body') + u'b\n'
        result = add_block(text, u'body')
        assert result.startswith(u'a\nb\n\n' + BLOCK_START)

    def test_remove_restores_original(self):
        original = u'export A=1\n'
        assert remove_block(add_block(original, u'body')) == original
        assert remove_block(add_block(u'', u'body')) == u''

    def test_remove_without_block(self):
        assert remove_block(u'a\nb\n') == u'a\nb\n'

    def test_remove_unterminated_block(self):
        with pytest.raises(setup_shells.SetupError):
            remove_block(u'a\n' + BLOCK_START + u'\nbody\n')

    def test_find_old_setup(self):
        text = (u'eval $(thefuck --alias)\n'
                u'# eval $(thefuck --alias)\n'
                + add_block(u'', u'eval "$(thefuck --alias bro)"'))
        assert find_old_setup(text) == [1]


class TestTextFiles(object):
    @pytest.mark.parametrize('encoding, bom', [
        ('utf-8', b''),
        ('utf-8-sig', codecs.BOM_UTF8),
        ('utf-16', b'')])
    def test_round_trip(self, tmp_path, encoding, bom):
        path = str(tmp_path.joinpath('profile.ps1'))
        with open(path, 'wb') as file_:
            file_.write(u'Write-Host "ciao è"\r\n'.encode(encoding))

        text, found_encoding, newline = read_text(path)
        assert text == u'Write-Host "ciao è"\n'
        assert newline == u'\r\n'

        write_text(path, add_block(text, u'body'), found_encoding, newline)
        with open(path, 'rb') as file_:
            data = file_.read()
        assert data.startswith(bom) or encoding == 'utf-16'
        assert u'\r\nbody\r\n'.encode(found_encoding.replace('-sig', '')) \
            .replace(codecs.BOM_UTF16_LE, b'') in data \
            or encoding == 'utf-16'
        assert read_text(path)[0] == add_block(text, u'body')

    @pytest.mark.parametrize('windows, name, newline', [
        (True, 'profile.ps1', u'\r\n'),
        (True, '.bashrc', u'\n'),
        (False, 'profile.ps1', u'\n')])
    def test_new_file_newline(self, tmp_path, monkeypatch, windows, name,
                              newline):
        monkeypatch.setattr(setup_shells, 'IS_WINDOWS', windows)
        assert read_text(str(tmp_path.joinpath(name)))[2] == newline

    def test_missing_file(self, tmp_path):
        text, encoding, _ = read_text(str(tmp_path.joinpath('nope')))
        assert (text, encoding) == (u'', 'utf-8')

    def test_write_creates_folders(self, tmp_path):
        path = str(tmp_path.joinpath('a', 'b', 'config.fish'))
        write_text(path, u'x\n')
        assert read_text(path)[0] == u'x\n'


@pytest.mark.parametrize('alias, valid', [
    ('fuck', True),
    ('bro', True),
    ('fix-it', True),
    ('f2', True),
    ('', False),
    ('2f', False),
    ('with space', False),
    ('semi;colon', False),
    ('thefuck', False),
    ('cd', False),
    ('ls', False),
    ('DIR', False)])
def test_validate_alias(alias, valid):
    assert (validate_alias(alias) is None) == valid


class TestProfileTarget(object):
    @pytest.fixture
    def target(self, tmp_path):
        return ProfileTarget(
            name='Bash', path=str(tmp_path.joinpath('.bashrc')),
            body=lambda alias: u'eval "$(thefuck --alias {})"'.format(alias),
            reload='source ~/.bashrc')

    def test_install_and_uninstall(self, target):
        with open(target.path, 'w') as rc:
            rc.write('export A=1\n')

        assert target.install('bro', False) == target.path
        content = read_text(target.path)[0]
        assert u'eval "$(thefuck --alias bro)"' in content

        target.install('damn', False)
        content = read_text(target.path)[0]
        assert u'--alias bro' not in content
        assert u'eval "$(thefuck --alias damn)"' in content

        assert target.uninstall() == target.path
        assert read_text(target.path)[0] == u'export A=1\n'
        assert target.uninstall() is None

    def test_install_creates_file(self, target):
        target.install('fuck', False)
        assert os.path.isfile(target.path)

    def test_uninstall_without_file(self, target):
        assert target.uninstall() is None


class TestCmdTarget(object):
    @pytest.fixture
    def target(self, tmp_path, mocker):
        mocker.patch.object(setup_shells, 'IS_WINDOWS', False)
        return CmdTarget(str(tmp_path.joinpath('thefuck', 'bin')))

    def test_install_and_uninstall(self, target, tmp_path, os_environ):
        first = target.install('fuck', False)
        assert is_wrapper(first)
        assert target.directory in os_environ['PATH'].split(os.pathsep)

        # a file of the user in the same folder is never touched
        user_file = os.path.join(target.directory, 'mine.cmd')
        with open(user_file, 'w') as file_:
            file_.write('@echo mine')

        second = target.install('bro', False)
        assert not os.path.exists(first)
        assert os.path.basename(second) == 'bro.cmd'
        with open(second, 'rb') as wrapper:
            assert b'set "TF_ALIAS=bro"' in wrapper.read()

        assert target.uninstall() == second
        assert not os.path.exists(second)
        assert os.path.exists(user_file)

    def test_uninstall_removes_empty_folders(self, target, tmp_path):
        target.install('fuck', False)
        target.uninstall()
        assert not os.path.exists(str(tmp_path.joinpath('thefuck')))

    def test_uninstall_without_wrappers(self, target):
        assert target.uninstall() is None


class TestGetTargets(object):
    @pytest.fixture(autouse=True)
    def home(self, tmp_path, monkeypatch, os_environ):
        os_environ['HOME'] = str(tmp_path)
        os_environ['USERPROFILE'] = str(tmp_path)  # `~` on Windows
        monkeypatch.setattr(setup_shells, 'IS_WINDOWS', False)
        monkeypatch.setattr(setup_shells, '_which', lambda _: None)
        return tmp_path

    def _names(self, **kwargs):
        return [t.name for t in setup_shells.get_targets(**kwargs)]

    def test_nothing_found(self, os_environ, monkeypatch):
        monkeypatch.setattr(setup_shells, 'current_shell', Mock())
        assert self._names() == []

    def test_login_shell(self, os_environ, monkeypatch):
        monkeypatch.setattr(setup_shells, 'current_shell', Mock())
        os_environ['SHELL'] = '/usr/bin/zsh'
        assert self._names() == ['Zsh']

    def test_existing_configs(self, home, monkeypatch):
        monkeypatch.setattr(setup_shells, 'current_shell', Mock())
        home.joinpath('.bashrc').write_text(u'')
        home.joinpath('.config', 'fish').mkdir(parents=True)
        home.joinpath('.config', 'fish', 'config.fish').write_text(u'')
        assert self._names() == ['Bash', 'Fish']

    def test_installed_programs(self, monkeypatch):
        monkeypatch.setattr(setup_shells, 'current_shell', Mock())
        monkeypatch.setattr(setup_shells, '_which',
                            lambda name: '/bin/' + name
                            if name in ('fish', 'pwsh') else None)
        assert self._names() == ['Fish', 'PowerShell']

    def test_uninstall_checks_everything(self):
        assert self._names(for_uninstall=True) == [
            'Bash', 'Zsh', 'Fish', 'PowerShell']

    def test_windows(self, monkeypatch):
        monkeypatch.setattr(setup_shells, 'IS_WINDOWS', True)
        monkeypatch.setattr(setup_shells, '_which',
                            lambda name: 'C:\\x\\' + name
                            if name in ('powershell', 'pwsh') else None)
        assert self._names() == [
            'Command Prompt (cmd)', 'Windows PowerShell', 'PowerShell 7+']


class TestSetup(object):
    @pytest.fixture(autouse=True)
    def environment(self, tmp_path, monkeypatch, os_environ, settings):
        os_environ['HOME'] = str(tmp_path)
        os_environ['USERPROFILE'] = str(tmp_path)  # `~` on Windows
        os_environ['XDG_CONFIG_HOME'] = str(tmp_path.joinpath('.config'))
        os_environ['SHELL'] = '/bin/bash'
        monkeypatch.setattr(setup_shells, 'IS_WINDOWS', False)
        monkeypatch.setattr(setup_shells, '_which',
                            lambda name: '/usr/bin/thefuck'
                            if name == 'thefuck' else None)
        monkeypatch.setattr(setup_shells, 'current_shell', Mock())
        monkeypatch.setattr('thefuck.conf.Settings.init', lambda *_: None)
        settings.user_dir = tmp_path.joinpath('.config', 'thefuck')
        settings.user_dir.mkdir(parents=True)
        return tmp_path

    def _args(self, setup='THEFUCK_ALIAS_FROM_SETTINGS', yes=True):
        return Mock(setup=setup, yes=yes, uninstall=False)

    def test_setup_and_uninstall(self, environment, settings, capsys):
        bashrc = environment.joinpath('.bashrc')
        assert setup_shells.setup(self._args('bro')) == 0
        assert u'eval "$(thefuck --alias bro)"' in bashrc.read_text()
        assert settings.alias == 'bro'
        assert u"alias = 'bro'" in settings.user_dir.joinpath(
            'settings.py').read_text()
        assert 'bro' in capsys.readouterr().out

        # without a word the configured one is kept
        assert setup_shells.setup(self._args()) == 0
        assert u'--alias bro' in bashrc.read_text()

        assert setup_shells.uninstall(self._args()) == 0
        assert u'thefuck' not in bashrc.read_text()

    def test_invalid_alias(self, environment):
        assert setup_shells.setup(self._args('not valid')) == 1
        assert not environment.joinpath('.bashrc').exists()

    def test_conflict_needs_confirmation(self, environment, monkeypatch):
        monkeypatch.setattr(setup_shells, 'find_conflict',
                            lambda _: '/usr/bin/bro')
        monkeypatch.setattr(setup_shells, '_confirm', lambda *_, **__: False)
        assert setup_shells.setup(self._args('bro', yes=False)) == 1
        assert not environment.joinpath('.bashrc').exists()


class FakeWinreg(object):
    HKEY_CURRENT_USER = 'HKCU'
    KEY_READ = 1
    KEY_WRITE = 2
    REG_SZ = 1
    REG_EXPAND_SZ = 2

    def __init__(self, path=None, value_type=2):
        self.values = {} if path is None else {'Path': (path, value_type)}

    def OpenKey(self, *args):
        fake = self

        class Key(object):
            def __enter__(self):
                return fake

            def __exit__(self, *args):
                pass

        return Key()

    def QueryValueEx(self, key, name):
        if name not in self.values:
            raise OSError('missing')
        return self.values[name]

    def SetValueEx(self, key, name, reserved, value_type, value):
        self.values[name] = (value, value_type)


class TestUserPath(object):
    @pytest.fixture
    def winreg(self, monkeypatch):
        def _install(*args, **kwargs):
            fake = FakeWinreg(*args, **kwargs)
            monkeypatch.setitem(__import__('sys').modules, 'winreg', fake)
            monkeypatch.setattr(setup_shells, '_broadcast_environment_change',
                                lambda: None)
            return fake
        return _install

    def test_add_append_and_prepend(self, winreg):
        fake = winreg(u'C:\\Python\\Scripts;%USERPROFILE%\\bin')
        assert setup_shells._update_user_path(u'C:\\tf\\bin', add=True,
                                              prepend=True)
        assert fake.values['Path'] == (
            u'C:\\tf\\bin;C:\\Python\\Scripts;%USERPROFILE%\\bin', 2)
        # already there
        assert not setup_shells._update_user_path(u'C:\\tf\\bin', add=True)

    def test_add_to_missing_path(self, winreg):
        fake = winreg()
        assert setup_shells._update_user_path(u'C:\\tf\\bin', add=True)
        assert fake.values['Path'] == (u'C:\\tf\\bin', 2)

    def test_keeps_value_type(self, winreg):
        fake = winreg(u'C:\\a', value_type=1)
        setup_shells._update_user_path(u'C:\\b', add=True)
        assert fake.values['Path'] == (u'C:\\a;C:\\b', 1)

    def test_remove(self, winreg):
        fake = winreg(u'C:\\tf\\bin;C:\\a;;C:\\tf\\bin')
        assert setup_shells._update_user_path(u'C:\\tf\\bin', add=False)
        assert fake.values['Path'] == (u'C:\\a', 2)
        assert not setup_shells._update_user_path(u'C:\\tf\\bin', add=False)

    def test_unexpected_type(self, winreg):
        winreg(u'x', value_type=7)
        with pytest.raises(setup_shells.SetupError):
            setup_shells._update_user_path(u'C:\\b', add=True)


class TestPowershellTarget(object):
    def test_profile_from_powershell(self, monkeypatch):
        import base64

        target = setup_shells.PowershellTarget('pwsh', 'PowerShell')
        encoded = base64.b64encode(
            u'C:\\Users\\Niccol\u00f2\\OneDrive\\Documenti\\PowerShell\\'
            u'profile.ps1'.encode('utf-8')).decode('ascii')
        monkeypatch.setattr(target, 'run', lambda script: encoded + '\r\n')
        assert target.path.endswith(u'Niccol\u00f2\\OneDrive\\Documenti\\'
                                    u'PowerShell\\profile.ps1')

    def test_profile_fallback(self, monkeypatch):
        monkeypatch.setattr(setup_shells, 'IS_WINDOWS', False)
        target = setup_shells.PowershellTarget('pwsh', 'PowerShell')
        monkeypatch.setattr(target, 'run', lambda script: None)
        assert target.path.endswith('profile.ps1')

    @pytest.mark.parametrize('policies, answer, expected_calls', [
        (['RemoteSigned'], True, 1),
        (['Restricted', 'RemoteSigned'], True, 3),
        (['Restricted'], False, 1)])
    def test_execution_policy(self, monkeypatch, policies, answer,
                              expected_calls):
        target = setup_shells.PowershellTarget('powershell', 'Windows PS')
        calls = []

        def run(script):
            calls.append(script)
            if script.startswith('Set-'):
                return ''
            return policies[min(len(calls) - 1, len(policies) - 1)] \
                if len(calls) == 1 else policies[-1]

        monkeypatch.setattr(target, 'run', run)
        monkeypatch.setattr(setup_shells, '_confirm', lambda *_, **__: answer)
        target._check_execution_policy(False)
        assert len(calls) == expected_calls
        if expected_calls == 3:
            assert calls[1].startswith('Set-ExecutionPolicy -Scope CurrentUser')


def test_find_other_commands(tmp_path, os_environ):
    ours = tmp_path.joinpath('ours')
    scripts = tmp_path.joinpath('Scripts')
    other = tmp_path.joinpath('other')
    for folder in (ours, scripts, other):
        folder.mkdir()
    ours.joinpath('fuck.cmd').write_text(u'x')
    scripts.joinpath('fuck.bat').write_text(u'thefuck')
    scripts.joinpath('fuck.ps1').write_text(u'thefuck')
    other.joinpath('fuckery.exe').write_text(u'x')
    os_environ['PATHEXT'] = '.EXE;.BAT;.CMD'
    path = os.pathsep.join([str(ours), str(scripts), str(other), ''])
    assert setup_shells.find_other_commands('fuck', path, str(ours)) == [
        str(scripts.joinpath('fuck.bat'))]

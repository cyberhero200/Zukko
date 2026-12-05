import os
import json
import io

from zukko import updater

ASSETS = [{"name": n, "browser_download_url": "https://x/" + n, "size": 10} for n in (
    "Zukko-Linux-x86_64.AppImage", "Zukko-macOS-AppleSilicon-M1-M5.dmg", "Zukko-Setup-Windows.exe",
    "Zukko-Setup-Windows7.exe", "zukko_0.3.0_amd64.deb")]


def test_versions():
    assert updater.is_newer("0.3.0", "0.2.2")
    assert updater.is_newer("v1.0", "0.9.9")
    assert not updater.is_newer("0.2.2", "0.2.2")
    assert not updater.is_newer("0.2.1", "0.2.2")


def test_pick_asset(monkeypatch):
    assert updater.pick_asset(ASSETS, "Darwin", "arm64") == "Zukko-macOS-AppleSilicon-M1-M5.dmg"
    assert updater.pick_asset(ASSETS, "Darwin", "x86_64") is None          # no Intel build -> page
    assert updater.pick_asset(ASSETS, "Windows", "AMD64", "10") == "Zukko-Setup-Windows.exe"
    assert updater.pick_asset(ASSETS, "Windows", "AMD64", "7") == "Zukko-Setup-Windows7.exe"
    monkeypatch.delenv("APPIMAGE", raising=False)
    assert updater.pick_asset(ASSETS, "Linux", "x86_64") is None
    monkeypatch.setenv("APPIMAGE", "/home/a/Zukko.AppImage")
    assert updater.pick_asset(ASSETS, "Linux", "x86_64") == "Zukko-Linux-x86_64.AppImage"


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_check(monkeypatch):
    body = json.dumps({"tag_name": "v9.9.9", "body": "- yangi narsa", "assets": ASSETS}).encode()
    monkeypatch.setattr(updater, "urlopen", lambda req, timeout=0: _Resp(body))
    monkeypatch.setattr(updater, "pick_asset", lambda a: "Zukko-Setup-Windows.exe")
    up = updater.check()
    assert up.version == "9.9.9" and up.url.endswith("Zukko-Setup-Windows.exe") and "yangi" in up.notes


def test_check_same_version_and_offline(monkeypatch):
    body = json.dumps({"tag_name": "v" + updater.VERSION, "assets": []}).encode()
    monkeypatch.setattr(updater, "urlopen", lambda req, timeout=0: _Resp(body))
    assert updater.check() is None

    def boom(*a, **k):
        raise OSError("offline")
    monkeypatch.setattr(updater, "urlopen", boom)
    assert updater.check() is None


def test_update_intent():
    from zukko.intents import parse
    assert parse("yangilanish bormi").name == "check_update"
    assert parse("check for updates").name == "check_update"


def test_install_helper_finds_only_zukko_installers(tmp_path, monkeypatch):
    from zukko import install_helper
    d = tmp_path / "Downloads"
    d.mkdir()
    for n in ("Zukko-macOS-AppleSilicon-M1-M5.dmg", "Zukko-macOS-AppleSilicon-M1-M5 (1).dmg", "other.dmg", "Zukko-Setup-Windows.exe"):
        (d / n).write_text("x")
    monkeypatch.setattr(install_helper.Path, "home", staticmethod(lambda: tmp_path))
    monkeypatch.setattr(install_helper, "OS", "Darwin")
    names = sorted(os.path.basename(f) for f in install_helper._installers())
    assert names == ["Zukko-macOS-AppleSilicon-M1-M5 (1).dmg", "Zukko-macOS-AppleSilicon-M1-M5.dmg"]
    monkeypatch.setattr(install_helper, "OS", "Windows")
    assert [os.path.basename(f) for f in install_helper._installers()] == ["Zukko-Setup-Windows.exe"]


def test_cleanup_skips_when_not_packaged():
    from zukko import install_helper
    assert install_helper.cleanup_after_install({}) == 0

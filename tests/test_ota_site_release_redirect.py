"""Contrato do OTA com o site: manifesto, URL canônica e nenhum redirecionamento. Sem rede externa."""
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from pt2vhf import updater

VERSION = "1.10.0"
SETUP = f"PT2VHF-SDR-Tool-v{VERSION}-Win11-x64-Setup.exe"
OFFICIAL = f"https://www.pt2vhf.com/downloads/sdr-tool/{SETUP}"


def manifest(**over):
    files = [{"name": updater.package_name(VERSION, k), "size": 4096, "sha256": "a" * 64,
              "url": "https://www.pt2vhf.com/downloads/sdr-tool/" + updater.package_name(VERSION, k)}
             for k in ("installer", "portable")]
    return {"schema": 1, "source": "https://www.pt2vhf.com", "product": "sdr", "status": "available",
            "version": VERSION, "files": files, **over}


def test_package_is_chosen_by_the_exact_name_of_each_edition():
    assert updater.select_update(manifest(), "installer", "1.9.9").file["name"] == SETUP
    assert updater.select_update(manifest(), "portable", "1.9.9").file["name"].endswith("-Portable.exe")


@pytest.mark.parametrize("current", ["1.10.0", "1.11.0", "2.0.0"])
def test_same_or_older_version_is_ignored(current):
    assert updater.select_update(manifest(), "installer", current) is None


def test_unpublished_is_not_an_error():
    assert updater.select_update(manifest(status="unpublished", version=None, files=[]), "installer", "1.0.0") is None


@pytest.mark.parametrize("over", [
    {"schema": 2}, {"schema": None}, {"product": "sat"}, {"source": "https://pt2vhf.com"}, {"source": None},
    {"status": "beta"}, {"version": "1.10"}, {"version": "abc"},
])
def test_invalid_manifest_is_refused(over):
    with pytest.raises(updater.UpdateError):
        updater.select_update(manifest(**over), "installer", "1.0.0")


@pytest.mark.parametrize("field,value", [
    ("size", 0), ("size", "4096"), ("size", True), ("size", None),
    ("sha256", None), ("sha256", "a" * 63), ("sha256", "A" * 64), ("url", None), ("name", "outro.exe"),
])
def test_incomplete_package_never_updates(field, value):
    m = manifest()
    m["files"][0][field] = value
    info = updater.select_update(m, "installer", "1.0.0")
    assert info.file is None and info.unavailable_reason


@pytest.mark.parametrize("url,allowed", [
    (OFFICIAL, True),
    (f"https://www.pt2vhf.com/download.php?product=sdr&file={SETUP}", False),
    (OFFICIAL + "?x=1", False), (OFFICIAL + "?", False), (OFFICIAL + "#f", False),
    (OFFICIAL.replace("sdr-tool", "sat-tool"), False),
    (OFFICIAL.replace("sdr-tool/", "sdr-tool/%2e%2e/"), False),
    (OFFICIAL.replace("www.pt2vhf.com", "www.pt2vhf.com.evil.invalid"), False),
    (OFFICIAL.replace("www.", "u:p@www."), False), (OFFICIAL.replace(".com/", ".com:8443/"), False),
    (OFFICIAL.replace("https://", "http://"), False),
])
def test_only_the_canonical_site_url(url, allowed):
    assert updater.is_official(url, SETUP) is allowed


def test_disallow_download_from_forged_info_before_network(tmp_path):
    forged = updater.UpdateInfo(VERSION, "", "", "", {"name": SETUP, "url": "https://evil.invalid/" + SETUP,
                                                      "size": 20, "sha256": "a" * 64})
    with pytest.raises(updater.UpdateError, match="fora do site oficial"):
        updater.download(forged, dest_dir=str(tmp_path))


def test_redirects_are_never_followed(tmp_path):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            self.send_response(302)
            self.send_header("Location", "/outro.exe")
            self.end_headers()

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        with pytest.raises(updater.UpdateError, match="Redirecionamento"):
            updater.check("installer", base_url=base + "/update.php")
        info = updater.UpdateInfo(VERSION, "", "", "", {"name": SETUP, "url": f"{base}/{SETUP}", "size": 20,
                                                        "sha256": "a" * 64}, allow_test_host=True)
        with pytest.raises(updater.UpdateError, match="Redirecionamento"):
            updater.download(info, dest_dir=str(tmp_path))
        assert not (tmp_path / SETUP).exists()
    finally:
        srv.shutdown()

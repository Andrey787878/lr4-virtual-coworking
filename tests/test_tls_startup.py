import pytest

from lr4_foundation import web


@pytest.mark.parametrize(
    ("certificate", "key"),
    [(None, None), ("certificate.pem", None), (None, "key.pem")],
)
def test_main_requires_both_tls_files_before_starting_servers(
    monkeypatch, certificate, key
):
    monkeypatch.setenv("DATABASE_URL", "postgresql://localhost/lr4")
    monkeypatch.setenv("HTTPS_ORIGIN", "https://localhost:8443")
    if certificate is None:
        monkeypatch.delenv("TLS_CERT_FILE", raising=False)
    else:
        monkeypatch.setenv("TLS_CERT_FILE", certificate)
    if key is None:
        monkeypatch.delenv("TLS_KEY_FILE", raising=False)
    else:
        monkeypatch.setenv("TLS_KEY_FILE", key)

    def fail_if_server_starts(*args, **kwargs):
        raise AssertionError("server startup must not be attempted")

    monkeypatch.setattr(web, "make_server", fail_if_server_starts)

    with pytest.raises(RuntimeError, match="TLS_CERT_FILE and TLS_KEY_FILE are required"):
        web.main()

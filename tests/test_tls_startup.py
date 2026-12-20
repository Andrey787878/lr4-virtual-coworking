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

    with pytest.raises(RuntimeError, match="TLS_CERT_FILE and TLS_KEY_FILE are required"):
        web.main()


def test_main_configures_http_and_https_without_starting_servers(monkeypatch):
    from contextlib import contextmanager

    import lr4_foundation.bootstrap as bootstrap

    monkeypatch.setenv("DATABASE_URL", "postgresql://localhost/lr4")
    monkeypatch.setenv("APP_HOST", "127.0.0.1")
    monkeypatch.setenv("APP_PORT", "8000")
    monkeypatch.setenv("HTTPS_ORIGIN", "https://localhost:8443")
    monkeypatch.setenv("TLS_CERT_FILE", "certificate.pem")
    monkeypatch.setenv("TLS_KEY_FILE", "key.pem")

    @contextmanager
    def job_status(_database_url):
        yield object()

    monkeypatch.setattr(bootstrap, "pooled_job_status", job_status)
    monkeypatch.setattr(bootstrap, "create_readiness", lambda _url: object())
    captured = {}

    async def fake_serve(app, config, *, mode):
        captured.update(app=app, config=config, mode=mode)

    monkeypatch.setattr(web, "serve", fake_serve)

    web.main()

    config = captured["config"]
    assert config.bind == ["127.0.0.1:8443"]
    assert config.insecure_bind == ["127.0.0.1:8000"]
    assert config.certfile == "certificate.pem"
    assert config.keyfile == "key.pem"
    assert config.backlog == 1024
    assert config.max_app_queue_size == 10
    assert config.graceful_timeout == 30
    assert captured["mode"] == "wsgi"

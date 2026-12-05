"""HTTPS that works inside packaged apps.

A PyInstaller-built Python on macOS has no CA certificates, so plain
urllib fails with CERTIFICATE_VERIFY_FAILED. Use certifi's bundle when
available, otherwise the system bundle.
"""

from __future__ import annotations

import os
import ssl
import urllib.request

_CONTEXT = None


def ssl_context() -> ssl.SSLContext:
    global _CONTEXT
    if _CONTEXT is not None:
        return _CONTEXT
    ctx = ssl.create_default_context()
    try:
        import certifi
        ctx.load_verify_locations(certifi.where())
    except Exception:
        for path in ("/etc/ssl/cert.pem", "/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt"):
            if os.path.exists(path):
                try:
                    ctx.load_verify_locations(path)
                    break
                except Exception:
                    pass
    _CONTEXT = ctx
    return ctx


def urlopen(req, timeout: float = 30):
    return urllib.request.urlopen(req, timeout=timeout, context=ssl_context())

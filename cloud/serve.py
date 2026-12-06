"""Container entry point. Local CLI remains loopback-only."""

import os
from waitress import serve
from maison import create_app

app = create_app()
serve(
    app,
    host="0.0.0.0",
    port=int(os.environ.get("PORT", "8080")),
    threads=8,
    trusted_proxy="*",
    trusted_proxy_headers={"x-forwarded-host", "x-forwarded-proto"},
)

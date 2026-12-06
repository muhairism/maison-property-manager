"""CLI: initialize sample data or serve the application on loopback."""

import argparse, json, os
from pathlib import Path
from waitress import serve
from . import create_app, db


def main():
    parser = argparse.ArgumentParser(description="Maison property management")
    parser.add_argument("command", choices=["seed", "serve"])
    parser.add_argument("--config", default="config.example.json")
    parser.add_argument("--port", type=int)
    args = parser.parse_args()
    settings = json.loads(Path(args.config).read_text())
    os.environ["MAISON_CONFIG"] = args.config
    app = create_app()
    if args.command == "seed":
        with app.app_context():
            print(
                "Sample data imported."
                if db.seed("data/sample.json")
                else "Existing data retained; seed skipped."
            )
    else:
        host = settings.get("host", "127.0.0.1")
        if host not in {"127.0.0.1", "localhost", "::1"}:
            parser.error("This single-user edition only supports a loopback host.")
        port = args.port or settings.get("port", 5055)
        print(f"Maison: http://{host}:{port}", flush=True)
        serve(app, host=host, port=port, threads=4)


if __name__ == "__main__":
    main()

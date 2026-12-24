"""Start the local studio without opening another application's port."""

import socket
import webbrowser

import uvicorn


class StudioServer(uvicorn.Server):
    async def startup(self, sockets: list[socket.socket] | None = None) -> None:
        await super().startup(sockets)
        if self.started:
            url = f"http://{self.config.host}:{self.config.port}/"
            print(f"Docs to Markdown is ready at {url}", flush=True)
            if not webbrowser.open(url):
                print("Could not open a browser. Open the address above manually.", flush=True)


def main() -> None:
    host = "127.0.0.1"
    for port in (8000, 8011):
        with socket.socket() as listener:
            try:
                listener.bind((host, port))
            except OSError as error:
                print(f"Cannot use {host}:{port}: {error}", flush=True)
                continue
            config = uvicorn.Config("docs_to_markdown.api:app", host=host, port=port)
            StudioServer(config).run(sockets=[listener])
            return
    raise SystemExit("Neither local port is available. Check ports 8000 and 8011 and try again.")


if __name__ == "__main__":
    main()

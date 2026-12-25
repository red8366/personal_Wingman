import socket
import threading
import webview
from server import start_server


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main():
    port = find_free_port()
    srv = start_server(port)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

    window = webview.create_window(
        "Personal Wingman",
        url=f"http://127.0.0.1:{port}",
        width=1240,
        height=780,
        min_size=(920, 620),
        background_color="#0c0e12",
    )
    webview.start(gui="edgechromium", private_mode=False)
    srv.shutdown()


if __name__ == "__main__":
    main()

"""TCP server: přečte Request, předá ho routeru a odešle Response."""
import socket
import threading
import traceback

from request import HttpError, Request
from response import Response


class Server:
    def __init__(self, router, host="127.0.0.1", port=8080, timeout=10):
        self.router = router
        self.address = (host, port)
        self.timeout = timeout

    def run(self):
        with socket.create_server(self.address) as listener:
            listener.settimeout(1)  # aby na Windows fungovalo Ctrl+C
            print(f"Server běží na http://{self.address[0]}:{self.address[1]}")
            try:
                while True:
                    try:
                        client, _ = listener.accept()
                    except TimeoutError:
                        continue
                    threading.Thread(target=self._serve, args=(client,),
                                     daemon=True).start()
            except KeyboardInterrupt:
                print("Server ukončen")

    def _serve(self, client):
        """Obslouží jedno spojení, i s více requesty za sebou (keep-alive)."""
        client.settimeout(self.timeout)
        try:
            with client, client.makefile("rb") as stream:
                keep_alive = True
                while keep_alive:
                    request = None
                    try:
                        request = Request.read(stream)
                        if request is None:
                            return
                        keep_alive = request.keep_alive
                        response = self.router.dispatch(request)
                    except HttpError as error:
                        response = Response(error.message, error.status,
                                            headers=getattr(error, "headers", None))
                    except OSError:
                        raise
                    except Exception:
                        traceback.print_exc()
                        response = Response("Chyba serveru", 500)
                    if request is None:  # nečitelný request, dál nelze číst
                        keep_alive = False
                    is_head = request is not None and request.method == "HEAD"
                    client.sendall(response.to_bytes(keep_alive, not is_head))
                    if request:
                        print(request.method, ascii(request.path), response.status)
        except OSError:
            pass  # klient se odpojil nebo vypršel čas

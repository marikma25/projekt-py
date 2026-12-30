"""Objektový HTTP/1.1 request."""
import json
import re
from urllib.parse import parse_qs, unquote, urlsplit

MAX_HEAD = 16 * 1024
MAX_BODY = 1024 * 1024
TOKEN = re.compile(r"[!#$%&'*+\-.^_`|~0-9A-Za-z]+")


class HttpError(Exception):
    """Chyba, kterou server převede na odpověď s daným stavovým kódem."""

    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


class Request:
    def __init__(self, method, target, version, headers, body=b""):
        self.method = method
        self.version = version
        self.headers = headers  # názvy hlaviček jsou malými písmeny
        self.body = body
        self.params = {}  # doplní router, např. /hello/:name

        url = urlsplit(target)
        self.path = unquote(url.path) or "/"
        self.query = parse_qs(url.query, keep_blank_values=True)

    @classmethod
    def read(cls, stream):
        """Přečte jeden request. Vrátí None, když klient zavřel spojení."""
        line = cls._read_line(stream, MAX_HEAD)
        if line == "":  # prázdný řádek před requestem se má ignorovat
            line = cls._read_line(stream, MAX_HEAD)
        if line is None:
            return None

        parts = line.split(" ")
        if len(parts) != 3 or not TOKEN.fullmatch(parts[0]):
            raise HttpError(400, "Neplatný první řádek requestu")
        method, target, version = parts
        if not re.fullmatch(r"HTTP/\d\.\d", version):
            raise HttpError(400, "Neplatná verze protokolu")
        if version not in ("HTTP/1.0", "HTTP/1.1"):
            raise HttpError(505, "Podporuji jen HTTP/1.0 a HTTP/1.1")
        if not target.startswith(("/", "http://")):
            raise HttpError(400, "Neplatná adresa")

        headers = cls._read_headers(stream)
        if version == "HTTP/1.1" and "host" not in headers:
            raise HttpError(400, "Chybí povinná hlavička Host")
        try:
            return cls(method, target, version, headers,
                       cls._read_body(stream, headers))
        except ValueError:
            raise HttpError(400, "Neplatná adresa") from None

    @staticmethod
    def _read_line(stream, limit):
        raw = stream.readline(limit + 1)
        if not raw:
            return None
        if len(raw) > limit:
            raise HttpError(431, "Hlavička je příliš velká")
        if not raw.endswith(b"\r\n"):
            raise HttpError(400, "Řádek musí končit CRLF")
        return raw[:-2].decode("latin-1")

    @classmethod
    def _read_headers(cls, stream):
        headers, remaining = {}, MAX_HEAD
        while True:
            line = cls._read_line(stream, remaining)
            if line is None:
                raise HttpError(400, "Neúplný request")
            if line == "":
                return headers
            remaining = max(remaining - len(line) - 2, 0)
            name, colon, value = line.partition(":")
            if not colon or not TOKEN.fullmatch(name):
                raise HttpError(400, "Neplatná hlavička")
            name, value = name.lower(), value.strip(" \t")
            if name in headers:
                if name in ("host", "content-length"):
                    raise HttpError(400, f"Duplicitní hlavička {name}")
                value = f"{headers[name]}, {value}"
            headers[name] = value

    @staticmethod
    def _read_body(stream, headers):
        if "transfer-encoding" in headers:
            raise HttpError(501, "Transfer-Encoding není podporováno")
        length = headers.get("content-length", "0")
        if not re.fullmatch(r"[0-9]{1,18}", length):
            raise HttpError(400, "Neplatný Content-Length")
        length = int(length)
        if length > MAX_BODY:
            raise HttpError(413, "Tělo requestu je příliš velké")
        body = stream.read(length)
        if len(body) != length:
            raise HttpError(400, "Neúplné tělo requestu")
        return body

    @property
    def keep_alive(self):
        options = [o.strip() for o in
                   self.headers.get("connection", "").lower().split(",")]
        if self.version == "HTTP/1.0":
            return "keep-alive" in options
        return "close" not in options

    def json(self):
        try:
            return json.loads(self.body)
        except ValueError:
            raise HttpError(400, "Tělo není platný JSON") from None

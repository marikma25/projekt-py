"""Objektová HTTP/1.1 response."""
import json
from email.utils import formatdate
from http import HTTPStatus


class Response:
    def __init__(self, body="", status=200,
                 content_type="text/plain; charset=utf-8", headers=None):
        self.status = status
        self.body = body.encode("utf-8") if isinstance(body, str) else body
        self.headers = {"Content-Type": content_type, **(headers or {})}

    @classmethod
    def html(cls, markup, status=200):
        return cls(markup, status, "text/html; charset=utf-8")

    @classmethod
    def json(cls, data, status=200):
        return cls(json.dumps(data, ensure_ascii=False), status,
                   "application/json")

    def to_bytes(self, keep_alive=True, include_body=True):
        """Složí stavový řádek, hlavičky, prázdný řádek a tělo."""
        headers = {
            **self.headers,
            "Date": formatdate(usegmt=True),
            "Content-Length": str(len(self.body)),
            "Connection": "keep-alive" if keep_alive else "close",
        }
        lines = [f"HTTP/1.1 {self.status} {HTTPStatus(self.status).phrase}"]
        for name, value in headers.items():
            if "\r" in value or "\n" in value:
                raise ValueError("Hlavička nesmí obsahovat konec řádku")
            lines.append(f"{name}: {value}")
        head = ("\r\n".join(lines) + "\r\n\r\n").encode("latin-1")
        return head + (self.body if include_body else b"")

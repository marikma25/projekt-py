"""Router postavený na radix tree (komprimovaná trie).

Cesty /hello a /help sdílejí uzel "/hel", ze kterého vedou větve "lo" a "p".
Část cesty zapsaná jako :name odpovídá libovolnému textu až po další lomítko.
"""
import re
from os.path import commonprefix

from request import HttpError


class Node:
    def __init__(self, prefix=""):
        self.prefix = prefix
        self.children = {}  # první znak prefixu -> Node
        self.param = None   # větev pro :parametr
        self.routes = {}    # metoda -> (handler, názvy parametrů)


class Router:
    def __init__(self):
        self.root = Node()

    def get(self, path):
        return self.route("GET", path)

    def post(self, path):
        return self.route("POST", path)

    def route(self, method, path):
        def decorator(handler):
            self.add(method, path, handler)
            return handler
        return decorator

    def add(self, method, path, handler):
        node, names = self.root, []
        for part in re.split(r"(:[A-Za-z_]\w*)", path):
            if part.startswith(":"):
                names.append(part[1:])
                node.param = node.param or Node()
                node = node.param
            elif part:
                node = self._insert(node, part)
        if method in node.routes:
            raise ValueError(f"Cesta {method} {path} už existuje")
        node.routes[method] = (handler, names)

    @staticmethod
    def _insert(node, text):
        while text:
            child = node.children.get(text[0])
            if child is None:
                child = node.children[text[0]] = Node(text)
                return child
            common = commonprefix([child.prefix, text])
            if common != child.prefix:  # rozdělení uzlu na společnou část
                middle = Node(common)
                child.prefix = child.prefix[len(common):]
                middle.children[child.prefix[0]] = child
                node.children[text[0]] = middle
                child = middle
            node, text = child, text[len(common):]
        return node

    def _find(self, node, path, values):
        if not path:
            return (node, values) if node.routes else None
        child = node.children.get(path[0])
        if child and path.startswith(child.prefix):  # pevná cesta má přednost
            found = self._find(child, path[len(child.prefix):], values)
            if found:
                return found
        if node.param:
            value, slash, rest = path.partition("/")
            if value:
                return self._find(node.param, slash + rest, values + [value])
        return None

    def dispatch(self, request):
        found = self._find(self.root, request.path, [])
        if not found:
            raise HttpError(404, "Stránka nenalezena")
        node, values = found
        route = node.routes.get(request.method)
        if route is None and request.method == "HEAD":
            route = node.routes.get("GET")
        if route is None:
            allowed = set(node.routes) | ({"HEAD"} if "GET" in node.routes else set())
            error = HttpError(405, "Metoda není povolena")
            error.headers = {"Allow": ", ".join(sorted(allowed))}
            raise error
        handler, names = route
        request.params = dict(zip(names, values))
        return handler(request)

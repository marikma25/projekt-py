from datetime import datetime
from html import escape

from response import Response
from router import Router
from server import Server

router = Router()


@router.get("/")
def index(request):
    return Response.html("""<!doctype html>
<html lang="cs">
<meta charset="utf-8">
<title>HTTP server</title>
<h1>Server běží</h1>
<ul>
  <li><a href="/hello/Petr">/hello/Petr</a></li>
  <li><a href="/api/time">/api/time</a></li>
</ul>
</html>""")


@router.get("/hello/:name")
def hello(request):
    name = escape(request.params["name"])
    return Response.html(f"""<!doctype html>
<html lang="cs">
<meta charset="utf-8">
<title>Pozdrav</title>
<h1>Ahoj, {name}!</h1>
</html>""")


@router.get("/api/time")
def time(request):
    return Response.json({"time": datetime.now().isoformat(timespec="seconds")})


@router.post("/api/echo")
def echo(request):
    return Response.json({"received": request.json()})


if __name__ == "__main__":
    Server(router).run()

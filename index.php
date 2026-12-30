<?php
// Front end k HTTP serveru v Pythonu. Request posílá PHP přes TCP socket.
const SERVER_HOST = '127.0.0.1';
const SERVER_PORT = 8080;
const METHODS = ['GET', 'HEAD', 'POST', 'DELETE'];
const EXAMPLES = [
    ['GET', '/hello/Petr'],
    ['GET', '/api/time'],
    ['POST', '/api/echo'],
    ['GET', '/neexistuje'],
];

function e(string $text): string
{
    return htmlspecialchars($text, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

function input(string $name, string $default): string
{
    $value = $_GET[$name] ?? $default;
    return is_string($value) ? $value : $default;
}

function build_request(string $method, string $path, string $body): string
{
    // Mezery, diakritika a konce řádků se v adrese musí zakódovat.
    $path = preg_replace_callback('/[^\x21-\x7e]/', function ($match) {
        return rawurlencode($match[0]);
    }, $path);

    $lines = [
        "$method $path HTTP/1.1",
        'Host: ' . SERVER_HOST . ':' . SERVER_PORT,
        'Connection: close',
    ];
    if ($method === 'POST') {
        $lines[] = 'Content-Type: application/json';
        $lines[] = 'Content-Length: ' . strlen($body);
    } else {
        $body = '';
    }
    return implode("\r\n", $lines) . "\r\n\r\n" . $body;
}

function send_request(string $request): ?string
{
    $socket = @stream_socket_client(
        'tcp://' . SERVER_HOST . ':' . SERVER_PORT, $code, $message, 3
    );
    if (!$socket) {
        return null;
    }
    stream_set_timeout($socket, 5);
    fwrite($socket, $request);
    $response = stream_get_contents($socket);
    fclose($socket);
    return $response === false || $response === '' ? null : $response;
}

$method = input('method', 'GET');
if (!in_array($method, METHODS, true)) {
    $method = 'GET';
}
$path = '/' . ltrim(input('path', '/hello/Petr'), '/');
$body = input('body', '{"zprava": "Ahoj"}');

$request = build_request($method, $path, $body);
$response = send_request($request);

if ($response === null) {
    $statusLine = 'Server neodpovídá.';
    $rest = 'Zkontroluj, že běží python main.py.';
    $failed = true;
} else {
    [$statusLine, $rest] = array_pad(explode("\r\n", $response, 2), 2, '');
    $failed = (int) substr($statusLine, 9, 3) >= 400;
}
?>
<!doctype html>
<html lang="cs">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>HTTP server v Pythonu</title>
<link rel="icon" href="data:,">
<style>
  :root {
    color-scheme: light dark;
    --bg: light-dark(#f3f5f1, #131a17);
    --panel: light-dark(#ffffff, #1b2420);
    --text: light-dark(#17211c, #e4ebe6);
    --muted: light-dark(#55635b, #9aaba1);
    --line: light-dark(#ccd5ce, #34423b);
    --accent: light-dark(#0b6b47, #6fd3a4);
    --on-accent: light-dark(#ffffff, #0d1f17);
    --error: light-dark(#a8321f, #ff9b87);
    --mono: ui-monospace, "Cascadia Mono", Consolas, monospace;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; padding: 48px 24px; background: var(--bg); color: var(--text);
    font: 16px/1.5 "Segoe UI", system-ui, sans-serif;
  }
  main { max-width: 1040px; margin: auto; }
  h1 { margin: 0; font-size: 32px; line-height: 1.2; }
  h2 { margin: 0 0 12px; font-size: 18px; }
  .intro { margin: 8px 0 32px; color: var(--muted); }
  .columns { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 3fr); gap: 40px; }
  .examples { display: grid; margin-bottom: 28px; border-top: 1px solid var(--line); }
  .examples a {
    padding: 10px 4px; border-bottom: 1px solid var(--line);
    color: inherit; font: 14px var(--mono); text-decoration: none;
  }
  .examples a:hover { color: var(--accent); }
  .examples b { display: inline-block; width: 64px; color: var(--accent); }
  label { display: block; margin-bottom: 4px; font-size: 14px; color: var(--muted); }
  .address { display: grid; grid-template-columns: 110px minmax(0, 1fr); gap: 12px; }
  input, select, textarea {
    width: 100%; padding: 10px; border: 1px solid var(--line); border-radius: 4px;
    background: var(--panel); color: var(--text); font: 15px var(--mono);
  }
  .body-field { display: none; margin-top: 16px; }
  form:has(option[value="POST"]:checked) .body-field { display: block; }
  textarea { display: block; min-height: 96px; resize: vertical; }
  .send {
    margin-top: 16px; padding: 10px 24px; border: 0; border-radius: 4px;
    background: var(--accent); color: var(--on-accent); font: 600 16px inherit;
    font-family: inherit; cursor: pointer;
  }
  :focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
  pre {
    margin: 0 0 24px; padding: 16px; border: 1px solid var(--line); border-radius: 4px;
    background: var(--panel); font: 14px/1.6 var(--mono);
    white-space: pre-wrap; overflow-wrap: anywhere;
  }
  .status { color: var(--accent); font-weight: 700; }
  .status.failed { color: var(--error); }
  @media (max-width: 760px) {
    body { padding: 28px 16px; }
    .columns { grid-template-columns: minmax(0, 1fr); }
  }
</style>
</head>
<body>
<main>
  <h1>HTTP server v Pythonu</h1>
  <p class="intro">Pošli request a podívej se, co server vrátí.</p>
  <div class="columns">
    <section>
      <h2>Adresy</h2>
      <div class="examples">
        <?php foreach (EXAMPLES as [$exampleMethod, $examplePath]): ?>
        <a href="?<?= e(http_build_query(['method' => $exampleMethod, 'path' => $examplePath])) ?>"><b><?= e($exampleMethod) ?></b><?= e($examplePath) ?></a>
        <?php endforeach ?>
      </div>
      <form>
        <div class="address">
          <div>
            <label for="method">Metoda</label>
            <select id="method" name="method">
              <?php foreach (METHODS as $option): ?>
              <option value="<?= e($option) ?>"<?= $option === $method ? ' selected' : '' ?>><?= e($option) ?></option>
              <?php endforeach ?>
            </select>
          </div>
          <div>
            <label for="path">Cesta</label>
            <input id="path" name="path" value="<?= e($path) ?>" required autocomplete="off" spellcheck="false">
          </div>
        </div>
        <div class="body-field">
          <label for="body">Tělo (JSON)</label>
          <textarea id="body" name="body" spellcheck="false"><?= "\n" . e($body) ?></textarea>
        </div>
        <button class="send">Odeslat</button>
      </form>
    </section>
    <section>
      <h2>Request</h2>
      <pre><?= e($request) ?></pre>
      <h2>Response</h2>
      <pre><span class="status<?= $failed ? ' failed' : '' ?>"><?= e($statusLine) ?></span><?= "\n" . e($rest) ?></pre>
    </section>
  </div>
</main>
</body>
</html>

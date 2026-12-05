"""Drive Blockbench headless: .bbmodel in, glTF or OBJ out.

Blockbench is served over local HTTP and driven by a headless Chromium. The two
programs stay separate (Blockbench is GPL-3, ours is not), and nothing here links
against its code.

Requires the vendored build (see vendor/gpl-blockbench/README.md) and a Chromium
binary; both paths are configurable through environment variables.
"""

import argparse
import contextlib
import functools
import http.server
import os
import socket
import socketserver
import subprocess
import sys
import threading
import time
import urllib.request

DEFAULT_BUILD = os.environ.get("BLOCKBENCH_DIR", "vendor/gpl-blockbench/src")
DEFAULT_CHROME = os.environ.get("CHROME", "/opt/pw-browsers/chromium-1248/chrome-linux64/chrome")

LAUNCH_ARGS = ["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
               "--use-gl=swiftshader", "--enable-unsafe-swiftshader"]


def _free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@contextlib.contextmanager
def serve(directory, port=None):
    port = port or _free_port()

    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):  # Blockbench pulls ~200 assets per run
            pass

    handler = functools.partial(QuietHandler, directory=directory)

    class Quiet(socketserver.TCPServer):
        allow_reuse_address = True

    with Quiet(("127.0.0.1", port), handler) as httpd:
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            deadline = time.time() + 10
            while time.time() < deadline:
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1).read(1)
                    break
                except Exception:
                    time.sleep(0.1)
            yield f"http://127.0.0.1:{port}/"
        finally:
            httpd.shutdown()
            thread.join(timeout=2)


COMPILE_JS = """async (args) => {
  try {
    await Codecs.project.parse(args.text, {path: args.name});
    const payload = await Codecs[args.codec].compile();
    let text = null;
    if (typeof payload === 'string') {
      text = payload;
    } else if (payload && payload.arrayBuffer) {
      const bytes = new Uint8Array(await payload.arrayBuffer());
      let s = '';
      for (const b of bytes) s += String.fromCharCode(b);
      text = 'base64:' + btoa(s);
    }
    return {ok: true, elements: Project.elements.length, payload: text};
  } catch (e) {
    return {ok: false, err: String(e && e.stack || e)};
  }
}"""


def convert(text, kind="gltf", build_dir=None, chrome=None, timeout_ms=20000):
    """Return (element_count, exported_text_or_bytes). kind is 'gltf' or 'obj'."""
    from playwright.sync_api import sync_playwright  # lazy: tests run without it

    build_dir = build_dir or DEFAULT_BUILD
    if not os.path.isdir(build_dir):
        raise FileNotFoundError(f"مجلد بناء Blockbench غير موجود: {build_dir}")
    chrome = chrome or DEFAULT_CHROME

    with serve(build_dir) as url, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chrome, headless=True, args=LAUNCH_ARGS)
        page = browser.new_page()
        page.goto(url, wait_until="load")
        page.wait_for_timeout(3500)
        result = page.evaluate(COMPILE_JS, {"text": text, "name": "model.bbmodel", "codec": kind})
        browser.close()

    if not result.get("ok"):
        raise RuntimeError(f"Blockbench رفض التحويل: {result.get('err')}")
    payload = result["payload"] or ""
    if payload.startswith("base64:"):
        import base64

        payload = base64.b64decode(payload[7:])
    if not payload:
        raise RuntimeError(
            f"Blockbench أعاد مخرجًا فارغًا بصيغة {kind}: لا تُكتب ملفات فارغة، استخدم gltf")
    return result["elements"], payload


def convert_file(path, out_path=None, kind=None):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    kind = kind or ("obj" if str(path).endswith(".obj") else "gltf")
    elements, payload = convert(text, kind=kind)
    out_path = out_path or os.path.splitext(path)[0] + (".obj" if kind == "obj" else ".gltf")
    mode = "wb" if isinstance(payload, bytes) else "w"
    kwargs = {} if isinstance(payload, bytes) else {"encoding": "utf-8"}
    with open(out_path, mode, **kwargs) as fh:
        fh.write(payload)
    return elements, out_path


def main(argv=None):
    parser = argparse.ArgumentParser(prog="factory.blockbench.convert")
    parser.add_argument("input")
    parser.add_argument("--out")
    parser.add_argument("--kind", choices=["gltf", "obj"], default=None)
    args = parser.parse_args(argv)
    try:
        elements, out = convert_file(args.input, args.out, args.kind)
    except Exception as exc:  # noqa: BLE001 - one message for the CLI
        print(f"فشل التحويل: {exc}", file=sys.stderr)
        return 1
    print(f"عناصر: {elements} → {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

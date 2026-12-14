"""Serve this folder and open the 3D viewer in your browser.

Run by double-clicking START_VIEWER.bat, or:  python start_viewer.py
Press Ctrl+C to stop the server.
"""
import http.server, socketserver, threading, webbrowser, os

os.chdir(os.path.dirname(os.path.abspath(__file__)))


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".glb": "model/gltf-binary",
        ".gltf": "model/gltf+json",
        ".js": "text/javascript",
        ".html": "text/html",
    }

    def log_message(self, *args):
        pass


with socketserver.TCPServer(("127.0.0.1", 0), Handler) as httpd:
    url = "http://127.0.0.1:%d/viewer.html" % httpd.server_address[1]
    print("=" * 52)
    print(" 3D viewer running at:", url)
    print(" Press Ctrl+C in this window to stop.")
    print("=" * 52)
    threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped.")

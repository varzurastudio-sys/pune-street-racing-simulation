"""Double-click, or run  python3 play.py  - serves web/ on this computer only and opens the game."""
import http.server, functools, os, webbrowser
http.server.SimpleHTTPRequestHandler.extensions_map['.js'] = 'text/javascript'
H = functools.partial(http.server.SimpleHTTPRequestHandler, directory=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'web'))
s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); u = f'http://127.0.0.1:{s.server_port}/'; print('Playing at', u, '- press Ctrl+C to stop'); webbrowser.open(u); s.serve_forever()

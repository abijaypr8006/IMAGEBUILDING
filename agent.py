"""BOOBS local desktop server. Python 3.11+, standard library only."""
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
import select
import socket
import subprocess
import sys
import threading
import time

import desktop
from prompts import prepare, unpack
from setup_model import ROOT, ASSETS

WEB = Path(__file__).resolve().parent / 'web'
TYPES = {'index.html':'text/html','studio.js':'text/javascript','style.css':'text/css','font.css':'text/css'}
HOST = '127.0.0.1'
PORT = desktop.PORT


class Engine:
    def __init__(self):
        self.lock = threading.Lock()
        self.process = None
        self.key = secrets.token_urlsafe(32)
        self.port = None
        self.ready = False
        self.message = 'Loading Qwen3-VL locally…'
        self.closed = False

    def stop(self):
        self.closed = True
        if self.process and self.process.poll() is None:
            self.process.terminate()
            self.process.wait(timeout=10)

    def start(self):
        exe = ROOT/'llama'/'llama-server.exe'
        while not self.closed:
            if not exe.exists() or any(not (ROOT/name).exists() or (ROOT/name).stat().st_size!=size
                                       for name,_,size,_ in ASSETS[1:]):
                self.message = 'Model files missing. Run Setup.cmd or wait for setup to finish.'
                time.sleep(3)
                continue
            self.message = 'Loading Qwen3-VL locally…'
            with socket.socket() as sock:
                sock.bind((HOST,0))
                self.port = sock.getsockname()[1]
            cmd = [str(exe),'-m','qwen.gguf','--mmproj','vision.gguf','--alias','boobs',
                   '--host',HOST,'--port',str(self.port),'--api-key',self.key,
                   '--offline','--no-ui','--no-agent','--parallel','1','--ctx-size','8192',
                   '--log-disable','--jinja']
            try:
                self.process = subprocess.Popen(cmd,cwd=ROOT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),
                                                stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            except OSError:
                self.message = 'Unable to start llama.cpp. Run Setup.cmd and restart the agent.'
                return
            while self.process.poll() is None and not self.closed:
                if not self.ready:
                    conn = http.client.HTTPConnection(HOST,self.port,timeout=2)
                    try:
                        conn.request('GET','/health',headers={'Authorization':'Bearer '+self.key})
                        if conn.getresponse().status==200:
                            self.message = 'Ready. Prompts and images are processed on this computer.'
                            self.ready = True
                    except (OSError,http.client.HTTPException):
                        pass
                    finally:
                        conn.close()
                time.sleep(1)
            self.ready = False
            self.message = 'Local inference stopped. Retrying in 30 seconds.'
            time.sleep(30)

    def generate(self, data, client):
        payload = prepare(data)
        if not self.ready:
            raise RuntimeError(self.message)
        if not self.lock.acquire(False):
            raise RuntimeError('The model is busy. Wait for the current generation to finish.')
        conn = http.client.HTTPConnection(HOST,self.port,timeout=900)
        finished = threading.Event()
        try:
            conn.request('POST','/v1/chat/completions',json.dumps(payload).encode(),
                         {'Authorization':'Bearer '+self.key,'Content-Type':'application/json'})
            engine_socket = conn.sock

            def cancel_if_disconnected():
                while not finished.wait(.3):
                    try:
                        if select.select([client],[],[],0)[0] and not client.recv(1,socket.MSG_PEEK):
                            engine_socket.shutdown(socket.SHUT_RDWR)
                            return
                    except (OSError,ValueError):
                        return

            threading.Thread(target=cancel_if_disconnected,daemon=True).start()
            response = conn.getresponse()
            if response.status!=200:
                raise RuntimeError('The local model rejected this request. Try a shorter brief or a new chat.')
            return unpack(json.load(response),data)
        finally:
            finished.set()
            conn.close()
            self.lock.release()


engine = Engine()


class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def reply(self,status,payload,mime='application/json'):
        if not isinstance(payload,bytes):
            payload = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(payload)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; img-src 'self' data:; font-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        try:
            self.wfile.write(payload)
        except OSError:
            pass

    def allowed(self):
        return self.headers.get('Host')==f'{HOST}:{PORT}' and self.headers.get('Origin',desktop.URL)==desktop.URL

    def do_GET(self):
        if not self.allowed():
            return self.reply(403,{})
        if self.path=='/api/status':
            return self.reply(200,dict(agent='BOOBS',ready=engine.ready,message=engine.message,hotkey=desktop.hotkey))
        if self.path=='/favicon.ico':
            return self.reply(204,b'')
        name = 'index.html' if self.path=='/' else self.path[1:]
        if name not in TYPES:
            return self.reply(404,{})
        self.reply(200,(WEB/name).read_bytes(),TYPES[name])

    def do_POST(self):
        if not self.allowed() or self.headers.get('Origin')!=desktop.URL or self.headers.get_content_type()!='application/json':
            return self.reply(403,{'error':'Use the local studio.'})
        if self.path=='/api/quit':
            self.reply(200,{})
            return self.server.shutdown()
        if self.path!='/api/generate':
            return self.reply(404,{})
        try:
            length = int(self.headers.get('Content-Length','0'))
            if not 0<length<=5_000_000:
                return self.reply(413,{'error':'Try a smaller reference.'})
            data = json.loads(self.rfile.read(length))
            result = engine.generate(data,self.connection)
        except (ValueError,RecursionError) as exc:
            return self.reply(400,{'error':str(exc)[:180]})
        except RuntimeError as exc:
            return self.reply(503,{'error':str(exc)})
        except (OSError,http.client.HTTPException):
            return self.reply(502,{'error':'Connection to the model interrupted. Try again.'})
        self.reply(200,result)


class Studio(ThreadingHTTPServer):
    allow_reuse_address = False

    def handle_error(self,request,client_address):
        # Do not log request bodies or model output.
        if sys.stderr:
            print('Request interrupted.',file=sys.stderr)


def main():
    try:
        server = Studio((HOST,PORT),Handler)
    except OSError:
        conn = http.client.HTTPConnection(HOST,PORT,timeout=3)
        try:
            conn.request('GET','/api/status')
            if json.load(conn.getresponse()).get('agent')=='BOOBS':
                desktop.show()
                return
        finally:
            conn.close()
        raise
    with server:
        threading.Thread(target=engine.start,daemon=True).start()
        threading.Thread(target=desktop.listen,daemon=True).start()
        if '--background' not in sys.argv:
            threading.Timer(.4,desktop.show).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            engine.stop()


if __name__=='__main__':
    main()

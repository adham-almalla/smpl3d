"""Talk to a Smpl3D started with --control: python3 ctl.py METHOD '{"json": "params"}'."""
import json, os, socket, sys
W = os.environ.get('SMPL3D_PREVIEW_DIR', os.path.expanduser('~/Library/Caches/Smpl3DPreview'))
PORT = int(os.environ.get('PORT', '47901'))
def call(method, params=None, timeout=600):
    tok = open(f'{W}/ctl/{PORT}.token').read().strip()
    s = socket.create_connection(('127.0.0.1', PORT), timeout=timeout)
    s.sendall((json.dumps({'id': 1, 'method': method, 'params': params or {}, 'token': tok}) + '\n').encode())
    buf = b''
    while b'\n' not in buf:
        chunk = s.recv(1 << 20)
        if not chunk:
            break
        buf += chunk
    s.close()
    return json.loads(buf.split(b'\n')[0])
if __name__ == '__main__':
    r = call(sys.argv[1], json.loads(sys.argv[2]) if len(sys.argv) > 2 else {})
    out = json.dumps(r)
    print(out if os.environ.get('FULL') else out[:1500])

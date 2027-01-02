# -*- coding: utf-8 -*-
"""
桩服 GM socket 探针。本地 GM 端口默认 44210；一行协议：`gm {json}\n`，回 JSON。

用法：
    python gm_req.py '{"op":"status"}'
    python gm_req.py '{"op":"shenmo","camp":2,"level":100,"enabled":true}'
    python gm_req.py '{"op":"transform"}'

注意：变身前通常要先 shenmo 落技能，再 transform 才会下发变身帧。
"""
import socket, json, sys

sys.stdout.reconfigure(encoding='utf-8')
GM_HOST = '127.0.0.1'
GM_PORT = 44210


def gm(req: dict, port: int = GM_PORT):
    with socket.create_connection((GM_HOST, port), 3) as sock:
        sock.settimeout(30)
        sock.sendall(('gm ' + json.dumps(req, ensure_ascii=False) + '\n').encode('utf8'))
        sock.shutdown(socket.SHUT_WR)
        b = []
        while True:
            x = sock.recv(65536)
            if not x:
                break
            b.append(x)
    return json.loads(b''.join(b))


if __name__ == '__main__':
    req = json.loads(sys.argv[1])
    print(json.dumps(gm(req), ensure_ascii=False))

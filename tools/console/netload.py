#!/usr/bin/env python3
"""Sends a .3dsx to the Homebrew Launcher's netloader and starts it, without Docker.

  tools/console/netload.py <console address> [file]      (default: port/sh23ds.3dsx)

The same exchange as devkitPro's 3dslink (TCP port 17491), which tools/console/deploy.sh runs in the
build image: the file's name (length, then the bytes), its size, a status word back from the
console, the file as one zlib stream in length-prefixed chunks, a status word back, then the
program's argv ("3dslink:/<name>"). All numbers are little-endian 32-bit. Press Y in the Homebrew
Launcher first; it shows its address while it waits.
"""
import os
import socket
import struct
import sys
import zlib

PORT = 17491
CHUNK = 16 * 1024
ERRORS = {-1: 'the console could not create the file', -2: 'not enough space on the SD card',
          -3: 'not enough memory'}


def recv_i32(s):
    b = b''
    while len(b) < 4:
        part = s.recv(4 - len(b))
        if not part:
            raise SystemExit('the console closed the connection')
        b += part
    return struct.unpack('<i', b)[0]


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__.strip().split('\n\n')[1])
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    host = sys.argv[1]
    path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(root, 'port', 'sh23ds.3dsx')
    name = os.path.basename(path).encode()
    with open(path, 'rb') as f:
        data = f.read()
    try:
        s = socket.create_connection((host, PORT), timeout=30)
    except OSError as e:
        raise SystemExit('%s:%d: %s (is the launcher waiting? press Y in it)' % (host, PORT, e))
    with s:
        s.sendall(struct.pack('<i', len(name)) + name + struct.pack('<i', len(data)))
        r = recv_i32(s)
        if r != 0:
            raise SystemExit(ERRORS.get(r, 'the console answered %d' % r))
        comp = zlib.compressobj(6)
        sent = 0

        def send(out):
            nonlocal sent
            for i in range(0, len(out), CHUNK):
                piece = out[i:i + CHUNK]
                s.sendall(struct.pack('<i', len(piece)) + piece)
                sent += len(piece)

        for i in range(0, len(data), CHUNK):
            send(comp.compress(data[i:i + CHUNK]))
        send(comp.flush())
        r = recv_i32(s)
        argv = b'3dslink:/' + name + b'\0'
        s.sendall(struct.pack('<i', len(argv)) + argv)
    print('sent %s, %d bytes (%d compressed), console said %d' % (name.decode(), len(data), sent, r))


main()

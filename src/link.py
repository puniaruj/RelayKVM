# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
import ssl, socket, secrets, struct, time, select, ipaddress, hashlib

PORT = 49238
FRAME = struct.Struct("!cii")
CIPHER = "ECDHE-PSK-CHACHA20-POLY1305"
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

def code():
    return "-".join("".join(secrets.choice(ALPHABET) for _ in range(5)) for _ in range(4))

def validate(password):
    if not password:
        raise ValueError("Enter a pairing code.")
    return password

def context(server, password):
    if not getattr(ssl, "HAS_PSK", False):
        raise RuntimeError("Install Python 3.13 or newer with OpenSSL PSK support.")
    key = hashlib.scrypt(validate(password).encode(),salt=b"RelayKVM/pair/v3",
                         n=32768,r=8,p=1,maxmem=67108864,dklen=32)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER if server else ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ctx.maximum_version = ssl.TLSVersion.TLSv1_2
    ctx.set_ciphers(CIPHER)
    ctx.options |= ssl.OP_NO_TICKET
    if server:
        ctx.set_psk_server_callback(lambda identity: key if identity == "relay5" else b"")
    else:
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        ctx.set_psk_client_callback(lambda hint: ("relay5", key))
    return ctx

def private(host):
    ip = ipaddress.IPv4Address(host)
    if not any(ip in ipaddress.ip_network(n) for n in
               ("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16","100.64.0.0/10","127.0.0.0/8")):
        raise ValueError("Use a private Wi-Fi or Tailscale IPv4 address.")
    return str(ip)

def secure(raw, ctx, server):
    raw.settimeout(4)
    raw.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    s = ctx.wrap_socket(raw, server_side=server)
    if s.cipher()[0] != CIPHER:
        s.close()
        raise ConnectionError("Unexpected cipher")
    s.settimeout(1.5)
    return s

def pump(s, stopped, handle, drain=lambda: b"", channel=None, wake=None):
    buf = bytearray()
    last = time.monotonic()
    beat = 0
    while not stopped.is_set():
        now = time.monotonic()
        if now-last > 2.5:
            raise TimeoutError("Peer stopped responding")
        data = drain()
        if channel:
            data += channel.drain()
            data += channel.files.drain()
        # Poll only during bulk transfers. A sender's input queue wakes select
        # immediately. An idle peer otherwise sleeps until its heartbeat.
        bulk = bool(data)
        if now >= beat:
            data += FRAME.pack(b"H",0,0)
            beat = now + .4
        if data:
            s.sendall(data)
        wait = .003 if bulk else min(.4,max(0,beat-time.monotonic()))
        if not s.pending():
            ready = select.select([s,wake] if wake else [s],[],[],wait)[0]
            if wake and wake in ready:
                wake.recv(4096)
            if s not in ready:
                continue
        chunk = s.recv(16384)
        if not chunk:
            raise ConnectionError("Disconnected")
        buf.extend(chunk)
        while len(buf) >= FRAME.size:
            op,a,b = FRAME.unpack_from(buf)
            if op in (b"C",b"F"):
                if not channel or not 0<a<=16384:
                    raise ConnectionError("Unexpected clipboard packet")
                if len(buf)<FRAME.size+a:
                    break
                if op==b"F":
                    channel.files.receive(b,bytes(buf[FRAME.size:FRAME.size+a]))
                else:
                    channel.receive(b,buf[FRAME.size:FRAME.size+a])
                del buf[:FRAME.size+a]
                continue
            del buf[:FRAME.size]
            if op==b"E" and channel:
                channel.peer = bool(a)
            elif op == b"H":
                last = time.monotonic()
            else:
                handle(op,a,b)

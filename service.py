import subprocess, re, socket, link
def addresses():
    result = []
    for ip in re.findall(r"\binet (\d+\.\d+\.\d+\.\d+)",subprocess.check_output(
            ["/sbin/ifconfig"],text=True)):
        try:
            if not ip.startswith("127.") and link.private(ip):
                result.append(ip)
        except ValueError:
            pass
    return list(dict.fromkeys(result))

def receive(ip,password,stop,report):
    from receiver import Mac
    mac = Mac()
    ctx = link.context(True,password)
    with socket.socket() as listener:
        listener.bind((link.private(ip),link.PORT))
        listener.listen(2)
        listener.settimeout(.3)
        report("Waiting for Windows to pair…")
        while not stop.is_set():
            try:
                raw,peer = listener.accept()
            except socket.timeout:
                continue
            with raw:
                try:
                    link.private(peer[0])
                    s = link.secure(raw,ctx,True)
                except (OSError,ValueError):
                    report("Pairing failed. Check the code and retry.")
                    continue
                with s:
                    listener.close()
                    report("Paired with "+peer[0]+"   /   Windows active")
                    def handle(op,a,b):
                        mac.handle(op,a,b)
                        if op==b"S":
                            report(("Mac active" if a else "Windows active")+"   /   "+peer[0])
                    try:
                        link.pump(s,stop,handle)
                    finally:
                        mac.reset()
                return


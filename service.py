import subprocess, re, socket, link, threading, ssl

def connect(ip,password,stop,report):
    from controller import Control
    ctx = link.context(False,password)
    with socket.create_connection((link.private(ip),link.PORT),4) as raw:
        with link.secure(raw,ctx,False) as s:
            if stop.is_set():
                return
            control = Control(stop,report)
            worker = threading.Thread(target=control.run,daemon=True)
            worker.start()
            try:
                if not control.ready.wait(2):
                    raise RuntimeError("Windows input hooks did not start.")
                if control.error:
                    raise control.error
                report("Windows active   /   F8 to switch")
                link.pump(s,stop,lambda *args:None,control.drain)
            finally:
                stop.set()
                worker.join(1)

def run(ip,password,cancel,report,server,retry):
    delay = 2
    while not cancel.is_set():
        class Session(threading.Event):
            def is_set(self):
                return cancel.is_set() or super().is_set()
        def progress(message):
            nonlocal delay
            delay = 2
            report(message)
        try:
            (receive if server else connect)(ip,password,Session(),progress)
            reason = "Disconnected"
        except ssl.SSLError:
            reason = "Check your code and both app versions"
        except (PermissionError,RuntimeError,ValueError) as exc:
            report(str(exc))
            return
        except OSError:
            reason = "Waiting for the network" if server else "Mac unavailable"
        if cancel.is_set():
            return
        if not retry:
            report(reason)
            return
        report(f"{reason} · Retrying in {delay}s")
        cancel.wait(delay)
        delay = min(delay*2,30)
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
        listener.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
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


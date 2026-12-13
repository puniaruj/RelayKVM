import sys, subprocess, re, socket, ssl, threading, queue
import tkinter as tk
from tkinter import ttk
import link
from pathlib import Path
import os

WIN = sys.platform == "win32"

def connect(ip,password,stop,report):
    from controller import Control
    ctx = link.context(False,password)
    target = link.private(ip)
    report(f"Connecting to {target}…")
    try:
        raw = socket.create_connection((target,link.PORT),4)
    except ConnectionRefusedError:
        raise RuntimeError(f"{target} refused the connection. Start pairing on the Mac.")
    except TimeoutError:
        raise RuntimeError(f"No reply from {target}. Check Mac network access.")
    except PermissionError:
        raise RuntimeError(f"Windows blocked the connection to {target}.")
    with raw:
        report(f"Reached {target}. Checking pairing code…")
        with link.secure(raw,ctx,False) as s:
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

class App:
    def __init__(self,root):
        self.root = root
        self.worker = None
        self.messages = queue.SimpleQueue()
        self.closing = False
        root.title("Relay  ·  "+("Windows" if WIN else "Mac"))
        root.configure(bg="#112438")
        root.resizable(False,False)
        font = "Segoe UI" if WIN else "Helvetica Neue"
        panel = tk.Frame(root,bg="#112438",padx=32,pady=26)
        panel.pack()
        def label(text,size=11,color="#edf6fc",bold=False,top=0):
            w = tk.Label(panel,text=text,bg="#112438",fg=color,
                         font=(font,size,"bold" if bold else "normal"),
                         anchor="w",justify="left",wraplength=405)
            w.pack(fill="x",pady=(top,0))
            return w
        label("RELAY     /     "+("CONTROLLER" if WIN else "RECEIVER"),10,"#59e3c4",True)
        label("Windows   ↔   Mac",23,bold=True,top=8)
        label("F8 switches both devices. Ctrl + Esc returns to Windows." if WIN else
              "Choose your Wi-Fi or Tailscale address and start pairing.",11,"#c5d4df",top=5)
        label("Mac IPv4 address",10,bold=True,top=22)
        self.address = ttk.Entry(panel,width=34,font=(font,13)) if WIN else ttk.Combobox(
            panel,width=32,font=(font,13),values=addresses())
        self.address.pack(fill="x",ipady=5,pady=5)
        if WIN:
            self.saved = Path(os.getenv("LOCALAPPDATA",str(Path.home()))) / "RelayKVM" / "address.txt"
            try:
                self.address.insert(0,link.private(self.saved.read_text().strip()))
            except (OSError,ValueError):
                pass
            self.address.bind("<KeyRelease>",self.check_address)
        if not WIN and self.address["values"]:
            self.address.current(0)
        label("Pairing code",10,bold=True,top=9)
        self.password = ttk.Entry(panel,font=("Consolas" if WIN else "Menlo",14))
        self.password.pack(fill="x",ipady=5,pady=5)
        if not WIN:
            self.password.configure(state="readonly")
        self.start = "Connect" if WIN else "Start pairing"
        self.action = ttk.Button(panel,text=self.start,command=self.toggle)
        self.action.pack(fill="x",ipady=7,pady=(16,4))
        self.status = label("Local control" if WIN else "Receiver off",11,"#59e3c4",True,10)
        self.status.configure(height=3)
        if WIN:
            import pystray
            from pystray._util import win32
            class Tray(pystray.Icon):
                def _create_window(self,atom):
                    # Relay runs unelevated and needs no privileged message filter.
                    return win32.CreateWindowEx(0,atom,None,win32.WS_POPUP,
                        0,0,0,0,0,None,win32.GetModuleHandle(None),None)
            from PIL import Image
            icon = Image.open(Path(__file__).with_name("relay.png"))
            self.tray = Tray("Relay",icon,"Relay • Local control",pystray.Menu(
                pystray.MenuItem("Show Relay",lambda: self.messages.put("!show"),default=True),
                pystray.MenuItem("Disconnect",lambda: self.messages.put("!stop")),
                pystray.MenuItem("Quit Relay",lambda: self.messages.put("!quit"))))
            def run_tray():
                try:
                    self.tray.run()
                except Exception:
                    self.messages.put("!fallback")
            threading.Thread(target=run_tray,daemon=True).start()
            root.iconphoto(True,tk.PhotoImage(file=str(Path(__file__).with_name("relay.png"))))
            label("Win + Space   Spotlight      Alt + Tab   Switch apps",10,"#c5d4df",top=6)
            bar = tk.Frame(panel,bg="#112438")
            bar.pack(fill="x",pady=(14,0))
            self.hide = ttk.Button(bar,text="Hide to tray",command=root.withdraw)
            self.hide.pack(side="left")
            ttk.Button(bar,text="Quit Relay",command=self.close).pack(side="right")
        root.protocol("WM_DELETE_WINDOW",root.withdraw if WIN else self.close)
        root.after(80,self.poll)

    def check_address(self,event=None):
        ip = self.address.get().strip()
        try:
            link.private(ip)
        except ValueError:
            self.status.configure(text=f"Check address '{ip}'. Expected a private IPv4 address.")
            return False
        self.status.configure(text=f"Ready to connect to {ip}")
        return True

    def close(self):
        self.closing = True
        if WIN:
            self.tray.stop()
        if self.worker:
            self.stop.set()
        else:
            self.root.destroy()

    def toggle(self):
        if self.worker:
            self.stop.set()
            self.action.configure(state="disabled")
            return
        if WIN and not self.check_address():
            return
        self.stop = threading.Event()
        if not WIN:
            self.password.configure(state="normal")
            self.password.delete(0,"end")
            self.password.insert(0,link.code())
        args = self.address.get().strip(),self.password.get(),self.stop,self.messages.put
        self.password.configure(state="readonly")
        self.address.configure(state="disabled")
        self.action.configure(text="Disconnect" if WIN else "Stop receiver")
        self.status.configure(text="Connecting…" if WIN else "Starting…")
        def run():
            result = "Disconnected   /   Local control"
            try:
                (connect if WIN else receive)(*args)
            except ssl.SSLError:
                result = "Pairing failed. Check the code and Python version."
            except (TimeoutError,ConnectionRefusedError):
                result = "No response. Check the Mac address, receiver and firewall."
            except Exception as e:
                result = str(e)
            self.messages.put((result,))
        self.worker = threading.Thread(target=run,daemon=True)
        self.worker.start()

    def poll(self):
        while not self.messages.empty():
            msg = self.messages.get()
            if msg=="!fallback":
                self.root.protocol("WM_DELETE_WINDOW",self.close)
                self.root.deiconify()
                self.hide.configure(text="Minimize",command=self.root.iconify)
                self.status.configure(text="Tray unavailable. Minimize to keep Relay running.")
                continue
            if msg=="!show":
                self.root.deiconify()
                self.root.lift()
                continue
            if msg=="!quit":
                self.close()
                return
            if msg=="!stop":
                if self.worker:
                    self.stop.set()
                continue
            if WIN and isinstance(msg,str) and msg.startswith("Windows active"):
                try:
                    self.saved.parent.mkdir(exist_ok=True)
                    self.saved.write_text(self.address.get().strip())
                except OSError:
                    pass
            if isinstance(msg,tuple):
                self.worker = None
                self.address.configure(state="normal")
                self.password.configure(state="normal")
                if not WIN:
                    self.password.delete(0,"end")
                    self.password.configure(state="readonly")
                self.action.configure(text=self.start,state="normal")
                msg = msg[0]
            self.status.configure(text=msg)
            if WIN:
                self.tray.title = ("Relay • "+msg)[:62]
        if self.closing and not self.worker:
            self.root.destroy()
        else:
            self.root.after(80,self.poll)

if __name__ == "__main__":
    if WIN:
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()
    root = tk.Tk()
    ui = App(root)
    if "--smoke-test" in sys.argv:
        root.withdraw()
        root.after(1000,ui.close)
    root.mainloop()

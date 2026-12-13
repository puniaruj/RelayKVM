"""Native macOS menu bar receiver. Keep UI updates on the main run loop."""
import threading
import queue
import sys
import AppKit as A
from Foundation import NSObject, NSTimer, NSURL
import service
import link

class Delegate(NSObject):
    def applicationDidFinishLaunching_(self, notification):
        self.events = queue.SimpleQueue()
        self.worker = None
        self.quitting = False
        self.bar = A.NSStatusBar.systemStatusBar().statusItemWithLength_(A.NSVariableStatusItemLength)
        self.bar.button().setTitle_("⇄ Relay")
        self.menu = A.NSMenu.alloc().init()
        self.menu.setAutoenablesItems_(False)
        self.bar.setMenu_(self.menu)
        self.status = self.item_action_("Receiver off",None)
        self.code = self.item_action_("No pairing code",None)
        self.action = self.item_action_("Start pairing","toggle:")
        self.menu.addItem_(A.NSMenuItem.separatorItem())
        self.network = self.item_action_("Mac address",None)
        self.sub = A.NSMenu.alloc().init()
        self.network.setSubmenu_(self.sub)
        self.network.setEnabled_(True)
        self.refresh = self.item_action_("Refresh addresses","refresh:")
        self.refresh_(None)
        self.menu.addItem_(A.NSMenuItem.separatorItem())
        self.item_action_("Open Accessibility settings…","access:")
        self.item_action_("Quit Relay","quit:")
        self.timer = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            0.15,self,"poll:",None,True)

    def item_action_(self,title,action):
        item = self.menu.addItemWithTitle_action_keyEquivalent_(title,action,"")
        item.setTarget_(self)
        item.setEnabled_(bool(action))
        return item

    def refresh_(self,sender):
        self.sub.removeAllItems()
        ips = service.addresses()
        self.ip = None
        for ip in ips:
            item = self.sub.addItemWithTitle_action_keyEquivalent_(ip,"selectAddress:","")
            item.setTarget_(self)
            if self.ip is None:
                self.selectAddress_(item)
        if not ips:
            self.network.setTitle_("No private address found")
        self.action.setEnabled_(bool(ips))

    def selectAddress_(self,item):
        self.ip = item.title()
        self.network.setTitle_("Mac address    "+self.ip)
        for entry in self.sub.itemArray():
            entry.setState_(int(entry.title()==self.ip))

    def access_(self,sender):
        url = NSURL.URLWithString_("x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility")
        A.NSWorkspace.sharedWorkspace().openURL_(url)

    def toggle_(self,sender):
        if self.worker:
            self.stop.set()
            self.action.setEnabled_(False)
            return
        self.stop = threading.Event()
        password = link.code()
        self.code.setTitle_("Code    "+password)
        self.action.setTitle_("Stop receiver")
        self.network.setEnabled_(False)
        self.refresh.setEnabled_(False)
        self.status.setTitle_("Starting…")
        def run():
            message = "Receiver off"
            try:
                service.receive(self.ip,password,self.stop,self.events.put)
            except PermissionError:
                message = "Allow Relay in Accessibility settings"
            except (ConnectionError,TimeoutError):
                message = "Disconnected • Start pairing again"
            except Exception as e:
                message = str(e)
            self.events.put((message,))
        self.worker = threading.Thread(target=run,daemon=True)
        self.worker.start()

    def poll_(self,timer):
        while not self.events.empty():
            msg = self.events.get()
            if isinstance(msg,tuple):
                self.worker = None
                self.code.setTitle_("No pairing code")
                self.action.setTitle_("Start pairing")
                self.action.setEnabled_(True)
                self.network.setEnabled_(True)
                self.refresh.setEnabled_(True)
                self.bar.button().setTitle_("⇄ Relay")
                self.status.setTitle_(msg[0])
                if self.quitting:
                    A.NSApplication.sharedApplication().terminate_(None)
                continue
            if msg.startswith(("Paired","Windows active","Mac active")):
                self.code.setTitle_("F8 switches control")
                self.bar.button().setTitle_("⇄ Mac" if msg.startswith("Mac") else "⇄ PC")
            else:
                self.bar.button().setTitle_("⇄ Pair")
            self.status.setTitle_(msg)

    def quit_(self,sender):
        if self.worker:
            self.quitting = True
            self.stop.set()
        else:
            A.NSApplication.sharedApplication().terminate_(None)

if __name__=="__main__":
    app = A.NSApplication.sharedApplication()
    app.setActivationPolicy_(A.NSApplicationActivationPolicyAccessory)
    delegate = Delegate.alloc().init()
    app.setDelegate_(delegate)
    if "--smoke-test" in sys.argv:
        import receiver
        link.context(True,link.code())
        delegate.applicationDidFinishLaunching_(None)
        assert delegate.menu.numberOfItems() >= 8
    else:
        app.run()

# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
"""One incoming and one outgoing stream per peer. All disk I/O runs on the link thread."""
from collections import deque
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
from queue import SimpleQueue, Empty
import re
import secrets
import shutil
import sys
import tempfile
import time
import unicodedata
from link import FRAME

OFFER, YES, NO, DATA, END, OK, ABORT, ACK = range(1,9)
BLOCK = 16368
MAX_SIZE = 2**40
TIMEOUT = 120


def valid(name):
    return (type(name) is str and 0 < len(name.encode()) <= 240
            and not name.startswith(".") and name==name.strip().rstrip(".")
            and not any(unicodedata.category(c).startswith("C") or c in '<>:"/\\|?*' for c in name)
            and not re.fullmatch(r"(?i)CON|PRN|AUX|NUL|COM[0-9¹²³]|LPT[0-9¹²³]",name.split(".")[0].rstrip()))


@dataclass
class Job:
    token: bytes
    name: str
    size: int
    copied: bool
    path: Path = None
    file: object = None
    count: int = 0
    ack: int = 0
    pct: int = -1
    digest: object = field(default_factory=hashlib.sha256)
    deadline: float = field(default_factory=lambda:time.monotonic()+TIMEOUT)

    def close(self,discard=False):
        if self.file:
            self.file.close()
            self.file = None
        if discard and self.path:
            self.path.unlink(missing_ok=True)


def mark(path):
    if sys.platform=="win32":
        with open(str(path)+":Zone.Identifier","w") as stream:
            stream.write("[ZoneTransfer]\nZoneId=3\n")
    elif sys.platform=="darwin":
        import subprocess
        result = subprocess.run(["/usr/bin/xattr","-w","com.apple.quarantine",
                                 f"0081;{int(time.time()):x};Relay;",str(path)],timeout=2)
        if result.returncode:
            raise OSError("Unable to mark the downloaded file")


class Transfers:
    def __init__(self,notify):
        self.notify = notify
        self.wake = lambda:None
        self.incoming = self.outgoing = None
        self.queue = deque()
        self.commands = SimpleQueue()
        self.wire = deque()

    def reset(self):
        if self.incoming:
            self.incoming.close(True)
        if self.outgoing:
            self.outgoing.close()
        self.incoming = self.outgoing = None
        self.commands = SimpleQueue()
        self.queue.clear()
        self.wire.clear()

    def offer(self,paths,copied=False):
        self.commands.put(("add",list(paths),copied))
        self.wake()

    def decide(self,token,folder=None):
        self.commands.put(("reply",token,folder))
        self.wake()

    def packet(self,kind,token,data=b""):
        return FRAME.pack(b"F",16+len(data),kind)+token+data

    def send(self,kind,token,data=b""):
        self.wire.append(self.packet(kind,token,data))

    def cancel(self,job,reason):
        if job is self.incoming:
            job.close(True)
            self.incoming = None
            self.notify("dismiss",job.token)
        else:
            job.close()
            self.outgoing = None
        self.send(ABORT,job.token)
        self.notify("progress",reason)

    def command(self,action,value,extra):
        if action=="add":
            if len(self.queue)+len(value)>64:
                self.notify("progress","Send at most 64 files at once.")
                return
            for p in value:
                self.queue.append((Path(p),extra))
            return
        job = self.incoming
        if not job or job.token!=value or job.file:
            return
        if not extra:
            self.send(NO,job.token)
            self.incoming = None
            self.notify("progress","Request declined")
            return
        try:
            folder = Path(extra)
            folder.mkdir(parents=True,exist_ok=True)
            if shutil.disk_usage(folder).free < job.size:
                raise OSError("Insufficient space")
            fd,part = tempfile.mkstemp(dir=folder,prefix=".relay-",suffix=".part")
            job.path = Path(part)
            job.file = os.fdopen(fd,"wb")
            self.send(YES,job.token)
            self.notify("progress","Receiving "+job.name)
            job.deadline = time.monotonic()+TIMEOUT
        except OSError:
            self.cancel(job,"Check available space and Downloads permissions.")

    def progress(self,job):
        job.deadline = time.monotonic()+TIMEOUT
        pct = 100*job.count//max(job.size,1)
        if pct!=job.pct:
            job.pct = pct
            self.notify("progress",("Sending" if job is self.outgoing else "Receiving")+f"  {pct}% · {job.name}")

    def drain(self):
        while True:
            try:
                command = self.commands.get_nowait()
            except Empty:
                break
            self.command(*command)
        for job in (self.incoming,self.outgoing):
            if job and time.monotonic()>job.deadline:
                self.cancel(job,"Transfer timed out")
        if self.wire:
            return self.wire.popleft()
        if self.queue and not self.outgoing:
            path,copied = self.queue.popleft()
            try:
                if path.is_symlink() or not path.is_file() or not valid(path.name):
                    raise ValueError()
                size = path.stat().st_size
                if size>MAX_SIZE:
                    raise ValueError()
            except (OSError,ValueError):
                self.notify("progress","Choose an accessible regular file with a compatible name.")
                return b""
            job = self.outgoing = Job(secrets.token_bytes(16),path.name,size,copied,path)
            self.notify("progress","Awaiting approval · "+job.name)
            return self.packet(OFFER,job.token,json.dumps([job.name,size,copied]).encode())
        job = self.outgoing
        if not job or not job.file or job.count-job.ack>=262144:
            return b""
        try:
            data = job.file.read(BLOCK)
            if job.count+len(data)>job.size or not data and job.count!=job.size:
                raise OSError()
            if data:
                job.digest.update(data)
                job.count += len(data)
                self.progress(job)
                return self.packet(DATA,job.token,data)
            job.close()
            return self.packet(END,job.token,job.digest.digest())
        except OSError:
            self.cancel(job,"The source file changed or is unavailable.")
            return b""

    def receive(self,kind,payload):
        if len(payload)<16:
            raise ConnectionError("Incomplete file packet")
        token,data = payload[:16],payload[16:]
        if kind==OFFER:
            try:
                name,size,copied = json.loads(data)
                if not valid(name) or type(size)!=int or not 0<=size<=MAX_SIZE or type(copied)!=bool:
                    raise ValueError()
                if self.incoming or self.outgoing and self.outgoing.token==token:
                    raise ValueError()
            except (ValueError,TypeError,RecursionError):
                self.send(NO,token)
                return
            self.incoming = Job(token,name,size,copied)
            self.notify("request",(token,name,size,copied))
            return
        job = self.outgoing
        if job and job.token==token:
            if kind==YES and job.path and not job.file and not job.count:
                try:
                    if job.path.is_symlink() or not job.path.is_file():
                        raise OSError()
                    job.file = job.path.open("rb")
                    job.path = None
                    self.progress(job)
                except OSError:
                    self.cancel(job,"Cannot read source file")
            elif kind==ACK and len(data)==8:
                job.ack = min(job.count,int.from_bytes(data,"big"))
            elif kind in (NO,ABORT,OK):
                job.close()
                self.outgoing = None
                self.notify("progress",{NO:"Declined",ABORT:"Cancelled",OK:"Delivered"}[kind]+" · "+job.name)
            return
        job = self.incoming
        if not job or token!=job.token:
            return
        if kind==ABORT or not job.file:
            self.cancel(job,"Transfer cancelled")
            return
        try:
            if kind==DATA and 0<len(data)<=BLOCK and job.count+len(data)<=job.size:
                job.file.write(data)
                job.digest.update(data)
                job.count += len(data)
                self.progress(job)
                if job.count-job.ack>=65536:
                    job.ack = job.count
                    self.send(ACK,token,job.count.to_bytes(8,"big"))
            elif kind==END and job.count==job.size and data==job.digest.digest():
                job.close()
                mark(job.path)
                target = job.path.with_name(job.name)
                for i in range(1000):
                    candidate = target if not i else target.with_name(f"{target.stem} ({i}){target.suffix}")
                    try:
                        # Publish the completed file atomically without replacing an existing copy.
                        if sys.platform=="win32":
                            os.rename(job.path,candidate)
                        else:
                            os.link(job.path,candidate)
                        break
                    except FileExistsError:
                        continue
                else:
                    raise OSError()
                if sys.platform!="win32":
                    job.path.unlink()
                self.incoming = None
                self.send(OK,token)
                self.notify("saved",(candidate,job.copied))
            else:
                self.cancel(job,"File verification failed")
        except OSError as exc:
            self.cancel(job,"Could not save file in Downloads. "+str(exc.strerror))

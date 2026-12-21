#!/usr/bin/env python3
"""Extra checks: fork-failure path, zombie visibility, stock forktest/usertests."""
import os, re, subprocess, sys, threading, time
REPO, LOG, MODE = sys.argv[1], sys.argv[2], sys.argv[3]
proc = subprocess.Popen(["make", "qemu"], cwd=REPO, stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0)
buf = bytearray(); lk = threading.Lock()
def rd():
    while True:
        b = proc.stdout.read(1)
        if not b: break
        with lk: buf.extend(b)
threading.Thread(target=rd, daemon=True).start()
def text():
    with lk: return buf.decode(errors="replace")
def send(s): proc.stdin.write(s.encode()); proc.stdin.flush()
def until(pred, timeout):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if pred(text()): return True
        time.sleep(0.1)
    return False
def mark(m):
    with lk: buf.extend(f"\n\n===== {m} =====\n".encode())
def cmd(c, timeout=30):
    n = len(text()); send(c + "\n")
    until(lambda t: re.search(r"\n\$ $", t[n:]) is not None, timeout); time.sleep(0.3)

until(lambda t: "init: starting sh" in t and t.rstrip().endswith("$"), 120)

if MODE == "stress":
    mark("FORK FAILURE: 12 x 'pstest 5 &' to exhaust NPROC=64")
    for i in range(12):
        send("pstest 5 &\n"); time.sleep(0.4)
    time.sleep(3)
    cmd("pscount"); cmd("psstat")
    mark("wait for every background pstest to finish")
    until(lambda t: t.count("All child processes have terminated.") + t.count("Collected ") >= 12, 240)
    time.sleep(3); cmd("")
    mark("AFTER CLEANUP (expect 3 allocated, 61 unused)")
    cmd("pscount"); cmd("psstat"); cmd("ps")
    mark("ZOMBIE visibility: 'zombie &' then 'psfilter 5' (5 attempts)")
    for i in range(5):
        send("zombie &\n"); send("psfilter 5\n"); time.sleep(1.5)
    cmd("")
    mark("AFTER ZOMBIES REAPED")
    cmd("pscount"); cmd("psfilter 5")
elif MODE == "regress":
    mark("forktest"); cmd("forktest", 120)
    mark("usertests -q"); cmd("usertests -q", 1500)

mark("END"); time.sleep(0.5); send("\x01x")
try: proc.wait(10)
except Exception: proc.kill()
open(LOG, "w").write(text())

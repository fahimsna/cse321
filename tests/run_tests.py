#!/usr/bin/env python3
"""Drive xv6 in QEMU and run the 29 CSE321 xv6-PMS test cases (Section 20)."""
import os, re, subprocess, sys, threading, time

REPO = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/cse321/xv6-riscv")
LOG = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser("~/cse321/pms-tests/transcript.txt")

proc = subprocess.Popen(["make", "qemu"], cwd=REPO, stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0)
buf = bytearray(); lock = threading.Lock()
def reader():
    while True:
        b = proc.stdout.read(1)
        if not b: break
        with lock: buf.extend(b)
threading.Thread(target=reader, daemon=True).start()

def text():
    with lock: return buf.decode(errors="replace")

def wait_for(pat, start, timeout=30):
    t0 = time.time()
    while time.time() - t0 < timeout:
        m = re.search(pat, text()[start:])
        if m: return True
        time.sleep(0.05)
    return False

def run(cmd, timeout=30, wait_prompt=True):
    start = len(text())
    proc.stdin.write((cmd + "\n").encode()); proc.stdin.flush()
    if wait_prompt:
        # wait for the next shell prompt after the echoed command
        t0 = time.time()
        while time.time() - t0 < timeout:
            out = text()[start:]
            # strip echoed command line, then look for a prompt
            body = out.split("\n", 1)[1] if "\n" in out else ""
            if re.search(r"(^|\n)\$ $", body) or body.endswith("$ "):
                break
            time.sleep(0.05)
        time.sleep(0.2)
    out = text()[start:]
    return out

def section(title):
    marker = f"\n\n===== {title} =====\n"
    with lock: buf.extend(marker.encode())

assert wait_for(r"init: starting sh\s*\n\$ ", 0, 120), "xv6 did not boot"

BG = {"start": 0}
def bg(n=3):
    """start pstest n & and wait until all children have reported."""
    start = len(text()); BG["start"] = start
    proc.stdin.write(f"pstest {n} &\n".encode()); proc.stdin.flush()
    t0 = time.time()
    while time.time() - t0 < 20:
        if text()[start:].count("Child created. PID:") >= n: break
        time.sleep(0.05)
    time.sleep(0.3)

def wait_bg_done():
    wait_for(r"All child processes have terminated\.", 0 if False else len(text()) - 2000, 60)

def bgwait():
    # wait for the background pstest to finish so tests do not overlap
    t0 = time.time(); start = BG["start"]
    while time.time() - t0 < 90:
        if "All child processes have terminated." in text()[start:]: break
        time.sleep(0.1)
    time.sleep(0.5)
    run("")  # fresh prompt

T = [
 ("TC1 Existing ps", lambda: run("ps")),
 ("TC2 Existing sleep", lambda: run("sleep 10")),
 ("TC3 Search init", lambda: run("psinfo 1")),
 ("TC4 Search shell", lambda: (run("ps"), run("psinfo 2"))),
 ("TC5 Nonexistent process", lambda: run("psinfo 9999")),
 ("TC6 Invalid PID", lambda: run("psinfo -1")),
 ("TC7 Missing PID", lambda: run("psinfo")),
 ("TC8 Sleeping processes", lambda: run("psfilter 2")),
 ("TC9 Running processes", lambda: run("psfilter 4")),
 ("TC10 No matching process", lambda: run("psfilter 5")),
 ("TC11 Invalid state", lambda: run("psfilter 9")),
 ("TC12 Unused slots", lambda: run("psfilter 0")),
 ("TC13 Missing state", lambda: run("psfilter")),
 ("TC14 Count allocated", lambda: run("pscount")),
 ("TC15 Process statistics", lambda: run("psstat")),
 ("TC16 One child", lambda: run("pstest 1", 60)),
 ("TC17 Multiple children", lambda: run("pstest 3", 60)),
 ("TC18 Background monitoring", lambda: (run("pscount"), bg(), run("ps"), bgwait())),
 ("TC19 Search temporary child", None),
 ("TC20 Filter temporary children", lambda: (bg(), run("psfilter 2"), bgwait())),
 ("TC21 Count temporary processes", lambda: (run("pscount"), bg(), run("pscount"), bgwait())),
 ("TC22 Statistics with temporary processes", lambda: (bg(), run("psstat"), bgwait())),
 ("TC23 After termination", lambda: (bg(), bgwait(), run("ps"), run("pscount"), run("psstat"))),
 ("TC24 Search terminated process", None),
 ("TC25 Maximum children", lambda: run("pstest 5", 60)),
 ("TC26 Invalid child count", lambda: (run("pstest 6"), run("pstest 0"))),
 ("TC27 Non-numerical arguments", lambda: (run("psinfo abc"), run("psfilter abc"), run("pstest abc"))),
 ("TC28 Repeated execution", lambda: [run(c) for c in ["psinfo 1","psfilter 2","pscount","psstat"]*2]),
 ("TC29 System stability", lambda: (run("ps"), run("sleep 10"), run("echo hello"))),
 ("EXTRA edge cases", lambda: [run(c) for c in ["psinfo 0","psinfo 1 2","psinfo 99999999999","psinfo -2147483649","psfilter 1","psfilter 3","psfilter -3","pscount x","psstat x","pstest","pstest 1 2","pstest -1","sleep","sleep abc"]]),
 ("EXTRA zombie visibility", None),
]

last_child = {}
for name, fn in T:
    section(name)
    if name.startswith("TC19"):
        start = len(text()); bg()
        pids = re.findall(r"Child created\. PID: (\d+)", text()[start:])
        last_child["pid"] = pids[-1] if pids else "0"
        run(f"psinfo {last_child['pid']}")
        bgwait()
        run("ps")  # confirm the child was collected
    elif name.startswith("TC24"):
        run(f"psinfo {last_child.get('pid','42')}")
    elif name.startswith("EXTRA zombie"):
        # the stock 'zombie' program forks a child that exits immediately while
        # the parent sleeps, leaving a ZOMBIE briefly; run it in background.
        start = len(text())
        proc.stdin.write(b"zombie &\n"); proc.stdin.flush(); time.sleep(0.5)
        run("psfilter 5"); run("pscount"); run("psstat")
    else:
        fn()

section("END")
time.sleep(0.5)
proc.stdin.write(b"\x01x"); proc.stdin.flush()
try: proc.wait(10)
except Exception: proc.kill()
open(LOG, "w").write(text())
print(text())

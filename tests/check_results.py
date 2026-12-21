#!/usr/bin/env python3
"""Grade a run_tests.py transcript: PASS/FAIL for each Section 20 test case."""
import re, sys

t = open(sys.argv[1]).read().replace("\r", "")
parts = re.split(r"\n===== (.+?) =====\n", t)
sec = {parts[i]: parts[i + 1] for i in range(1, len(parts) - 1, 2)}
def S(prefix): return next(v for k, v in sec.items() if k.startswith(prefix + " "))

def ints(pat, s): return [int(x) for x in re.findall(pat, s)]
def stat(s):
    keys = ["Total Process Slots", "Allocated Processes", "USED", "SLEEPING",
            "RUNNABLE", "RUNNING", "ZOMBIE", "UNUSED"]
    return {k: int(re.search(r"^%s\s*: (\d+)" % k, s, re.M).group(1)) for k in keys}
def stat_ok(d):
    return (d["Total Process Slots"] == 64 and
            d["Allocated Processes"] == d["USED"] + d["SLEEPING"] + d["RUNNABLE"] + d["RUNNING"] + d["ZOMBIE"] and
            d["Allocated Processes"] + d["UNUSED"] == d["Total Process Slots"] and d["RUNNING"] >= 1)
def rows(s): return re.findall(r"^(\d+) +(USED|SLEEPING|RUNNABLE|RUNNING|ZOMBIE) +(\S+)$", s, re.M)
def total(s): return ints(r"Total matching processes: (\d+)", s)
def children(s): return len(re.findall(r"Child created\. PID: \d+", s))

checks = {
 "TC1":  lambda s: "1 sleep  init" in s and "2 sleep  sh" in s and re.search(r"\d+ run +ps", s),
 "TC2":  lambda s: re.search(r"sleep 10\n\$ ", s) and "rror" not in s,
 "TC3":  lambda s: "Process ID    : 1\nProcess Name  : init\nProcess State : " in s and s.count("Process ID") == 1 and "Memory Size   : " in s,
 "TC4":  lambda s: "2 sleep  sh" in s and "Process ID    : 2\nProcess Name  : sh" in s,
 "TC5":  lambda s: "Error: Process not found." in s and "Process ID" not in s,
 "TC6":  lambda s: "Error: Invalid PID." in s and "Process ID" not in s,
 "TC7":  lambda s: "Usage: psinfo <pid>" in s and "Process ID" not in s,
 "TC8":  lambda s: rows(s) and all(r[1] == "SLEEPING" for r in rows(s)) and total(s) == [len(rows(s))] and ("1", "SLEEPING", "init") in rows(s),
 "TC9":  lambda s: any(r[1] == "RUNNING" and r[2] == "psfilter" for r in rows(s)) and all(r[1] == "RUNNING" for r in rows(s)) and total(s) == [len(rows(s))],
 "TC10": lambda s: ("No matching processes found." in s and total(s) == [0]) or (rows(s) and all(r[1] == "ZOMBIE" for r in rows(s)) and total(s) == [len(rows(s))]),
 "TC11": lambda s: "Error: Invalid process state." in s and "PID    STATE" not in s,
 "TC12": lambda s: "Error: Invalid process state." in s and "UNUSED" not in s and "PID    STATE" not in s,
 "TC13": lambda s: all(x in s for x in ["Usage: psfilter <state>", "1 - USED", "2 - SLEEPING", "3 - RUNNABLE", "4 - RUNNING", "5 - ZOMBIE"]),
 "TC14": lambda s: ints(r"Total allocated processes: (\d+)", s) == [3],
 "TC15": lambda s: stat_ok(stat(s)) and stat(s)["Allocated Processes"] == 3,
 "TC16": lambda s: "Creating 1 child processes..." in s and children(s) == 1 and s.count("All child processes have terminated.") == 1,
 "TC17": lambda s: "Creating 3 child processes..." in s and children(s) == 3 and s.count("All child processes have terminated.") == 1,
 "TC18": lambda s: len(re.findall(r"^\d+ sleep  pstest$", s, re.M)) + len(re.findall(r"^\d+ (runble|run   ) pstest$", s, re.M)) >= 4 and re.search(r"\d+ run +ps", s),
 "TC19": lambda s: re.search(r"psinfo (\d+)\nProcess ID    : \1\nProcess Name  : pstest", s),
 "TC20": lambda s: total(s) == [len(rows(s))] and sum(1 for r in rows(s) if r[2] == "pstest") >= 4 and all(r[1] == "SLEEPING" for r in rows(s)),
 "TC21": lambda s: (lambda c: len(c) == 2 and c[1] == c[0] + 4)(ints(r"Total allocated processes: (\d+)", s)),
 "TC22": lambda s: stat_ok(stat(s)) and stat(s)["Allocated Processes"] >= 7,
 "TC23": lambda s: (lambda tail: "pstest" not in tail and ints(r"Total allocated processes: (\d+)", tail) == [3] and stat_ok(stat(tail)) and stat(tail)["UNUSED"] == 61)(s.split("All child processes have terminated.", 1)[1] if "All child processes have terminated." in s else "pstest"),
 "TC24": lambda s: "Error: Process not found." in s,
 "TC25": lambda s: "Creating 5 child processes..." in s and children(s) == 5 and s.count("All child processes have terminated.") == 1,
 "TC26": lambda s: s.count("Error: Number of children must be between 1 and 5.") == 2 and "Creating" not in s,
 "TC27": lambda s: all(x in s for x in ["Error: Invalid PID.", "Error: Invalid process state.", "Error: Number of children must be between 1 and 5."]) and "Creating" not in s,
 "TC28": lambda s: s.count("Process Name  : init") == 2 and len(total(s)) == 2 and ints(r"Total allocated processes: (\d+)", s) == [3, 3] and s.count("Process Table Statistics") == 2 and all(stat_ok(stat(b)) for b in s.split("Process Table Statistics")[1:]),
 "TC29": lambda s: re.search(r"\d+ run +ps", s) and re.search(r"echo hello\nhello\n", s),
}

npass = 0
for tc, fn in checks.items():
    try: ok = bool(fn(S(tc)))
    except Exception as e: ok = False
    npass += ok
    print(f"{tc:5} {'PASS' if ok else 'FAIL'}  {next(k for k in sec if k.startswith(tc + ' '))[len(tc)+1:]}")
bad = [w for w in ["panic", "unknown sys call", "usertrap", "scause"] if w in t]
print(f"\n{npass}/29 PASS; kernel panics/traps in transcript: {bad or 'none'}")

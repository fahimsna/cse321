#include "types.h"
#include "riscv.h"
#include "defs.h"
#include "param.h"
#include "memlayout.h"
#include "spinlock.h"
#include "proc.h"
#include "vm.h"

uint64
sys_exit(void)
{
  int n;
  argint(0, &n);
  kexit(n);
  return 0; // not reached
}

uint64
sys_getpid(void)
{
  return myproc()->pid;
}

uint64
sys_fork(void)
{
  return kfork();
}

uint64
sys_wait(void)
{
  uint64 p;
  argaddr(0, &p);
  return kwait(p);
}

uint64
sys_sbrk(void)
{
  uint64 addr;
  int t;
  int n;

  argint(0, &n);
  argint(1, &t);
  addr = myproc()->sz;

  if (t == SBRK_EAGER || n < 0) {
    if (growproc(n) < 0) {
      return -1;
    }
  } else {
    // Lazily allocate memory for this process: increase its memory
    // size but don't allocate memory. If the processes uses the
    // memory, vmfault() will allocate it.
    if (addr + n < addr)
      return -1;
    if (addr + n > TRAPFRAME)
      return -1;
    myproc()->sz += n;
  }
  return addr;
}

uint64
sys_pause(void)
{
  int n;
  uint ticks0;

  argint(0, &n);
  if (n < 0)
    n = 0;
  acquire(&tickslock);
  ticks0 = ticks;
  while (ticks - ticks0 < n) {
    if (killed(myproc())) {
      release(&tickslock);
      return -1;
    }
    sleep_prepare(&ticks);
    release(&tickslock);
    sleep();
    acquire(&tickslock);
  }
  release(&tickslock);
  return 0;
}

uint64
sys_kill(void)
{
  int pid;

  argint(0, &pid);
  return kkill(pid);
}

// return how many clock tick interrupts have occurred
// since start.
uint64
sys_uptime(void)
{
  uint xticks;

  acquire(&tickslock);
  xticks = ticks;
  release(&tickslock);
  return xticks;
}

// ---------------------------------------------------------------
// xv6-PMS: process monitoring system calls.
// The kernel functions live in kernel/proc.c. They are declared
// here (not in kernel/defs.h, which must not be modified).
// ---------------------------------------------------------------
extern int procinfo(int);
extern int procfilter(int);
extern int proccount(void);
extern void procstat(void);

// ps(): print the process table using the existing procdump().
uint64
sys_ps(void)
{
  procdump();
  return 0;
}

// sleep(int n): block for n timer ticks. Reuses the existing
// pause implementation; no timer/sleep mechanism is changed.
uint64
sys_sleep(void)
{
  return sys_pause();
}

// psinfo(int pid): display one process. 0 = found, -1 = invalid/not found.
uint64
sys_psinfo(void)
{
  int pid;

  argint(0, &pid);
  if (pid <= 0)
    return -1;
  return procinfo(pid);
}

// psfilter(int state): display processes in a state (1-5).
// Returns the number of matches, or -1 for an invalid state.
uint64
sys_psfilter(void)
{
  int state;

  argint(0, &state);
  return procfilter(state);
}

// pscount(): return the number of allocated (non-UNUSED) entries.
uint64
sys_pscount(void)
{
  return proccount();
}

// psstat(): display process-table statistics.
uint64
sys_psstat(void)
{
  procstat();
  return 0;
}

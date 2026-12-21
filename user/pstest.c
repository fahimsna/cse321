#include "kernel/types.h"
#include "user/user.h"

#define MINCHILD 1
#define MAXCHILD 5
#define LIFETIME 200 // child lifetime in timer ticks

// Strictly parse a decimal integer with an optional leading '-'.
// Returns 0 on success, -1 for non-numerical or out-of-range input.
static int
parseint(const char *s, int *out)
{
  int neg = 0;
  long v = 0;

  if (*s == '-') {
    neg = 1;
    s++;
  }
  if (*s == 0)
    return -1;
  for (; *s; s++) {
    if (*s < '0' || *s > '9')
      return -1;
    v = v * 10 + (*s - '0');
    if (v > 2147483648L)
      return -1;
  }
  if (!neg && v > 2147483647L)
    return -1;
  *out = neg ? (int)-v : (int)v;
  return 0;
}

// pstest <n>: create n (1-5) temporary children that each sleep
// for LIFETIME ticks, then collect all of them with wait().
int
main(int argc, char *argv[])
{
  int n, i, pid;
  int created = 0;
  int failed = 0;

  if (argc != 2) {
    fprintf(2, "Usage: pstest <n>\n");
    exit(1);
  }
  if (parseint(argv[1], &n) < 0 || n < MINCHILD || n > MAXCHILD) {
    fprintf(2, "Error: Number of children must be between 1 and 5.\n");
    exit(1);
  }

  printf("Creating %d child processes...\n", n);

  // Create all children first; wait() is not called inside this loop.
  for (i = 0; i < n; i++) {
    pid = fork();
    if (pid < 0) {
      fprintf(2, "Error: fork() failed after creating %d child processes.\n",
              created);
      failed = 1;
      break;
    }
    if (pid == 0) {
      // Child: report, stay alive for a while, then exit.
      // exit() guarantees the child never continues the loop.
      printf("Child created. PID: %d\n", getpid());
      sleep(LIFETIME);
      exit(0);
    }
    created++; // parent
  }

  // Parent: collect every child that was successfully created.
  for (i = 0; i < created; i++) {
    if (wait(0) < 0)
      break;
  }

  if (failed) {
    printf("Collected %d child processes.\n", created);
    exit(1);
  }
  printf("All child processes have terminated.\n");
  exit(0);
}

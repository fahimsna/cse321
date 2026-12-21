#include "kernel/types.h"
#include "user/user.h"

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

static void
usage(void)
{
  fprintf(2, "Usage: psfilter <state>\n");
  fprintf(2, "1 - USED\n");
  fprintf(2, "2 - SLEEPING\n");
  fprintf(2, "3 - RUNNABLE\n");
  fprintf(2, "4 - RUNNING\n");
  fprintf(2, "5 - ZOMBIE\n");
}

// psfilter <state>: display processes in the given state (1-5).
int
main(int argc, char *argv[])
{
  int state, n;

  if (argc != 2) {
    usage();
    exit(1);
  }
  if (parseint(argv[1], &state) < 0 || state < 1 || state > 5) {
    fprintf(2, "Error: Invalid process state.\n");
    exit(1);
  }
  n = psfilter(state);
  if (n < 0) {
    fprintf(2, "Error: Invalid process state.\n");
    exit(1);
  }
  if (n == 0)
    printf("No matching processes found.\n");
  printf("Total matching processes: %d\n", n);
  exit(0);
}

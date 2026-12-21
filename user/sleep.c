#include "kernel/types.h"
#include "user/user.h"

// Parse a non-negative decimal integer strictly (digits only, no overflow).
static int
parseint(const char *s, int *out)
{
  int v = 0;

  if (*s == 0)
    return -1;
  for (; *s; s++) {
    if (*s < '0' || *s > '9')
      return -1;
    if (v > (2147483647 - (*s - '0')) / 10)
      return -1;
    v = v * 10 + (*s - '0');
  }
  *out = v;
  return 0;
}

// sleep <ticks>: block for the given number of timer ticks.
int
main(int argc, char *argv[])
{
  int n;

  if (argc != 2) {
    fprintf(2, "Usage: sleep <ticks>\n");
    exit(1);
  }
  if (parseint(argv[1], &n) < 0) {
    fprintf(2, "Error: Invalid number of ticks.\n");
    exit(1);
  }
  sleep(n);
  exit(0);
}

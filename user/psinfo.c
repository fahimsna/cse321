#include "kernel/types.h"
#include "user/user.h"

// Strictly parse a decimal integer with an optional leading '-'.
// Every character must be a digit, and the value is checked against
// the int range as each digit is added (a 64-bit accumulator cannot
// overflow first). Returns 0 on success, -1 otherwise.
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

// psinfo <pid>: display information about one process.
int
main(int argc, char *argv[])
{
  int pid;

  if (argc != 2) {
    fprintf(2, "Usage: psinfo <pid>\n");
    exit(1);
  }
  if (parseint(argv[1], &pid) < 0 || pid <= 0) {
    fprintf(2, "Error: Invalid PID.\n");
    exit(1);
  }
  if (psinfo(pid) < 0) {
    fprintf(2, "Error: Process not found.\n");
    exit(1);
  }
  exit(0);
}

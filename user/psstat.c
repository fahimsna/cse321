#include "kernel/types.h"
#include "user/user.h"

// psstat: display process-table statistics (printed by the kernel).
int
main(int argc, char *argv[])
{
  if (argc != 1) {
    fprintf(2, "Usage: psstat\n");
    exit(1);
  }
  psstat();
  exit(0);
}

#include "kernel/types.h"
#include "user/user.h"

// ps: display the process table (uses procdump() in the kernel).
int
main(int argc, char *argv[])
{
  ps();
  exit(0);
}

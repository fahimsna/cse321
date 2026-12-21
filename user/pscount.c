#include "kernel/types.h"
#include "user/user.h"

// pscount: display the number of allocated process-table entries.
int
main(int argc, char *argv[])
{
  if (argc != 1) {
    fprintf(2, "Usage: pscount\n");
    exit(1);
  }
  printf("Total allocated processes: %d\n", pscount());
  exit(0);
}

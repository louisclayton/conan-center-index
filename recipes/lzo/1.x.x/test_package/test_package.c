#include "lzo1f.h"
#include <stdio.h>
#include <string.h>

const char *text = "This is a string that lzo should compress to less bytes then before if it is working fine.\n"
"This compression algorithm appears to only compress bigger inputs so put a lot of text here.\n";

int main()
{
    if (lzo_init() != LZO_E_OK)
    {
        printf("internal error - lzo_init() failed !!!\n");
        return 1;
    }

    unsigned char compressed[2048];
    lzo_uint compressed_len = sizeof(compressed);
    char workMemory[LZO1F_MEM_COMPRESS+1];
    int r = lzo1f_1_compress((const unsigned char*)text, strlen(text), compressed, &compressed_len, workMemory);
    if (r != LZO_E_OK) {
        printf("compression failed: %d\n", r);
        return 1;
    }
    printf("compressed %lu bytes to %lu bytes\n", (unsigned long)strlen(text), (unsigned long)compressed_len);
    return 0;
}

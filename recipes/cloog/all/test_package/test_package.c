#include <stdio.h>
#include <cloog/cloog.h>

int main(void) {
    CloogState *state;
    CloogOptions *options;

    /* Initialize CLooG state */
    state = cloog_state_malloc();
    if (!state) {
        fprintf(stderr, "Failed to initialize CLooG state\n");
        return 1;
    }

    /* Create default options */
    options = cloog_options_malloc(state);
    if (!options) {
        fprintf(stderr, "Failed to create CLooG options\n");
        cloog_state_free(state);
        return 1;
    }

    printf("CLooG library successfully initialized\n");

    /* Cleanup */
    cloog_options_free(options);
    cloog_state_free(state);

    return 0;
}

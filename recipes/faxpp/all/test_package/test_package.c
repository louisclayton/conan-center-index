#include <faxpp/parser.h>

int main(void) {
    FAXPP_Parser *parser = FAXPP_create_parser(NO_CHECKS_PARSE_MODE, FAXPP_utf8_transcoder);
    if (!parser) return 1;
    FAXPP_free_parser(parser);
    return 0;
}

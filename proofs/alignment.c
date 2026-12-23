// Check the positions FreeType gives the outlines after hinting. Comparing
// coverage alone can hide a one-pixel step in a thin horizontal stroke.
#include <stdio.h>
#include <ft2build.h>
#include FT_FREETYPE_H
#include FT_OUTLINE_H

#define CHECK(call) do { \
    FT_Error err = (call); \
    if (err) { fprintf(stderr, "%s failed (%d)\n", #call, err); return 1; } \
} while (0)

static int check_size(FT_Face face, int size) {
    // Omit rounded capitals with intentional overshoot.
    const char *groups[] = {"ABDEFHIJKLMNPRTUVWXYZ", "bdhkl", "ij", "uvwxyz", NULL};
    const FT_Int32 flags[] = {FT_LOAD_DEFAULT, FT_LOAD_TARGET_LIGHT,
                               FT_LOAD_FORCE_AUTOHINT, FT_LOAD_NO_HINTING};
    const char *modes[] = {"native", "light", "auto", "unhinted"};
    CHECK(FT_Set_Char_Size(face, 0, size, 72, 72));
    for (size_t m = 0; m < sizeof(flags) / sizeof(*flags); ++m) {
        for (int i = 0; groups[i]; ++i) {
            FT_Pos top = 0;
            for (const char *p = groups[i]; *p; ++p) {
                FT_UInt id = FT_Get_Char_Index(face, *p);
                if (!id) {
                    fprintf(stderr, "Missing glyph %c\n", *p);
                    return 1;
                }
                CHECK(FT_Load_Glyph(face, id, flags[m]));
                FT_BBox box;
                FT_Outline_Get_CBox(&face->glyph->outline, &box);
                if (p == groups[i]) top = box.yMax;
                int baseline = *p == 'H' || *p == 'T' || *p == 'P';
                if (box.yMax != top || (baseline && box.yMin != 0)) {
                    fprintf(stderr, "%s %s %.3f px (%s) %c in %s, top %.3f expected %.3f, bottom %.3f\n",
                            face->family_name, face->style_name, size / 64., modes[m],
                            *p, groups[i], box.yMax / 64., top / 64., box.yMin / 64.);
                    return 1;
                }
            }
        }
    }
    return 0;
}

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "Usage %s FONT...\n", argv[0]);
        return 2;
    }
    FT_Library library;
    CHECK(FT_Init_FreeType(&library));
    for (int i = 1; i < argc; ++i) {
        FT_Long faces = 1;
        for (FT_Long j = 0; j < faces; ++j) {
            FT_Face face;
            CHECK(FT_New_Face(library, argv[i], j, &face));
            faces = face->num_faces;
            for (int size = 12 * 64; size <= 24 * 64; size += 8)
                if (check_size(face, size)) return 1;
            if (check_size(face, 1195)) return 1;  // 14 pt at 96 dpi, in 26.6 units
            printf("%s %s passed\n", face->family_name, face->style_name);
            CHECK(FT_Done_Face(face));
        }
    }
    CHECK(FT_Done_FreeType(library));
    return 0;
}

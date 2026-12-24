"""Generate the dashboard's build-only copy of the pinned LVGL files."""
import hashlib
from pathlib import Path
import sys

source, output = map(Path, sys.argv[1:])
if source.resolve() == output.resolve():
    raise ValueError("Keep upstream sources immutable")


def patch(path, expected, edits):
    text = (source / path).read_text(encoding="utf-8")
    if hashlib.sha256(text.encode()).hexdigest() != expected:
        raise ValueError(f"Re-review dashboard OOM handling for changed LVGL file {path}")
    for before, after, count in edits:
        if text.count(before) != count:
            raise ValueError(f"Unexpected match count in {path}")
        text = text.replace(before, after)
    target = output / path
    if not target.exists() or target.read_bytes() != text.encode():
        target.write_bytes(text.encode())


patch("src/core/lv_obj_style.c",
      "295d7a500a7a592032e91df9bd3341573e87f674db91f635a38af7966c37a8e9", [
    ("""    obj->style_cnt++;
    LV_ASSERT(obj->style_cnt != 0);
    obj->styles = lv_realloc(obj->styles, obj->style_cnt * sizeof(lv_obj_style_t));
    LV_ASSERT_MALLOC(obj->styles);""",
     """    lv_obj_style_t * grown = lv_realloc(obj->styles, (obj->style_cnt + 1) * sizeof(lv_obj_style_t));
    if(grown == NULL) return;
    obj->styles = grown;
    obj->style_cnt++;""", 1),
])


patch("src/misc/lv_style_private.h",
      "4a7d35fa5af08c21df899d7fb1d2aae3d8f3fcd187d1967d927b1265702501e4", [
    ("""    if(lv_style_is_const_internal(style)) {""",
     """    if(style->values_and_props == NULL) return LV_STYLE_RES_NOT_FOUND;
    if(lv_style_is_const_internal(style)) {""", 1),
])


patch("src/stdlib/lv_mem.c",
      "1c42b9c58539eb195f9040c5cfd040cdacbdd4b8ac18f813808d5e9187b5e04e", [
    ("""void * lv_malloc(size_t size)
{""",
     """/* Single GUI thread. Observe failures even in void widget APIs. */
static uint32_t dashboard_oom_count;
uint32_t dashboard_lvgl_failures(void);
uint32_t dashboard_lvgl_failures(void)
{
    return dashboard_oom_count;
}

void * lv_malloc(size_t size)
{""", 1),
    ("""    if(alloc == NULL) {""",
     """    if(alloc == NULL) {
        dashboard_oom_count++;""", 2),
    ("""    if(new_p == NULL) {""",
     """    if(new_p == NULL) {
        dashboard_oom_count++;""", 1),
])

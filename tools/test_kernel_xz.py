#!/usr/bin/env python3
"""Decode an XZ ramdisk with the selected kernel's actual XZ sources on host.

This checks stream/filter compatibility, not ARM execution or hardware boot.
"""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('kernel', type=Path)
parser.add_argument('compressed', type=Path)
parser.add_argument('expected_cpio', type=Path)
args = parser.parse_args()
kernel = args.kernel.resolve()
header = r'''
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include "xz.h"
#define XZ_DEC_ARMTHUMB
#define GFP_KERNEL 0
#define kmalloc(size, flags) malloc(size)
#define kfree(ptr) free(ptr)
#define vmalloc(size) malloc(size)
#define vfree(ptr) free(ptr)
#define memeq(a, b, n) (memcmp(a, b, n) == 0)
#define memzero(p, n) memset(p, 0, n)
#define min(a, b) ((a) < (b) ? (a) : (b))
#define min_t(type, a, b) min((type)(a), (type)(b))
static inline uint32_t get_le32(const uint8_t *p) {
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) |
           ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}
'''
harness = r'''
#include <stdio.h>
#include "xz_config.h"
int main(void) {
    uint8_t in[4096], out[4096];
    struct xz_buf b = { .in = in, .out = out, .out_size = sizeof(out) };
    enum xz_ret ret = XZ_OK;
    struct xz_dec *s;
    xz_crc32_init();
    s = xz_dec_init(XZ_DYNALLOC, 32U << 20);
    if (!s) return 2;
    while (ret == XZ_OK) {
        if (b.in_pos == b.in_size) {
            b.in_size = fread(in, 1, sizeof(in), stdin);
            b.in_pos = 0;
            if (ferror(stdin)) { xz_dec_end(s); return 3; }
        }
        ret = xz_dec_run(s, &b);
        if (fwrite(out, 1, b.out_pos, stdout) != b.out_pos) {
            xz_dec_end(s); return 4;
        }
        b.out_pos = 0;
    }
    xz_dec_end(s);
    if (ret != XZ_STREAM_END) {
        fprintf(stderr, "kernel XZ decoder returned %d\n", ret);
        return 5;
    }
    return 0;
}
'''
with tempfile.TemporaryDirectory(prefix='izumi-xz-') as directory:
    work = Path(directory)
    (work / 'xz.h').write_bytes((kernel / 'include/linux/xz.h').read_bytes())
    (work / 'xz_config.h').write_text(header)
    (work / 'decode.c').write_text(harness)
    sources = ['xz_crc32.c', 'xz_dec_stream.c', 'xz_dec_lzma2.c', 'xz_dec_bcj.c']
    subprocess.run(['cc', '-O1', '-g', '-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all',
                    '-I', str(work), str(work / 'decode.c'),
                    *[str(kernel / 'lib/xz' / name) for name in sources],
                    '-o', str(work / 'decode')], check=True)
    with args.compressed.open('rb') as compressed, (work / 'decoded').open('wb') as decoded:
        subprocess.run([str(work / 'decode')], stdin=compressed, stdout=decoded, check=True)
    actual = (work / 'decoded').read_bytes()
    expected = args.expected_cpio.read_bytes()
    if actual != expected:
        raise SystemExit('FAIL: kernel decoder output differs from expected CPIO')
    print(f'PASS: kernel XZ_DYNALLOC/ARM-Thumb decoder reproduced {len(actual)} bytes')
    print(f'CPIO SHA256: {hashlib.sha256(actual).hexdigest()}')

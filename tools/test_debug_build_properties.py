#!/usr/bin/env python3
"""Evaluate the actual build variant rules; prevent userdebug losing ADB debug support."""
from pathlib import Path
import subprocess
import tempfile
s = Path('android/build/make/core/main.mk').read_text()
s = s[s.index('user_variant :='):s.index('## asan ##')]
with tempfile.TemporaryDirectory() as d:
    p = Path(d) / 'Makefile'
    p.write_text(s + '\nall:\n\t@echo $(ADDITIONAL_DEFAULT_PROPERTIES)\n')
    for variant in ['user', 'userdebug', 'eng']:
        props = subprocess.check_output(['make', '-s', '-f', str(p), 'TARGET_BUILD_VARIANT=' + variant], text=True).split()
        actual = [v for v in props if v.startswith('ro.debuggable=')]
        expected = 'ro.debuggable=' + ('0' if variant == 'user' else '1')
        assert actual == [expected], (variant, actual)
        if variant != 'eng': assert 'ro.secure=1' in props
        print(variant, expected)

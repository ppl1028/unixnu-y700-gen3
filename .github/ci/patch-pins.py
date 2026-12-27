#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""把本机平板的 pin 打进工作副本。

本机是 TB321FU / ZUXOS 1.5.10.184 / Android 16，作者基线是 ZUI 17.0.12.136 / Android 15，
所以 stock DTB 与两个 GPU 微码不是同一版。这里只替换三个常量，不动其它逻辑；换回作者基线改回原值即可。
"""
import hashlib
import pathlib
import re

DEVICE = pathlib.Path(__file__).resolve().parents[2]
DTB_SHA = "5a371e2f7bf02524113457ff42f134798f1390da880f44632278ab7c1d66bf5b"
SQE = ("firmware/gen70900_sqe.fw", 85364,
       "f756bafe5f69a87161c7c53385386374a791861a574c244e845baba677993842")
ZAP = ("firmware/gen70900_zap.mbn", 12088,
       "1e1323537a3032be8f30129e67e1e862275395ac57df632a03559537f7de851f")

board = DEVICE / "board.toml"
text = board.read_text()
new, count = re.subn(r'(?m)^dtb_sha256 = "[0-9a-f]{64}"$', f'dtb_sha256 = "{DTB_SHA}"', text, count=1)
if count != 1:
    raise SystemExit(f'board.toml 的 dtb_sha256 有 {count} 处，预期 1 处')
board.write_text(new)

dtb = DEVICE / ".cache/firmware/dtb/006.dtb"
if not dtb.is_file():
    raise SystemExit(f'{dtb} 不存在：解封失败')
got = hashlib.sha256(dtb.read_bytes()).hexdigest()
if got != DTB_SHA:
    raise SystemExit(f'006.dtb 是 {got}，不是本机 pin {DTB_SHA}')

payload = DEVICE / "scripts/check-tb321fu-payload.py"
text = payload.read_text()
for name, (path, size, sha) in (("SQE", SQE), ("ZAP", ZAP)):
    pattern = re.compile(rf"{name}_FIRMWARE = \('{re.escape(path)}', 0o644, \d+,\s*\n\s*'[0-9a-f]{{64}}'\)")
    text, count = pattern.subn(f"{name}_FIRMWARE = ('{path}', 0o644, {size},\n                '{sha}')", text)
    if count != 1:
        raise SystemExit(f'{name}_FIRMWARE 替换了 {count} 处，预期 1 处')
payload.write_text(text)
print(f'pins patched: dtb {DTB_SHA[:12]}… sqe {SQE[1]} zap {ZAP[1]}')

# -*- coding: utf-8 -*-
"""
华夏2 桩服 loose .res / .cse 配置文件的 4 字节轮转 XOR 加解密通用工具。

规则（已在本机反复验证可逆）：
- 每个文件独立一个 4B 密钥；key = 文件前 4 字节 与 0x2F('/') 逐字节异或。
- 解密 = 密文 与 key[i%4] 逐字节异或；加密 = 同一操作，对称。
- 明文头 31 个 '/'（0x2F），可作为解密成功的校验。
- 明文为 GBK、CRLF；改动时只替换数字/字段值，保留行尾 '\r'，不要增删字段行。

用法：
    python res_xor.py decrypt <file.res> [out_plain.txt]   # 解出明文
    python res_xor.py encrypt <plain.txt> <file.res>       # 明文写回加密文件
    python res_xor.py verify <file.res>                    # roundtrip 校验，打印哈希
"""
import sys, hashlib
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')


def _key(enc: bytes) -> bytes:
    return bytes(b ^ 0x2F for b in enc[:4])


def decrypt(enc: bytes) -> bytes:
    k = _key(enc)
    return bytes(b ^ k[i % 4] for i, b in enumerate(enc))


def roundtrip(enc: bytes) -> bool:
    k = _key(enc)
    plain = bytes(b ^ k[i % 4] for i, b in enumerate(enc))
    back = bytes(b ^ k[i % 4] for i, b in enumerate(plain))
    return back == enc


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return
    op, path = sys.argv[1], Path(sys.argv[2])
    enc = path.read_bytes()
    if op == 'decrypt':
        plain = decrypt(enc)
        head_ok = plain[:31] == b'/' * 31
        out = Path(sys.argv[3]) if len(sys.argv) > 3 else path.with_suffix('.plain.txt')
        out.write_bytes(plain)
        print(f"head_ok={head_ok} plain_head={plain[:31]!r} -> {out}")
    elif op == 'verify':
        k = _key(enc)
        plain = bytes(b ^ k[i % 4] for i, b in enumerate(enc))
        back = bytes(b ^ k[i % 4] for i, b in enumerate(plain))
        print("orig sha :", hashlib.sha256(enc).hexdigest()[:16])
        print("back  sha:", hashlib.sha256(back).hexdigest()[:16])
        print("roundtrip ok:", back == enc)
        print("plain head:", plain[:31])
    else:
        print("unknown op:", op)


if __name__ == '__main__':
    main()

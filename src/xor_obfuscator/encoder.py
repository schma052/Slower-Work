def xor_encode(plaintext: str, passkey: str) -> str:
    key = passkey.encode('utf-8')
    data = plaintext.encode('utf-8')
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data)).hex()

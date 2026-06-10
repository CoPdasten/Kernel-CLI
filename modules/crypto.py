import base64
import urllib.parse
import hashlib
import re
from core.ui import section, ok, err, info, ask, result, C

FLAG_RE = re.compile(r"(?:flag|ctf|key|secret)\{[a-zA-Z0-9_\-\.\!]+\}", re.IGNORECASE)

def magic_decode(data, depth=0, max_depth=5):
    """Veriyi derinlemesine (recursive) çözer ve içinde flag arar."""
    if depth > max_depth: return
    
    # 1. Mevcut katmanda flag ara
    flags = FLAG_RE.findall(data)
    if flags:
        for f in flags: 
            ok(f"FOUND (D:{depth}): {C.BOLD}{C.GREEN}{f}{C.RESET}")
            from core.logger import add_finding
            add_finding(f"Magic Decode Flag: {f}")

    # 2. Olası tüm decode işlemlerini dene ve bir sonraki katmana geç
    def attempt_decode(dec_data, label):
        if dec_data and dec_data != data:
            magic_decode(dec_data, depth+1, max_depth)

    # Base64
    try:
        pad = data + "=" * (4-len(data)%4)
        dec = base64.b64decode(pad).decode(errors="replace")
        attempt_decode(dec, "B64")
    except: pass
    
    # Hex
    try:
        clean = data.replace(" ","").replace("\n","").replace("0x","")
        if len(clean)%2==0:
            dec = bytes.fromhex(clean).decode(errors="replace")
            attempt_decode(dec, "Hex")
    except: pass

    # URL Decode
    try:
        d = urllib.parse.unquote_plus(data)
        if d != data:
            attempt_decode(d, "URL")
    except: pass

    # ROT13
    try:
        dec = data.translate(str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
                                          "NOPQRSTUVWXYZABCDEFGHIJKLMnopqrstuvwxyzabcdefghijklm"))
        if dec != data:
            flags_rot = FLAG_RE.findall(dec)
            if flags_rot:
                for f in flags_rot:
                    ok(f"FOUND (ROT13 D:{depth}): {C.BOLD}{C.GREEN}{f}{C.RESET}")
                    from core.logger import add_finding
                    add_finding(f"Magic Decode Flag (ROT13): {f}")
    except: pass

def hash_identify_menu():
    section("🔐 HASH TANIMLAMA & KIRMA")
    h = ask("Hash Değeri: ").strip()
    L = len(h)
    info(f"Uzunluk: {L}")
    
    if h.startswith("$2") or h.startswith("$y$"): ok("bcrypt (Blowfish) -> Hashcat -m 3200")
    elif h.startswith("$1$"): ok("MD5-crypt -> Hashcat -m 500")
    elif h.startswith("$5$"): ok("SHA256-crypt -> Hashcat -m 7400")
    elif h.startswith("$6$"): ok("SHA512-crypt -> Hashcat -m 1800")
    elif L == 32: ok("Muhtemel: MD5, NTLM, MD4")
    elif L == 40: ok("Muhtemel: SHA1")
    elif L == 64: ok("Muhtemel: SHA256")
    elif L == 128: ok("Muhtemel: SHA512")
    else: warn("Bilinmeyen hash tipi")
    
    print(f"  - CrackStation: {C.CYAN}https://crackstation.net/?q={h}{C.RESET}")

def run_crypto_module():
    while True:
        section("🔄 Kriptografi & Encode/Decode")
        opts = {
            "1": "Magic Decode (Otomatik Flag Bulucu)",
            "2": "Hash Tanımlama",
            "0": "Ana Menüye Dön"
        }
        for k, v in opts.items():
            print(f"  {C.YELLOW}[{k}]{C.RESET} {v}")
        
        ch = ask("Seçim: ")
        if ch == "0": break
        elif ch == "1":
            data = ask("Şifreli Metin: ")
            print(f"\n{C.BOLD}  🔮 MAGIC DECODE ÇALIŞIYOR...{C.RESET}\n")
            magic_decode(data)
        elif ch == "2":
            hash_identify_menu()

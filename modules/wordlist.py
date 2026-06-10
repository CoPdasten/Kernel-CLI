import itertools
from pathlib import Path
from core.config import Config
from core.ui import C, ok, info, ask, hdr, section
from core.logger import add_finding


def leet_variations(word):
    """Leet speak varyasyonları üret."""
    mapping = {
        'a': ['4', '@'],
        'e': ['3'],
        'i': ['1', '!'],
        'o': ['0'],
        's': ['5', '$'],
        't': ['7'],
        'l': ['1'],
        'g': ['9'],
    }
    variations = {word}
    for char, subs in mapping.items():
        if char in word.lower():
            for sub in subs:
                variations.add(word.lower().replace(char, sub))
    return variations


def reverse_engineer_wordlist(wordlist):
    """Wordlist'i tersine çevir ve varyasyonları ekle."""
    new_words = set()
    for word in wordlist:
        new_words.add(word[::-1])  # Ters
        if len(word) > 2:
            new_words.add(word[0].upper() + word[1:])  # Capitalize
            new_words.add(word[0] + word[1:].upper())  # Alt caps
    return new_words


def combine_wordlists(*wordlists):
    """Birden fazla wordlist'i birleştir."""
    combined = set()
    for wordlist in wordlists:
        combined.update(wordlist)
    return combined


def generate_smart_wordlist(osint_data, jarvis):
    """OSINT verilerinden hedefe özel kelime listesi üretir."""
    jarvis.think("Toplanan OSINT verileri üzerinden gelişmiş wordlist oluşturuluyor")

    base_words = set()
    separators = ["", ".", "-", "_", "!"]
    suffixes = ["", "123", "1234", "12345", "2023", "2024", "2025", "01", "!", "_", "admin", "test"]

    for email in osint_data.get("emails", []):
        local = email.split("@")[0]
        base_words.update({local, local.lower(), local.capitalize()})

    for uname in osint_data.get("usernames", []):
        base_words.update({uname, uname.lower(), uname.capitalize()})

    for domain in osint_data.get("domains", []):
        if "." in domain:
            root = domain.split(".")[0]
            base_words.update({root, domain.replace('.', ''), root.lower(), root.capitalize()})
            base_words.update({domain, domain.lower()})

    for url in osint_data.get("urls", []):
        cleaned = url.replace("https://", "").replace("http://", "").strip("/)")
        for part in cleaned.replace("/", " ").replace("?", " ").split():
            if part and len(part) > 2:
                base_words.add(part)

    for name in osint_data.get("names", []):
        for part in name.split():
            if len(part) > 2:
                base_words.update({part, part.lower(), part.capitalize()})

    if jarvis.ask_yes_no("Wordlist'e hedefin şirket/kişi adını veya önemli tarihleri eklemek ister misiniz?"):
        company = ask("Firma / Kişi Adı (örn: Acme): ")
        year = ask("Önemli Yıl (örn: 2023): ")
        if company:
            base_words.update({company, company.lower(), company.capitalize()})
        if year:
            base_words.add(year)

    base_words = {w for w in base_words if w and len(w) > 2}
    if not base_words:
        jarvis.speak("Üretim için yeterli veri bulunamadı.")
        return

    wordlist = set()
    for word in base_words:
        candidates = {word, word.lower(), word.capitalize(), word.upper()}
        for candidate in candidates:
            wordlist.add(candidate)
            for sep in separators:
                for suffix in suffixes:
                    wordlist.add(f"{candidate}{sep}{suffix}".strip(sep))
                    if suffix:
                        wordlist.add(f"{candidate}{suffix}")
            if len(candidate) <= 20:
                wordlist.update(leet_variations(candidate))
                wordlist.update(reverse_engineer_wordlist({candidate}))

    wordlist = sorted({w for w in wordlist if w and len(w) <= 40})
    jarvis.report_finding("Özel Wordlist Üretildi", f"Toplam {len(wordlist)} kelime üretildi.")

    if Config.ACTIVE_CASE:
        out_dir = Config.CASES_DIR / Config.ACTIVE_CASE / "wordlists"
    else:
        out_dir = Path.cwd() / "wordlists"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "smart_wordlist.txt"

    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(wordlist))

    jarvis.speak(f"Özel wordlist başarıyla kaydedildi: {out_path}")
    add_finding(f"Wordlist oluşturuldu: {out_path} ({len(wordlist)} kelime)")
    
    return out_path


def wordlist_manager():
    """Wordlist yönetim menüsü."""
    section("📝 WORDLIST YÖNETİMİ")
    
    opts = {
        "1": "Yaygın wordlistleri görüntüle",
        "2": "Özel wordlist oluştur",
        "3": "Wordlist'leri birleştir",
        "0": "Geri"
    }
    
    for k, v in opts.items():
        print(f"  {C.YELLOW}[{k}]{C.RESET} {v}")
    
    ch = ask("Seçim: ")
    
    if ch == "0":
        return
    elif ch == "1":
        wordlist_paths = [
            "/usr/share/wordlists/rockyou.txt",
            "/usr/share/seclists/Passwords/Common-Credentials/10-million-password-list-top-100000.txt",
            "/usr/share/seclists/Discovery/Web-Content/common.txt",
        ]
        for path in wordlist_paths:
            p = Path(path)
            if p.exists():
                lines = p.read_text().splitlines()
                ok(f"{path}: {len(lines)} kelime")
            else:
                info(f"{path}: Bulunamadı")
    elif ch == "2":
        # Özel wordlist oluştur (standalone)
        osint_data = {
            "emails": ask("E-postalar (virgülles): ").split(","),
            "usernames": ask("Usernames (virgülles): ").split(","),
            "domains": ask("Domainler (virgülles): ").split(","),
            "urls": ask("URL'ler (virgülles): ").split(","),
            "names": ask("Adlar (virgülles): ").split(","),
        }
        # Temizle
        for key in osint_data:
            osint_data[key] = [x.strip() for x in osint_data[key] if x.strip()]
        info(f"Kelime sayısı: {sum(len(v) for v in osint_data.values())}")


from core.http_client import get
import re
import os
import shutil
import socket
from pathlib import Path
from core.config import Config
from core.ui import section, ok, err, info, ask, C, result
from core.executor import run_tool
from core.logger import add_finding

def extract_emails(text):
    return re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text or "")

def extract_domains(text):
    domains = set(re.findall(r'\b(?:[a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}\b', text or ""))
    return domains

def normalize_list(values):
    return sorted({v.strip() for v in values if isinstance(v, str) and v.strip()})


def shodan_query():
    section("👁️ SHODAN OSINT")
    if not Config.SHODAN_API_KEY:
        err("SHODAN_API_KEY yapılandırılmamış. .env dosyasına ekleyin.")
        return

    try:
        import shodan
        api = shodan.Shodan(Config.SHODAN_API_KEY)
        ip = ask("Hedef IP: ")
        if not ip: return
        
        info(f"Shodan sorgulanıyor: {ip}")
        host = api.host(ip)
        
        ok(f"IP: {host.get('ip_str', '')}")
        result("Organizasyon", host.get('org', 'N/A'))
        result("İşletim Sistemi", host.get('os', 'N/A'))
        
        ports = host.get('ports', [])
        result("Açık Portlar", str(ports))
        add_finding(f"Shodan Açık Portlar ({ip}): {ports}")
        
        for item in host.get('data', []):
            print(f"\n  {C.YELLOW}Port: {item['port']}{C.RESET}")
            print(f"  {C.DIM}{item['data'].splitlines()[0] if item['data'] else 'Veri Yok'}{C.RESET}")

    except Exception as e:
        err(f"Shodan Hatası: {e}")

def wigle_query():
    section("📡 WiGLE KABLOSUZ OSINT")
    if not Config.WIGLE_API_KEY:
        err("WIGLE_API_KEY yapılandırılmamış. .env dosyasına ekleyin (Encoded credentials).")
        return

    bssid = ask("Hedef BSSID (MAC) (örn: 00:11:22:33:44:55): ")
    if not bssid: return
    
    headers = {
        'Accept': 'application/json',
        'Authorization': f'Basic {Config.WIGLE_API_KEY}'
    }
    
    try:
        info(f"WiGLE sorgulanıyor: {bssid}")
        r = get(f"https://api.wigle.net/api/v2/network/detail?netid={bssid}", headers=headers)
        if r.status_code == 200:
            data = r.json()
            if data.get("success"):
                results = data.get("results", [])
                if results:
                    res = results[0]
                    ok("Ağ Bulundu!")
                    result("SSID", res.get("ssid"))
                    result("Şifreleme", res.get("encryption"))
                    result("Enlem/Boylam", f"{res.get('trilat')}, {res.get('trilong')}")
                    add_finding(f"WiGLE BSSID: {bssid} -> SSID: {res.get('ssid')}")
                else:
                    warn("Ağ veri tabanında bulunamadı.")
            else:
                err(data.get("message", "Bilinmeyen hata"))
        else:
            err(f"HTTP Hatası: {r.status_code}")
    except Exception as e:
        err(f"WiGLE Hatası: {e}")

def run_advanced_osint(target, jarvis):
    """Jarvis tarafından çağrılan gelişmiş OSINT."""
    osint_data = {
        "emails": [],
        "names": [],
        "phones": [],
        "domains": [],
        "hosts": [],
        "urls": [],
        "usernames": [],
        "notes": []
    }

    jarvis.think("OSINT kaynakları taranıyor ve veriler ayrıştırılıyor")
    import shutil
    from core.executor import run_tool
    from urllib.parse import urlparse

    def add_results(key, items):
        if not items:
            return
        osint_data[key].extend(items)
        osint_data[key] = normalize_list(osint_data[key])

    def append_note(message):
        if message:
            osint_data["notes"].append(message)
            jarvis.report_finding("OSINT Notu", message)

    is_domain = "." in target and not target.replace(".", "").isdigit()
    if is_domain:
        jarvis.speak(f"{target} hedefinin bir alan adı (domain) olduğu tespit edildi.")

        if shutil.which("whois"):
            jarvis.think("WHOIS bilgileri toplanıyor", 1)
            whois_out = run_tool(["whois", target], timeout=90, realtime=False) or ""
            add_results("emails", extract_emails(whois_out))
            add_results("domains", extract_domains(whois_out))
            add_results("names", re.findall(r'Registrant(?: Name)?:\s*(.+)', whois_out, re.IGNORECASE))
            append_note(f"WHOIS çıktıdan {len(extract_emails(whois_out))} e-posta ve {len(re.findall(r'Registrant(?: Name)?:\s*(.+)', whois_out, re.IGNORECASE))} isim çıkarıldı.")
        else:
            append_note("WHOIS araması için yerel whois aracı bulunamadı.")

        if jarvis.ask_yes_no("crt.sh üzerinden pasif alt alan adı ve sertifika kayıtları toplayayım mı?"):
            try:
                jarvis.think("crt.sh sorgulanıyor", 1)
                resp = get(f"https://crt.sh/?q=%25.{target}&output=json", timeout=15)
                if resp and resp.ok:
                    data = resp.json()
                    found = []
                    for item in data:
                        if isinstance(item, dict):
                            if item.get("common_name"):
                                found.append(item["common_name"])
                            if item.get("name_value"):
                                found.extend(str(item["name_value"]).splitlines())
                    add_results("domains", found)
                    append_note(f"crt.sh’den {len(found)} alt alan adı/sertifika girdisi toplandı.")
            except Exception as ex:
                append_note(f"crt.sh sorgusu başarısız oldu: {ex}")

        if shutil.which("amass") or shutil.which("subfinder"):
            scanner = "amass" if shutil.which("amass") else "subfinder"
            if jarvis.ask_yes_no(f"{scanner} ile pasif subdomain keşfi yapayım mı?"):
                jarvis.think(f"{scanner} çalıştırılıyor", 2)
                if scanner == "amass":
                    out_file = str(Path("/tmp") / f"amass_{target}.txt")
                    run_tool(["amass", "enum", "-d", target, "-o", out_file], timeout=300, realtime=False)
                    if Path(out_file).exists():
                        with open(out_file, "r", encoding="utf-8", errors="ignore") as f:
                            discovered = [line.strip() for line in f if line.strip()]
                        add_results("domains", discovered)
                        append_note(f"amass ile {len(discovered)} alt alan adı bulundu.")
                else:
                    scan_out = run_tool(["subfinder", "-d", target, "-silent"], timeout=300, realtime=False) or ""
                    discovered = [line.strip() for line in scan_out.splitlines() if line.strip()]
                    add_results("domains", discovered)
                    append_note(f"subfinder ile {len(discovered)} alt alan adı bulundu.")
        else:
            append_note("Ne amass ne de subfinder yüklü; pasif subdomain keşfi atlandı.")

        if shutil.which("theHarvester") and jarvis.ask_yes_no("theHarvester ile e-posta ve alt alan adı taraması yapayım mı?"):
            jarvis.think("theHarvester çalıştırılıyor", 2)
            res = run_tool(["theHarvester", "-d", target, "-b", "google,bing,linkedin"], timeout=300, realtime=False) or ""
            add_results("emails", extract_emails(res))
            add_results("domains", extract_domains(res))
            append_note(f"theHarvester çıktısından {len(extract_emails(res))} e-posta ve {len(extract_domains(res))} domain elde edildi.")
        else:
            append_note("theHarvester adımı atlandı veya araç yüklü değil.")

        if shutil.which("spiderfoot") and jarvis.ask_yes_no("SpiderFoot ile ek OSINT taraması yapayım mı?"):
            jarvis.think("SpiderFoot çalıştırılıyor", 2)
            sf_out = run_tool(["spiderfoot", "-s", target], timeout=300, realtime=False) or ""
            add_results("emails", extract_emails(sf_out))
            add_results("domains", extract_domains(sf_out))
            append_note(f"SpiderFoot çıktısından {len(extract_emails(sf_out))} e-posta ve {len(extract_domains(sf_out))} domain tespit edildi.")
        else:
            append_note("SpiderFoot adımı atlandı veya araç mevcut değil.")

        if Config.SHODAN_API_KEY and jarvis.ask_yes_no("Shodan anahtarıyla hedef IP'sini analiz edeyim mi?"):
            try:
                import shodan
                ip_target = socket.gethostbyname(target)
                jarvis.think("Shodan sorgulanıyor", 1)
                host = shodan.Shodan(Config.SHODAN_API_KEY).host(ip_target)
                add_results("hosts", [host.get("ip_str", "")])
                add_results("names", [host.get("org", ""), host.get("os", "")])
                append_note(f"Shodan’dan {ip_target} için bilgi toplandı.")
            except Exception as e:
                append_note(f"Shodan sorgusu atlandı: {e}")
    else:
        jarvis.speak(f"{target} hedefi için sosyal medya taraması uygun görünüyor.")
        if shutil.which("sherlock") and jarvis.ask_yes_no("Sherlock kullanarak kullanıcı adı taraması yapayım mı?"):
            jarvis.think(f"Sherlock çalıştırılıyor: {target}", 2)
            res = run_tool(["sherlock", target, "--timeout", "3"], timeout=300, realtime=False) or ""
            profiles = [line.strip() for line in res.splitlines() if line.strip() and line.startswith("http")]
            add_results("usernames", [target])
            add_results("urls", profiles)
            append_note(f"Sherlock çıktısından {len(profiles)} profil URL'si bulundu.")
        else:
            append_note("Sherlock yüklü değil veya adım atlandı.")

    if osint_data["domains"]:
        for domain in osint_data["domains"][:20]:
            add_finding(f"OSINT Domain: {domain}")
    if osint_data["emails"]:
        for email in osint_data["emails"][:20]:
            add_finding(f"OSINT Email: {email}")
    if osint_data["urls"]:
        for url in osint_data["urls"][:20]:
            add_finding(f"OSINT URL: {url}")
    if osint_data["usernames"]:
        for uname in osint_data["usernames"][:20]:
            add_finding(f"OSINT Username: {uname}")

    summary = (
        f"OSINT Summary: {len(osint_data['domains'])} domain, {len(osint_data['emails'])} e-posta, "
        f"{len(osint_data['usernames'])} kullanıcı adı, {len(osint_data['hosts'])} host bilgisi."
    )
    jarvis.report_finding("OSINT Summary", summary)
    return osint_data


def theharvester_scan(domain):
    section("🔎 theHarvester E-Posta ve Alt Alan Tarama")
    if not shutil.which("theHarvester"):
        warn = getattr(__import__('core.ui'), 'warn')
        warn("theHarvester bulunamadı. Kurmak için: sudo apt install theharvester veya pip install theHarvester")
        return

    try:
        res = run_tool(["theHarvester", "-d", domain, "-b", "google,bing,linkedin"], timeout=300, realtime=False)
        if res:
            import re
            emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', res)
            if emails:
                ok(f"{len(set(emails))} adet e-posta bulundu.")
                add_finding(f"theHarvester E-postalar ({domain}): {list(set(emails))}")
            else:
                info("theHarvester çıktı verdi ama e-posta bulunamadı.")
    except Exception as e:
        err(f"theHarvester hatası: {e}")


def passive_subdomain_enum(domain):
    section("🌐 Pasif Alt Alan Adı Keşfi (amass/subfinder)")
    found = []
    if shutil.which("amass"):
        out = f"/tmp/amass_{domain}.txt"
        run_tool(["amass", "enum", "-d", domain, "-o", out], timeout=600)
        try:
            with open(out, "r") as f:
                for line in f:
                    name = line.strip()
                    if name and name not in found:
                        found.append(name)
        except Exception:
            pass
    elif shutil.which("subfinder"):
        out = run_tool(["subfinder", "-d", domain, "-silent"], timeout=300, realtime=False)
        if out:
            for line in out.splitlines():
                name = line.strip()
                if name and name not in found:
                    found.append(name)
    else:
        info("Ne amass ne de subfinder bulunamadı. Hızlı kontrol için crt.sh veya common subdomain testi yapılacak.")
        try:
            r = get(f"https://crt.sh/?q=%25.{domain}&output=json", timeout=10)
            if r.ok:
                for it in r.json():
                    if isinstance(it, dict):
                        nv = it.get('name_value') or it.get('common_name')
                        if nv:
                            for n in str(nv).splitlines():
                                n = n.strip()
                                if domain in n and n not in found:
                                    found.append(n)
        except Exception:
            pass

    if found:
        ok(f"{len(found)} adet alt alan bulundu.")
        add_finding(f"Pasif subdomain ({domain}): {found}")
        for s in found[:20]:
            print(f"  {C.DIM}{s}{C.RESET}")
    else:
        warn("Alt alan bulunamadı (pasif).")


def google_dork_helper(domain):
    section("🔎 Google Dork Önerileri")
    dorks = [
        f"site:{domain} ext:pdf",
        f"site:{domain} ext:docx",
        f"site:{domain} intext:password",
        f"site:{domain} intext:secret",
        f"site:{domain} ext:env",
    ]
    ok("Aşağıdaki Google Dork sorgularını kullanabilirsiniz:")
    for d in dorks:
        print(f"  {C.CYAN}{d}{C.RESET}")
    add_finding(f"Google Dork Önerileri ({domain}): {dorks}")

def run_osint_module():
    while True:
        section("🕵️ OSINT Intelligence")
        opts = {
            "1": "Shodan IP Sorgusu",
            "2": "WiGLE Kablosuz Ağ Sorgusu",
            "3": "Pasif Alt Alan Adı Keşfi (amass/subfinder/crt.sh)",
            "4": "E-posta Toplama (theHarvester)",
            "5": "Google Dork Önerisi",
            "6": "Jarvis Gelişmiş OSINT",
            "0": "Ana Menüye Dön"
        }
        for k, v in opts.items():
            print(f"  {C.YELLOW}[{k}]{C.RESET} {v}")
            
        ch = ask("Seçim: ")
        if ch == "0": break
        elif ch == "1":
            shodan_query()
        elif ch == "2":
            wigle_query()
        elif ch == "3":
            domain = ask("Hedef domain (örn: example.com): ")
            if domain:
                passive_subdomain_enum(domain)
        elif ch == "4":
            domain = ask("Hedef domain (örn: example.com): ")
            if domain:
                theharvester_scan(domain)
        elif ch == "5":
            domain = ask("Hedef domain (örn: example.com): ")
            if domain:
                google_dork_helper(domain)
        elif ch == "6":
            target = ask("Jarvis için hedef girin (domain veya username): ")
            if target:
                try:
                    from modules.osint import run_advanced_osint as adv
                    # If Jarvis integration exists, call it via run_advanced_osint; otherwise fallback
                    jarvis = None
                    try:
                        from modules.jarvis import Jarvis
                        jarvis = Jarvis(silent_mode=False)
                    except Exception:
                        jarvis = None
                    if jarvis:
                        adv(target, jarvis)
                    else:
                        info("Jarvis modülü yüklenemedi; run_advanced_osint çağrısı atlandı.")
                except Exception as e:
                    err(f"Jarvis entegrasyonu hatası: {e}")


import requests
import re
import shutil
import socket
from urllib.parse import urljoin, urlparse
from pathlib import Path
from core.config import Config
from core.http_client import get, post, request, make_session
from core.ui import section, ok, warn, err, info, ask, C, hdr
from core.executor import run_tool
from core.logger import add_finding

COMMON_SUBDOMAINS = ["www", "api", "mail", "dev", "test", "portal", "admin", "ftp", "webmail", "staging"]
COMMON_FILES = ["robots.txt", "sitemap.xml", "security.txt", ".git/config", ".env"]


def normalize_url(target_url):
    if not target_url.startswith("http"):
        target_url = "http://" + target_url
    return target_url.rstrip("/")


def extract_domain(target_url):
    parsed = urlparse(target_url)
    host = parsed.netloc or parsed.path
    if ":" in host:
        host = host.split(":")[0]
    return host


def fetch_common_files(target_url):
    for path in COMMON_FILES:
        try:
            r = get(urljoin(target_url + "/", path), timeout=6, verify=False, allow_redirects=True)
            if r.status_code == 200:
                ok(f"{path} bulundu: {r.url}")
                add_finding(f"Web Araştırma: {path} bulundu -> {r.url}")
                if path in ["robots.txt", "security.txt"]:
                    for line in r.text.splitlines()[:10]:
                        print(f"  {C.DIM}{line}{C.RESET}")
        except Exception:
            pass


def discover_subdomains(domain):
    found = []
    for sub in COMMON_SUBDOMAINS:
        test_host = f"{sub}.{domain}"
        for scheme in ["http://", "https://"]:
            try:
                r = get(f"{scheme}{test_host}", timeout=3, verify=False, allow_redirects=False)
                if r.status_code in [200, 301, 302, 403]:
                    found.append(f"{scheme}{test_host}")
                    add_finding(f"Subdomain bulundu: {scheme}{test_host} ({r.status_code})")
                    break
            except Exception:
                continue
    if found:
        ok("Olası alt alan adları bulundu:")
        for host in found[:10]:
            print(f"  {C.DIM}{host}{C.RESET}")
    else:
        warn("Hızlı subdomain keşfi sonucunda bir şey bulunamadı.")


def find_parameterized_links(html, target_url):
    found = set()
    for href in re.findall(r'href=["\'](.*?)["\']', html, re.IGNORECASE):
        if href.startswith('#') or href.startswith('javascript:'):
            continue
        if not href.startswith('http'):
            href = urljoin(target_url + '/', href)
        if '?' in href or any(href.lower().endswith(ext) for ext in ['.php', '.asp', '.aspx', '.jsp', '.html']):
            found.add(href)
    return sorted(found)


def discover_forms(html, target_url):
    forms = []
    for form_html in re.findall(r'<form\b[^>]*>.*?</form>', html, re.DOTALL | re.IGNORECASE):
        action_match = re.search(r'action=["\'](.*?)["\']', form_html, re.IGNORECASE)
        method_match = re.search(r'method=["\'](.*?)["\']', form_html, re.IGNORECASE)
        action = action_match.group(1) if action_match else ''
        method = method_match.group(1).upper() if method_match else 'GET'
        if action and not action.startswith('http'):
            action = urljoin(target_url + '/', action)
        inputs = re.findall(r'name=["\'](.*?)["\']', form_html, re.IGNORECASE)
        if inputs:
            forms.append({'action': action or target_url, 'method': method, 'inputs': inputs})
    return forms


def run_directory_fuzz(target_url, jarvis):
    wordlists = [
        '/usr/share/wordlists/dirb/common.txt',
        '/usr/share/seclists/Discovery/Web-Content/common.txt',
        '/usr/share/wordlists/dirbuster/directory-list-2.3-medium.txt'
    ]
    chosen = next((w for w in wordlists if Path(w).exists()), wordlists[0])
    found = []
    if shutil.which('ffuf'):
        jarvis.think('FFUF dizin taraması başlatılıyor', 2)
        output = run_tool(['ffuf', '-u', f'{target_url}/FUZZ', '-w', chosen, '-mc', '200,301,302,403', '-t', '40'], timeout=360, realtime=False) or ''
        if output:
            for line in output.splitlines():
                if 'Status' in line or 'Found' in line:
                    continue
                if '200' in line or '301' in line or '302' in line or '403' in line:
                    found.append(line.strip())
    elif shutil.which('gobuster'):
        jarvis.think('Gobuster dizin taraması başlatılıyor', 2)
        output = run_tool(['gobuster', 'dir', '-u', target_url, '-w', chosen, '-t', '40', '-q'], timeout=360, realtime=False) or ''
        for line in output.splitlines():
            if line.startswith('/') or 'http' in line:
                found.append(line.strip())
    else:
        jarvis.think('Yerel dizin taraması için temel anahtar kelimeler deneniyor', 1)
        tested = ['admin', 'login', 'dashboard', 'backup', 'config', '.git', '.env']
        for candidate in tested:
            test_url = urljoin(target_url + '/', candidate)
            try:
                r = get(test_url, timeout=4, verify=False, allow_redirects=False)
                if r.status_code in [200, 301, 302, 403]:
                    found.append(f'{r.status_code} {test_url}')
            except Exception:
                pass
    return sorted(set(found))


def analyze_security_headers(response):
    security_headers = {
        'Content-Security-Policy': 'Eksik CSP header, XSS saldırı yüzeyi artabilir.',
        'X-Frame-Options': 'Eksik X-Frame-Options, clickjacking riski olabilir.',
        'X-Content-Type-Options': 'Eksik X-Content-Type-Options, MIME sniffing riski olabilir.',
        'Strict-Transport-Security': 'Eksik HSTS, HTTPS zorunluluğu sağlanmıyor olabilir.',
        'Referrer-Policy': 'Eksik Referrer-Policy, gizlilik sızıntısı olabilir.',
        'Permissions-Policy': 'Eksik Permissions-Policy, tarayıcı API sınırlamaları sağlanmamış olabilir.'
    }
    results = []
    for header, warning_text in security_headers.items():
        if header not in response.headers:
            results.append((header, warning_text))
    cookies = response.headers.get('Set-Cookie', '')
    if cookies and 'secure' not in cookies.lower():
        results.append(('Set-Cookie', 'Cookie Secure bayrağı eksik olabilir.'))
    if cookies and 'httponly' not in cookies.lower():
        results.append(('Set-Cookie', 'Cookie HttpOnly bayrağı eksik olabilir.'))
    return results


def web_research(target_url):
    section("🔎 WEB TEMELLİ ARAŞTIRMA")
    target_url = normalize_url(target_url)
    domain = extract_domain(target_url)
    if not domain:
        err("Geçerli bir hedef URL girin.")
        return

    hdr("1. DOMAIN & WHOIS / DNS BİLGİSİ")
    if shutil.which("whois"):
        run_tool(["whois", domain], timeout=90)
    else:
        warn("whois bulunamadı. Domain sorgulaması için komutu kurun.")

    if shutil.which("dig"):
        run_tool(["dig", "+short", domain], timeout=30)
    else:
        try:
            answers = socket.getaddrinfo(domain, None)
            uniq = sorted({item[4][0] for item in answers})
            ok(f"DNS Çözümlemeleri: {uniq}")
        except Exception as ex:
            warn(f"DNS çözümleme hatası: {ex}")

    hdr("2. CERTIFICATE & SUBDOMAIN ARAŞTIRMA")
    try:
        r = get(f"https://crt.sh/?q=%25.{domain}&output=json", timeout=10)
        if r.ok:
            entries = r.json()
            names = set()
            for item in entries:
                if isinstance(item, dict):
                    if item.get("common_name"):
                        names.add(item["common_name"])
                    if item.get("name_value"):
                        names.update({n.strip() for n in str(item["name_value"]).splitlines()})
            names = {name for name in names if domain in name}
            if names:
                ok("CRT.SH üzerinden alt alan adı ve sertifika bilgileri bulundu:")
                for name in sorted(names)[:10]:
                    print(f"  {C.DIM}{name}{C.RESET}")
            else:
                warn("CRT.SH'de kayıtlı alt alan adı bulunamadı.")
        else:
            warn("CRT.SH sorgusu yanıt vermedi.")
    except Exception:
        warn("CRT.SH sorgusu başarısız oldu.")

    hdr("3. HIZLI DOSYA & KEŞİF TARAYICI")
    fetch_common_files(target_url)
    discover_subdomains(domain)

    hdr("4. GOOGLE DORK ÖNERİSİ")
    dork = f"site:{domain} ext:pdf OR ext:docx OR ext:txt OR intext:password OR intext:secret"
    info(f"Önerilen arama: {C.CYAN}{dork}{C.RESET}")
    add_finding(f"Web Araştırma Dork: {dork}")

    hdr("WEB ARAŞTIRMA TAMAMLANDI")
    info("Web hedefi için bulgular Case Management'e kaydedildi.")


def web_scan(target_url):
    section("🤖 WEB PENETRASYON TARAMASI")
    target_url = normalize_url(target_url)
    info(f"Otonom test başlatılıyor: {target_url}")

    hdr("1. SERVER, HEADER & GÜVENLİK ANALİZİ")
    try:
        r = session.get(target_url, timeout=8, verify=False, allow_redirects=True)
        server = r.headers.get("Server", "Bulunamadı")
        ok(f"Server: {server}")
        add_finding(f"Server Info ({target_url}): {server}")

        missing_headers = analyze_security_headers(r)
        if missing_headers:
            for hdr_name, warning_text in missing_headers:
                warn(f"{hdr_name}: {warning_text}")
                add_finding(f"Güvenlik Header Eksikliği ({target_url}): {hdr_name}")
        else:
            ok("Tüm kritik güvenlik başlıkları mevcut görünüyor.")

        if "Set-Cookie" in r.headers:
            cookies = r.headers.get("Set-Cookie", "")
            if "secure" not in cookies.lower() or "httponly" not in cookies.lower():
                warn("Set-Cookie başlıkları güvenli bayraklarla gönderilmiyor olabilir.")

        flags = re.findall(r"(?:flag|ctf|key|secret)\{[a-zA-Z0-9_\-\.\!]+\}", r.text, re.IGNORECASE)
        if flags:
            ok(f"Ana sayfada flag bulundu: {flags[0]}")
            add_finding(f"Ana sayfa flag: {flags[0]}")
    except Exception as e:
        err(f"Bağlantı hatası: {e}")
        return

    hdr("2. HTTP METOT KONTROLÜ (HTTP METHODS)")
    allowed_methods = []
    for method in ["OPTIONS", "GET", "POST", "PUT", "DELETE", "PATCH"]:
        try:
            res_m = request(method, target_url, timeout=3, verify=False)
            if res_m.status_code != 405:
                allowed_methods.append(method)
        except Exception:
            pass
    if allowed_methods:
        ok(f"İzin verilen/Yanıt dönen metotlar: {', '.join(allowed_methods)}")
        add_finding(f"HTTP Metotları ({target_url}): {', '.join(allowed_methods)}")
        if "PUT" in allowed_methods or "DELETE" in allowed_methods:
            warn("Tehlikeli HTTP metotları (PUT/DELETE) etkin olabilir!")

    hdr("3. ROBOTS.TXT / SITEMAP / SECURITY.TXT")
    for path in ["robots.txt", "sitemap.xml", "security.txt"]:
        try:
            resp = get(urljoin(target_url + "/", path), timeout=6, verify=False, allow_redirects=True)
            if resp.status_code == 200:
                ok(f"{path} bulundu: {resp.url}")
                add_finding(f"Web Araştırma: {path} bulundu -> {resp.url}")
                if path in ["robots.txt", "security.txt"]:
                    for line in resp.text.splitlines()[:8]:
                        print(f"  {C.DIM}{line}{C.RESET}")
            else:
                warn(f"{path} bulunamadı veya erişilemedi.")
        except Exception:
            warn(f"{path} alınamadı.")

    hdr("4. YEREL / DİZİN TARAMASI")
    # Genişletilmiş kelime listesi
    extended_dirs = [
        "admin", "login", ".git", "backup.zip", "test", "api", "dashboard", "wp-admin", ".env",
        "config", "config.php", "db.php", "db", "database", "backup", "backup.sql", "sql", "install",
        "setup", "admin.php", "administrator", "panel", "controlpanel", "private", "secret", "tmp",
        "temp", "logs", "log", "error_log", "upload", "uploads", "files", "images", "assets", "js",
        "css", "dev", "devel", "development", "staging", "v1", "v2", "swagger", "docs", "robots.txt"
    ]
    
    found_dirs = []
    # Threading kullanarak taramayı hızlandıralım
    from concurrent.futures import ThreadPoolExecutor
    
    def test_single_dir(d):
        test_url = urljoin(target_url + "/", d)
        try:
            r = get(test_url, timeout=4, allow_redirects=False, verify=False)
            if r.status_code in [200, 301, 302, 403]:
                return (r.status_code, test_url)
        except Exception:
            pass
        return None

    dir_results = run_directory_fuzz(target_url, jarvis=type('X', (), {'think': lambda self, message, duration=1: None}))
    if dir_results:
        for result in dir_results[:10]:
            ok(result)
            add_finding(f"Dizin Taraması: {result}")
    else:
        warn("Dizin taraması önemli bir sonuç üretmedi.")

    hdr("5. DİNAMİK PARAMETRE & FORM KEŞFİ")
    # Sayfadan linkleri, parametreleri ve form input alanlarını çekmeye çalışalım
    found_urls = []
    found_forms = []

    try:
        r_main = get(target_url, timeout=8, verify=False)
        found_urls = find_parameterized_links(r_main.text, target_url)
        found_forms = discover_forms(r_main.text, target_url)

    except Exception:
        pass

    # Eğer dinamik parametreli link veya form bulunamadıysa varsayılan test adresini ekleyelim
    test_param_url = urljoin(target_url + "/", "index.php?id=1")
    if not found_urls and not found_forms:
        info(f"Dinamik girdi bulunamadı, varsayılan test adresi kullanılacak: {test_param_url}")
        found_urls.append(test_param_url)
    else:
        if found_urls:
            info(f"Keşfedilen parametreli/dinamik linkler: {found_urls[:5]}")
        if found_forms:
            info(f"Keşfedilen dinamik formlar: {len(found_forms)} adet bulundu.")

    # XSS ve SQLi testleri
    xss_payload = "<script>alert('kernel-cli')</script>"
    sqli_payload = "'"

    # A. Linkler üzerinden testler (GET)
    for test_url in found_urls[:5]:
        hdr(f"Link Test ediliyor: {test_url}")
        
        # XSS Testi
        try:
            r_xss = get(test_url + xss_payload, timeout=4, verify=False)
            if xss_payload in r_xss.text:
                warn(f"Olası Reflected XSS bulundu! Payload yansıtıldı: {test_url}")
                add_finding(f"Reflected XSS: {test_url} ile payload {xss_payload}")
            else:
                ok("XSS yansıtma tespit edilmedi.")
        except Exception:
            warn("XSS testi tamamlanamadı.")

        # SQLi Testi
        try:
            r_sqli = get(test_url + sqli_payload, timeout=4, verify=False)
            if any(marker in r_sqli.text.lower() for marker in ["syntax", "mysql", "warning", "unterminated", "sql state", "mariadb"]):
                warn(f"Olası SQL Injection hatası tespit edildi: {test_url}")
                add_finding(f"SQLi Error-based: {test_url} ile payload {sqli_payload}")
            else:
                ok("SQL hata metni bulunamadı.")
        except Exception:
            warn("SQLi testi tamamlanamadı.")

    # B. Formlar üzerinden testler (POST/GET)
    for form in found_forms[:3]:
        hdr(f"Form Test ediliyor (Action: {form['action']} - Method: {form['method']})")
        # Her bir input alanı için payloadları gönderelim
        for inp in form["inputs"]:
            # SQLi Testi
            data = {}
            for other_inp in form["inputs"]:
                data[other_inp] = "test"
            data[inp] = sqli_payload
            
            try:
                if form["method"] == "POST":
                    r_sqli = post(form["action"], data=data, timeout=4, verify=False)
                else:
                    r_sqli = get(form["action"], params=data, timeout=4, verify=False)
                
                if any(marker in r_sqli.text.lower() for marker in ["syntax", "mysql", "warning", "unterminated", "sql state", "mariadb"]):
                    warn(f"Form input '{inp}' üzerinde olası SQL Injection hatası tespit edildi!")
                    add_finding(f"Form SQLi Error-based: {form['action']} (input: {inp})")
            except Exception:
                pass

            # XSS Testi
            data[inp] = xss_payload
            try:
                if form["method"] == "POST":
                    r_xss = post(form["action"], data=data, timeout=4, verify=False)
                else:
                    r_xss = get(form["action"], params=data, timeout=4, verify=False)
                
                if xss_payload in r_xss.text:
                    warn(f"Form input '{inp}' üzerinde olası XSS (Reflected) tespit edildi!")
                    add_finding(f"Form XSS Reflected: {form['action']} (input: {inp})")
            except Exception:
                pass

    hdr("WEB TESTİ TAMAMLANDI")
    info("Web taraması tamamlandı.")


def run_web_auto():
    section("🤖 KERNEL-CLI OTONOM WEB PENTEST")
    target_url = ask("Hedef URL (örn: http://testphp.vulnweb.com): ")
    if not target_url:
        return

    target_url = normalize_url(target_url)
    opts = {
        "1": "Hızlı Web Taraması (Zafiyet + keşif)",
        "2": "Web Temelli Araştırma (WHOIS / CRT.SH / Subdomain)",
        "0": "Geri"
    }
    for k, v in opts.items():
        print(f"  {C.YELLOW}[{k}]{C.RESET} {v}")

    ch = ask("Seçim: ")
    if ch == "0":
        return
    elif ch == "1":
        web_scan(target_url)
    elif ch == "2":
        web_research(target_url)


def run_advanced_web(target, jarvis):
    """Jarvis tarafından yönetilen gelişmiş web fuzzing modülü."""
    import shutil
    from core.executor import run_tool

    if not target.startswith("http"):
        target = "http://" + target

    jarvis.think(f"Web servisleri inceleniyor: {target}")
    host = target.replace("http://", "").replace("https://", "").split("/")[0]

    wordlists = [
        "/usr/share/wordlists/dirb/common.txt",
        "/usr/share/seclists/Discovery/Web-Content/common.txt",
        "/usr/share/wordlists/dirbuster/directory-list-2.3-medium.txt"
    ]
    chosen = next((w for w in wordlists if Path(w).exists()), wordlists[0])

    if jarvis.ask_yes_no("Gobuster/FFUF ile gizli dizin taraması başlatayım mı?", default="Y"):
        if shutil.which("ffuf"):
            jarvis.think("FFUF çalıştırılıyor...", 2)
            res = run_tool(["ffuf", "-u", f"{target}/FUZZ", "-w", chosen, "-mc", "200,301,302,403", "-t", "50"], timeout=360, realtime=False) or ""
            if res:
                jarvis.report_finding("FFUF", "Dizin taraması tamamlandı.")
                if Config.ACTIVE_CASE:
                    out_dir = Config.CASES_DIR / Config.ACTIVE_CASE / "web_scans"
                    out_dir.mkdir(parents=True, exist_ok=True)
                    with open(out_dir / f"ffuf_{host}.txt", "w", encoding="utf-8") as f:
                        f.write(res)
        elif shutil.which("gobuster"):
            jarvis.think("Gobuster çalıştırılıyor...", 2)
            res = run_tool(["gobuster", "dir", "-u", target, "-w", chosen, "-t", "50", "-q"], timeout=360, realtime=False) or ""
            if res:
                jarvis.report_finding("Gobuster", "Dizin taraması tamamlandı.")
                if Config.ACTIVE_CASE:
                    out_dir = Config.CASES_DIR / Config.ACTIVE_CASE / "web_scans"
                    out_dir.mkdir(parents=True, exist_ok=True)
                    with open(out_dir / f"gobuster_{host}.txt", "w", encoding="utf-8") as f:
                        f.write(res)
        else:
            jarvis.speak("Ne FFUF ne de Gobuster bulunamadı. Yerel tarama moduna geçiyorum.")
            local_dirs = run_directory_fuzz(target, jarvis)
            for entry in local_dirs:
                jarvis.report_finding("Dizin Tarama", entry)

    if jarvis.ask_yes_no("Web hedefinde XSS/SQLi parametre taraması yapayım mı?", default="Y"):
        jarvis.think("Parametre keşfi başlatılıyor", 2)
        jarvis.report_finding("Parametre Fuzzing", "Çoklu XSS ve SQL payload testi yapılıyor.")
        web_scan(target)

    if jarvis.ask_yes_no("Web uygulamasına özel HTTP header denemeleri ve tarama sonuçlarını kaydedeyim mi?", default="H"):
        jarvis.think("HTTP header denemeleri yapılıyor", 2)
        session = make_session()
        user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "curl/7.68.0",
            "Mozilla/5.0 (X11; Linux x86_64)",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"
        ]
        for ua in user_agents:
            try:
                headers = {"User-Agent": ua, "Referer": target}
                r = session.get(target, headers=headers, timeout=10, verify=False)
                jarvis.report_finding("HTTP Denemesi", f"{ua} -> {r.status_code}")
            except Exception as ex:
                jarvis.report_finding("HTTP Denemesi Hata", str(ex))

    if jarvis.ask_yes_no("Web hedefinde robots.txt ve güvenlik dosyalarını kontrol edeyim mi?", default="Y"):
        try:
            info(f"robots.txt kontrol ediliyor: {target}")
            r = get(urljoin(target + "/", "robots.txt"), timeout=10)
            if r and r.status_code == 200:
                jarvis.report_finding("robots.txt", "Bulundu")
                if Config.ACTIVE_CASE:
                    out_dir = Config.CASES_DIR / Config.ACTIVE_CASE / "web_scans"
                    out_dir.mkdir(parents=True, exist_ok=True)
                    with open(out_dir / f"robots_{host}.txt", "w", encoding="utf-8") as f:
                        f.write(r.text)
            else:
                jarvis.report_finding("robots.txt", "Bulunamadı veya erişilemedi")
        except Exception as ex:
            jarvis.report_finding("robots.txt Hata", str(ex))

    jarvis.speak("Web incelemesi tamamlandı. Çıktılar Case Log içine kaydedildi.")


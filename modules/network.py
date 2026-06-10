import os
import shutil
import socket
import re
from urllib.parse import urlparse
from pathlib import Path
from core.config import Config
from core.http_client import get, make_session
from core.ui import section, hdr, err, ask, C, ok, info, warn
from core.executor import run_tool
from core.logger import add_finding


def normalize_list(values):
    return sorted({v.strip() for v in values if isinstance(v, str) and v.strip()})


def show_disclaimer():
    section("⚠️ AĞ SALDIRI UYARISI")
    print(f"  {C.YELLOW}Bu seçenekler yalnızca izinli ve yetkili ortamlarda kullanılmalıdır.{C.RESET}")
    ch = ask("Devam etmek istiyor musunuz? (e/H) ")
    return ch.lower() == "e"


def nmap_menu():
    section("🗺️  NMAP PORT TARAMA")
    if not shutil.which("nmap"):
        err("nmap bulunamadı. Lütfen kurun (veya WSL üzerinden çalıştırın).")
        return

    opts = {
        "1": "Hızlı tarama (top 1000 port)",
        "2": "Tam tarama (0-65535)",
        "3": "Servis & versiyon tespiti (-sV)",
        "4": "Agresif tarama (-A)",
        "5": "Zafiyet scriptleri (--script vuln)",
        "0": "Geri"
    }
    for k, v in opts.items():
        print(f"  {C.YELLOW}[{k}]{C.RESET} {v}")
    
    ch = ask("Seçim: ")
    if ch == "0":
        return

    target = ask("Hedef IP/Host: ")
    if not target:
        return

    cmds = {
        "1": ["nmap", "-T4", "--open", target],
        "2": ["nmap", "-T4", "-p-", "--open", target],
        "3": ["nmap", "-sV", "-T4", target],
        "4": ["nmap", "-A", "-T4", target],
        "5": ["nmap", "--script", "vuln", "-T4", target],
    }
    
    if ch in cmds:
        run_tool(cmds[ch], timeout=600)


def ping_sweep_menu():
    section("📡 PING SWEEP / AĞ KEŞFİ")
    if not show_disclaimer():
        return

    target = ask("CIDR network veya IP aralığı (örn: 192.168.1.0/24): ")
    if not target:
        return

    if shutil.which("nmap"):
        run_tool(["nmap", "-sn", target], timeout=240)
    elif shutil.which("arp-scan"):
        run_tool(["arp-scan", "--localnet"], timeout=120)
    else:
        warn("Ne nmap ne de arp-scan bulunamadı. Ağ cihazlarını keşfetmek için bu araçları yükleyin.")


def dns_recon_menu():
    section("🌐 DNS & WHOIS BİLGİSİ")
    target = ask("Hedef domain veya host: ")
    if not target:
        return

    if ":" in target:
        target = target.split(":")[0]

    if shutil.which("whois"):
        run_tool(["whois", target], timeout=90)
    else:
        info("whois bulunamadı. DNS sorguları çalıştırılıyor.")
        try:
            addr = socket.gethostbyname(target)
            ok(f"IP Adresi: {addr}")
        except Exception as ex:
            warn(f"Host çözümleme hatası: {ex}")

    if shutil.which("dig"):
        run_tool(["dig", "+short", target], timeout=30)
    else:
        info("dig bulunamadı. Python socket ile basit DNS çözümü deneniyor.")
        try:
            answers = socket.getaddrinfo(target, None)
            uniq = sorted({item[4][0] for item in answers})
            ok(f"DNS Çözümlemeleri: {uniq}")
        except Exception as ex:
            warn(f"DNS çözümleme hatası: {ex}")

    if "." in target and not target.replace('.', '').isdigit():
        try:
            info("crt.sh sertifika kayıtları sorgulanıyor...")
            resp = get(f"https://crt.sh/?q=%25.{target}&output=json", timeout=10)
            if resp.ok:
                subs = set()
                for item in resp.json():
                    if isinstance(item, dict):
                        if item.get("common_name"):
                            subs.add(item["common_name"])
                        if item.get("name_value"):
                            for name in str(item["name_value"]).splitlines():
                                subs.add(name.strip())
                subs = {s for s in subs if s and target in s}
                if subs:
                    ok("CRT.SH üzerinden alt alan adları bulundu:")
                    for s in sorted(subs)[:10]:
                        print(f"  {C.DIM}{s}{C.RESET}")
                else:
                    warn("crt.sh üzerinden ek alt alan adı bulunamadı.")
        except Exception:
            warn("crt.sh sorgusu başarısız oldu.")


def hping_menu():
    section("⚡ TCP/UDP FLOOD SALDIRILARI")
    if not show_disclaimer():
        return

    if not shutil.which("hping3"):
        warn("hping3 bulunamadı. Bu saldırıları kullanmak için yükleyin.")
        info("sudo apt install hping3")
        return

    opts = {
        "1": "SYN Flood (TCP)",
        "2": "UDP Flood",
        "3": "ICMP Flood",
        "0": "Geri"
    }
    for k, v in opts.items():
        print(f"  {C.YELLOW}[{k}]{C.RESET} {v}")
    ch = ask("Seçim: ")
    if ch == "0":
        return

    target = ask("Hedef IP: ")
    if not target:
        return
    port = ask("Hedef Port [80]: ") or "80"
    count = ask("Paket sayısı [1000]: ") or "1000"

    if ch == "1":
        run_tool(["hping3", "--syn", "-p", port, "-c", count, "--fast", target], timeout=180)
    elif ch == "2":
        run_tool(["hping3", "--udp", "-p", port, "--flood", target], timeout=180)
    elif ch == "3":
        run_tool(["hping3", "--icmp", "--flood", target], timeout=180)


def simple_http_flood(url, total, workers):
    import queue
    import threading

    q = queue.Queue()
    for _ in range(total):
        q.put(url)

    def worker():
        session = make_session()
        while not q.empty():
            try:
                target = q.get_nowait()
            except Exception:
                break
            try:
                session.get(target, timeout=5, verify=False)
            except Exception:
                pass
            finally:
                q.task_done()

    threads = []
    for _ in range(min(workers, total)):
        t = threading.Thread(target=worker, daemon=True)
        t.start()
        threads.append(t)

    q.join()


def http_stress_menu():
    section("🌍 HTTP STRES TESTİ")
    if not show_disclaimer():
        return

    target = ask("Hedef URL: ")
    if not target:
        return
    if not target.startswith("http"):
        target = "http://" + target

    count = int(ask("Toplam istek sayısı [100]: ") or "100")
    concurrent = int(ask("Eş zamanlı iş parçacığı [10]: ") or "10")

    if shutil.which("ab"):
        run_tool(["ab", "-n", str(count), "-c", str(concurrent), target], timeout=180)
    else:
        warn("ab bulunamadı. Python tabanlı basit HTTP istek döngüsü çalıştırılıyor.")
        simple_http_flood(target, count, concurrent)
        ok(f"{count} adet istek gönderildi (basit mod).")


def run_advanced_network(target, jarvis):
    """Jarvis tarafından yönetilen gelişmiş ağ taraması (Masscan / Naabu / Nmap / script)."""
    network_data = {"ports": [], "versions": [], "services": [], "scripts": [], "notes": []}

    jarvis.think("Ağ keşif modülleri hazırlanıyor")
    import shutil
    from core.logger import add_finding

    target_host = target.replace("http://", "").replace("https://", "").split("/")[0]
    try:
        target_ip = socket.gethostbyname(target_host)
    except Exception:
        target_ip = target_host

    def note(message):
        if message:
            network_data["notes"].append(message)
            jarvis.report_finding("Network Notu", message)

    discovered_ports = set()

    if shutil.which("masscan") and jarvis.ask_yes_no(f"Masscan ile {target_ip} üzerinde hızlı port keşfi yapayım mı?"):
        jarvis.think("Masscan çalıştırılıyor", 2)
        out_file = Path("/tmp") / f"masscan_{target_host}.txt"
        run_tool(["masscan", target_ip, "-p1-65535", "--rate", "1000", "-oL", str(out_file)], timeout=240, realtime=False)
        if out_file.exists():
            with open(out_file, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if line.startswith("open"):
                        parts = line.split()
                        if len(parts) > 3 and parts[2].isdigit():
                            discovered_ports.add(parts[2])
        if discovered_ports:
            note(f"Masscan ile {len(discovered_ports)} port keşfedildi.")
            add_finding(f"Masscan Portlar ({target_ip}): {sorted(discovered_ports)}")

    if not discovered_ports and shutil.which("naabu") and jarvis.ask_yes_no(f"Naabu ile {target_ip} üzerinde süper hızlı port keşfi yapayım mı?"):
        jarvis.think(f"Naabu çalıştırılıyor: {target_ip}", 2)
        res = run_tool(["naabu", "-host", target_ip, "-silent"], timeout=300, realtime=False) or ""
        for line in res.splitlines():
            if ":" in line and line.split(":")[-1].strip().isdigit():
                discovered_ports.add(line.split(":")[-1].strip())
        if discovered_ports:
            note(f"Naabu ile {len(discovered_ports)} açık port bulundu.")
            add_finding(f"Naabu Portlar ({target_ip}): {sorted(discovered_ports)}")

    if not discovered_ports and shutil.which("nmap") and jarvis.ask_yes_no(f"Masscan/Naabu sonuç vermedi, Nmap ile top 1000 port taraması yapayım mı?"):
        jarvis.think("Nmap top 1000 taraması başlatılıyor", 2)
        res = run_tool(["nmap", "-T4", "--top-ports", "1000", "--open", target_ip], timeout=420, realtime=False) or ""
        for line in res.splitlines():
            match = re.match(r"(\d+)/tcp\s+open", line)
            if match:
                discovered_ports.add(match.group(1))
        if discovered_ports:
            note(f"Nmap top 1000 taraması ile {len(discovered_ports)} port bulundu.")
            add_finding(f"Nmap Top Ports ({target_ip}): {sorted(discovered_ports)}")

    if not discovered_ports:
        note("Hiç port bulunamadı veya tarama araçları mevcut değil.")

    network_data["ports"] = sorted(discovered_ports)
    ports_str = ",".join(network_data["ports"]) if network_data["ports"] else ""

    if shutil.which("nmap") and jarvis.ask_yes_no("Bu portlarda Nmap versiyon ve script taraması yapayım mı?", default="Y"):
        jarvis.think("Nmap kapsamlı tarama başlatılıyor", 3)
        cmd = ["nmap", "-sV", "-sC", "--script", "vuln", "-T4", "-Pn", target_ip]
        if ports_str:
            cmd.extend(["-p", ports_str])
        else:
            cmd.append("--top-ports")
            cmd.append("1000")

        res = run_tool(cmd, timeout=720, realtime=False) or ""
        if Config.ACTIVE_CASE:
            out_dir = Config.CASES_DIR / Config.ACTIVE_CASE / "scans"
            out_dir.mkdir(parents=True, exist_ok=True)
            with open(out_dir / f"nmap_{target_host}.txt", "w", encoding="utf-8") as f:
                f.write(res)

        for line in res.splitlines():
            if "/tcp" in line and "open" in line:
                parts = line.split()
                if len(parts) >= 3:
                    svc = parts[2]
                    version = " ".join(parts[3:]) if len(parts) > 3 else ""
                    network_data["services"].append(f"{parts[0]} {svc}")
                    if version:
                        network_data["versions"].append(f"{parts[0]} {svc} {version}")
                    else:
                        network_data["versions"].append(f"{parts[0]} {svc}")
            if "VULNERABLE" in line or "CVE-" in line or "vuln" in line.lower():
                network_data["scripts"].append(line.strip())

        network_data["versions"] = normalize_list(network_data["versions"])
        network_data["services"] = normalize_list(network_data["services"])
        network_data["scripts"] = normalize_list(network_data["scripts"])

        if network_data["services"]:
            note(f"Nmap taraması {len(network_data['services'])} servis açığa çıkardı.")
            add_finding(f"Nmap Servisler ({target_ip}): {network_data['services']}")
        if network_data["scripts"]:
            note(f"Nmap script taraması {len(network_data['scripts'])} önemli çıktı topladı.")
            add_finding(f"Nmap Script Çıktısı ({target_ip}): {network_data['scripts']}")
    else:
        if not shutil.which("nmap"):
            note("Nmap bulunamadı; servis ve script taraması atlandı.")

    if shutil.which("nmap") and network_data["ports"] and jarvis.ask_yes_no("Ek Nmap HTTP/SMB/SSL/TCP script taraması yapayım mı?", default="H"):
        script_set = "http-title,http-methods,ssl-cert,smb-vuln*,ssh-hostkey"
        advanced_cmd = ["nmap", "-T4", "--script", script_set, "-p", ports_str, target_ip]
        adv_out = run_tool(advanced_cmd, timeout=480, realtime=False) or ""
        if Config.ACTIVE_CASE:
            out_dir = Config.CASES_DIR / Config.ACTIVE_CASE / "scans"
            out_dir.mkdir(parents=True, exist_ok=True)
            with open(out_dir / f"nmap_advanced_{target_host}.txt", "w", encoding="utf-8") as f:
                f.write(adv_out)
        if adv_out:
            note("Ek Nmap script taraması tamamlandı.")
            if "VULNERABLE" in adv_out or "CVE-" in adv_out:
                network_data["scripts"].append("Ek Nmap script taraması önemli sonuçlar buldu.")
            if "http-title" in script_set and "http" in adv_out.lower():
                network_data["scripts"].append("HTTP scriptleriyle web katmanı hakkında ek bilgi toplandı.")

    return network_data


def run_network_module():
    while True:
        section("🌐 Network Operations")
        opts = {
            "1": "Nmap Port Tarama",
            "2": "🔎 Ping Sweep / Ağ Keşfi",
            "3": "🌐 DNS & Whois Bilgi Çekme",
            "4": "⚡ TCP/UDP Flood Saldırısı",
            "5": "🌍 HTTP Stres Testi",
            "0": "Ana Menüye Dön"
        }
        for k, v in opts.items():
            print(f"  {C.YELLOW}[{k}]{C.RESET} {v}")
            
        ch = ask("Seçim: ")
        if ch == "0":
            break
        elif ch == "1":
            nmap_menu()
        elif ch == "2":
            ping_sweep_menu()
        elif ch == "3":
            dns_recon_menu()
        elif ch == "4":
            hping_menu()
        elif ch == "5":
            http_stress_menu()

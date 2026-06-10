#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import os
import io

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# To ensure the package imports work correctly if run directly
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from core.ui import banner, ask, C, err
from core.logger import case_management_menu
from core.config import Config

from modules.crypto import run_crypto_module
from modules.network import run_network_module
from modules.pwn import run_pwn_module
from modules.osint import run_osint_module
from modules.web_auto import run_web_auto
from modules.payloads import run_payload_module
from modules.attacks import run_attacks_module
from modules.network_attacks import run_network_attacks_module
from modules.ssl_analyzer import run_ssl_analyzer_module
from modules.dns_analyzer import run_dns_analyzer_module
from modules.api_fuzzing import run_api_fuzzing_module
from modules.webhook_server import run_webhook_server_module

def main_menu():
    while True:
        # Clear screen
        os.system('cls' if os.name == 'nt' else 'clear')
        banner(active_case=Config.ACTIVE_CASE)
        
        opts = {
            "J": "🤖 JARVIS MODU (Otonom Zeka Çekirdeği)",
            "1": "📂 Olay Yönetimi (Case Management)",
            "2": "🔄 Kriptografi & Şifre Kırma",
            "3": "🌐 Ağ Analizi & Nmap",
            "4": "🕸️ Web Zafiyet Testi",
            "5": "💥 Reverse Engineering & Pwn",
            "6": "👁️ OSINT & İstihbarat (Shodan/WiGLE)",
            "7": "💣 Payload Üretici (RevShell/XSS/SQLi/MSFVenom)",
            "8": "⚔️ Saldırı Modülleri (SMB/DoS/MitM/Evil Twin)",
            "9": "🌐 Ağ Saldırıları (ARP/DNS/IP Spoofing)",
            
            "A": "🔐 SSL/TLS Sertifika Analiz",
            "B": "🔍 DNS Keşfi & Zone Transfer",
            "C": "🐝 API Fuzzing & Zafiyet Testi",
            "D": "📊 Rapor & Veritabanı Yönetimi",
            "E": "🪝 Webhook/Callback Server",
            "0": "Çıkış"
        }
        
        for k, v in opts.items():
            if k == "J":
                print(f"  {C.MAGENTA}{C.BOLD}[{k:>2}]{C.RESET} {C.MAGENTA}{C.BOLD}{v}{C.RESET}")
            else:
                print(f"  {C.YELLOW}[{k:>2}]{C.RESET} {v}")
            
        ch = ask("Seçim: ").upper()
        
        if ch == "0":
            print(f"\n{C.GREEN}  Görüşmek üzere, iyi avlar!{C.RESET}")
            sys.exit(0)
        elif ch == "J":
            from modules.jarvis_smart import SmartJarvis
            jarvis = SmartJarvis(silent_mode=False)
            target = ask("Efendim, hedefi giriniz (IP, Domain veya Kullanıcı Adı): ")
            if target:
                jarvis.execute_smart_flow(target)
        elif ch == "1":
            case_management_menu()
        elif ch == "2":
            run_crypto_module()
        elif ch == "3":
            run_network_module()
        elif ch == "4":
            run_web_auto()
        elif ch == "5":
            run_pwn_module()
        elif ch == "6":
            run_osint_module()
        elif ch == "7":
            run_payload_module()
        elif ch == "8":
            run_attacks_module()
        elif ch == "9":
            run_network_attacks_module()
        elif ch == "A":
            run_ssl_analyzer_module()
        elif ch == "B":
            run_dns_analyzer_module()
        elif ch == "C":
            run_api_fuzzing_module()
        elif ch == "D":
            from core.reporting import reporting_menu
            reporting_menu()
        elif ch == "E":
            run_webhook_server_module()
        else:
            err("Geçersiz seçim.")

if __name__ == "__main__":
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    try:
        main_menu()
    except KeyboardInterrupt:
        print(f"\n{C.RED}  Zorla durduruldu.{C.RESET}")
        sys.exit(1)

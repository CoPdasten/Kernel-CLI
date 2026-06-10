import os
import time
import json
import csv
from pathlib import Path
from .config import Config
from .ui import ok, warn, info, ask, section, hdr, C
from .reporter import send_report_email, check_hibp_email, spiderfoot_scan, export_report_html

def log_to_case(msg):
    if not Config.ACTIVE_CASE or not Config.CASE_LOG_FILE: 
        return
    try:
        with open(Config.CASE_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"\n### [{time.strftime('%H:%M:%S')}]\n{msg}\n" + "─"*40 + "\n")
    except Exception as e:
        warn(f"Log yazılamadı: {e}")

def add_finding(finding):
    Config.SUMMARY_REPORT.append(finding)
    log_to_case(f"BULGU: {finding}")


def export_report_json(path=None):
    if not Config.ACTIVE_CASE:
        warn("Aktif bir olay yok. Önce olay başlatın.")
        return None
    case_dir = Config.CASES_DIR / Config.ACTIVE_CASE
    path = path or (case_dir / f"report_{int(time.time())}.json")
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump([{"index": i+1, "finding": r} for i, r in enumerate(Config.SUMMARY_REPORT)], f, ensure_ascii=False, indent=2)
        ok(f"JSON rapor kaydedildi: {path}")
        return path
    except Exception as e:
        warn(f"JSON rapor yazılamadı: {e}")
        return None


def export_report_csv(path=None):
    if not Config.ACTIVE_CASE:
        warn("Aktif bir olay yok. Önce olay başlatın.")
        return None
    case_dir = Config.CASES_DIR / Config.ACTIVE_CASE
    path = path or (case_dir / f"report_{int(time.time())}.csv")
    try:
        with open(path, "w", newline='', encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["index", "finding"])
            for i, r in enumerate(Config.SUMMARY_REPORT):
                writer.writerow([i+1, r])
        ok(f"CSV rapor kaydedildi: {path}")
        return path
    except Exception as e:
        warn(f"CSV rapor yazılamadı: {e}")
        return None

def export_report_html_file(path=None):
    if not Config.ACTIVE_CASE:
        warn("Aktif bir olay yok. Önce olay başlatın.")
        return None
    case_dir = Config.CASES_DIR / Config.ACTIVE_CASE
    path = path or (case_dir / f"report_{int(time.time())}.html")
    try:
        html_str = export_report_html(Config.ACTIVE_CASE, Config.SUMMARY_REPORT)
        with open(path, "w", encoding="utf-8") as f:
            f.write(html_str)
        ok(f"HTML rapor kaydedildi: {path}")
        return path
    except Exception as e:
        warn(f"HTML rapor yazılamadı: {e}")
        return None

def case_management_menu():
    section("📂 OLAY YÖNETİMİ (CASE MANAGEMENT)")
    if Config.ACTIVE_CASE:
        ok(f"Aktif Olay: {C.BOLD}{C.GREEN}{Config.ACTIVE_CASE}{C.RESET}")
        print(f"  {C.DIM}Bulgu Sayısı: {len(Config.SUMMARY_REPORT)}{C.RESET}")
    
    opts = {
        "1":"Yeni Olay Başlat",
        "2":"Olay Seç/Değiştir",
        "3":"Olayı Kapat",
        "4":"Bulgu Panosunu Görüntüle",
        "5":"Raporu JSON Olarak Dışa Aktar",
        "6":"Raporu CSV Olarak Dışa Aktar",
        "7":"Raporu HTML Olarak Dışa Aktar",
        "8":"Bulgu Panosunu Temizle",
        "9":"Raporu E-posta ile Gönder",
        "10":"HaveIBeenPwned E-posta Kontrolü",
        "11":"SpiderFoot Tarama (CLI)",
        "0":"← Geri"
    }
    for k,v in opts.items(): print(f"  {C.YELLOW}[{k}]{C.RESET} {v}")
    ch = ask("Seçim: ")

    if ch == "1":
        name = ask("Olay Adı (örn: Target_01): ").replace(" ","_")
        if not name: return
        Config.ACTIVE_CASE = name
        case_dir = Config.CASES_DIR / name
        os.makedirs(case_dir, exist_ok=True)
        Config.CASE_LOG_FILE = case_dir / "op_log.md"
        with open(Config.CASE_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"# Kernel-CLI Operasyon Kaydı: {name}\nBaşlangıç: {time.ctime()}\n" + "="*40 + "\n")
        ok(f"Olay başlatıldı: {name}")
    elif ch == "2":
        cases = [d for d in os.listdir(Config.CASES_DIR) if os.path.isdir(Config.CASES_DIR / d)]
        if not cases:
            warn("Henüz kayıtlı olay yok.")
            return
        for i, c in enumerate(cases): print(f"  [{i}] {c}")
        idx = ask("Seçim index: ")
        if idx.isdigit() and 0 <= int(idx) < len(cases):
            Config.ACTIVE_CASE = cases[int(idx)]
            Config.CASE_LOG_FILE = Config.CASES_DIR / Config.ACTIVE_CASE / "op_log.md"
            ok(f"Aktif olay: {Config.ACTIVE_CASE}")
    elif ch == "3":
        Config.ACTIVE_CASE = None
        Config.CASE_LOG_FILE = None
        ok("Olay kapatıldı.")
    elif ch == "4":
        hdr("BULGU PANOSU")
        if not Config.SUMMARY_REPORT:
            info("Henüz bulgu kaydedilmedi.")
        for i, r in enumerate(Config.SUMMARY_REPORT):
            print(f"  {C.CYAN}[{i+1}]{C.RESET} {r}")
    elif ch == "5":
        if not Config.ACTIVE_CASE:
            warn("Önce bir olay başlatın veya seçin.")
        else:
            export_report_json()
    elif ch == "6":
        if not Config.ACTIVE_CASE:
            warn("Önce bir olay başlatın veya seçin.")
        else:
            export_report_csv()
    elif ch == "7":
        if not Config.ACTIVE_CASE:
            warn("Önce bir olay başlatın veya seçin.")
        else:
            export_report_html_file()
    elif ch == "8":
        confirm = ask("Bulgu panosunu tamamen temizlemek istediğinize emin misiniz? (e/H) ")
        if confirm.lower() == "e":
            Config.SUMMARY_REPORT.clear()
            ok("Bulgu panosu temizlendi.")
    elif ch == "9":
        # Send report via email
        if not Config.SUMMARY_REPORT:
            warn("Bulgu yok: önce tarama yapın veya bulgu ekleyin.")
        else:
            to = ask(f"Alıcı e-posta (boş=Config.REPORT_TO={Config.REPORT_TO}): ") or Config.REPORT_TO
            if not to:
                warn("Alıcı belirtilmedi.")
            else:
                choice = ask("Hangi format eklensin? (1) JSON (2) CSV (3) HTML (4) Hepsi [1/2/3/4]: ") or "1"
                paths = []
                if choice in ("1", "4"):
                    p = export_report_json()
                    if p: paths.append(str(p))
                if choice in ("2", "4"):
                    p2 = export_report_csv()
                    if p2: paths.append(str(p2))
                if choice in ("3", "4"):
                    p3 = export_report_html_file()
                    if p3: paths.append(str(p3))
                subj = ask("E-posta konu (opsiyonel): ") or f"Kernel-CLI Report - {Config.ACTIVE_CASE}"
                send_report_email(to_addrs=[a.strip() for a in to.split(',')], subject=subj, body="Kernel-CLI raporu ektedir.", attachments=paths)
    elif ch == "10":
        # HIBP check
        email = ask("Kontrol edilecek e-posta (boş=bulunan e-postalardan ilk): ")
        if not email:
            # try extract from findings
            import re
            emails = []
            for item in Config.SUMMARY_REPORT:
                emails.extend(re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', item))
            email = emails[0] if emails else None
        if not email:
            warn("Hiç e-posta bulunamadı. Manuel olarak girin.")
        else:
            res = check_hibp_email(email)
            if res is None:
                warn("HIBP sorgusu başarısız oldu veya API anahtarı eksik.")
            elif res == []:
                ok("Breach bulunamadı.")
            else:
                for b in res:
                    add_finding(f"HIBP Breach: {email} -> {b.get('Title')} ({b.get('BreachDate')})")
    elif ch == "11":
        target = ask("SpiderFoot target (domain or IP): ")
        if target:
            spiderfoot_scan(target)

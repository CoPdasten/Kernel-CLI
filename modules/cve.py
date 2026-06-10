from core.http_client import post, get
from core.ui import C, ok, warn, err, info, section, hdr
from core.logger import add_finding

def scan_cve_for_versions(version_list, jarvis):
    """Bulunan servis versiyonları için Vulners veya NVD üzerinden CVE tarar."""
    jarvis.think("Toplanan versiyon bilgileri için zafiyet veritabanları sorgulanıyor")
    
    if not version_list:
        jarvis.speak("CVE taraması için elimde hiç versiyon bilgisi yok.")
        return
        
    jarvis.speak(f"Toplam {len(version_list)} servis için CVE taraması başlatıyorum.")
    
    critical_count = 0
    high_count = 0
    
    for service in version_list:
        # service örneğin: "Apache 2.4.49" veya "OpenSSH 8.2p1"
        jarvis.think(f"Sorgulanıyor: {service}", 1)
        
        try:
            # 1. Vulners API - CVE araması
            url = "https://vulners.com/api/v3/search/lucene/"
            payload = {
                "query": f'"{service}" type:cve',
                "size": 5,  # Top 5 CVE
                "sort": "cvss.score"
            }
            
            r = post(url, json=payload, timeout=10, verify=False)
            if r.status_code == 200:
                data = r.json()
                if data.get("result") == "OK":
                    docs = data.get("data", {}).get("search", [])
                    if docs:
                        jarvis.report_finding("CVE", f"{service} için kritik zafiyetler bulundu!")
                        for doc in docs:
                            cve_id = doc.get("_source", {}).get("id")
                            cvss = doc.get("_source", {}).get("cvss", {}).get("score", 0.0)
                            desc = doc.get("_source", {}).get("description", "")[:100]
                            
                            # Severity sayımı
                            if cvss >= 9.0:
                                critical_count += 1
                                color = C.RED
                            elif cvss >= 7.0:
                                high_count += 1
                                color = C.YELLOW
                            else:
                                color = C.CYAN
                            
                            print(f"    {color}[CVSS {cvss}] {cve_id}{C.RESET} - {desc}")
                            add_finding(f"CVE Bulundu [{service}]: {cve_id} (CVSS: {cvss})")
                    else:
                        print(f"  {C.GREEN}✓{C.RESET} {service} için bilinen kritik CVE bulunamadı.")
            else:
                warn(f"Vulners API hatası: HTTP {r.status_code}")
        
        except Exception as e:
            err(f"CVE Arama Hatası ({service}): {e}")
    
    # Özet rapor
    hdr("CVE Taraması Özeti")
    if critical_count > 0:
        warn(f"🔴 KRİTİK (CVSS 9+): {critical_count} zafiyet")
    if high_count > 0:
        warn(f"🟠 YÜKSEK (CVSS 7+): {high_count} zafiyet")
    
    return {"critical": critical_count, "high": high_count}


def query_nvd_for_cve(keyword):
    """NVD API'si üzerinden CVE arama."""
    try:
        url = "https://services.nvd.nist.gov/rest/json/cves/1.0"
        params = {"keyword": keyword}
        
        r = get(url, params=params, timeout=15, verify=False)
        if r.status_code == 200:
            data = r.json()
            return data.get("result", {}).get("CVE_Items", [])
    except Exception as e:
        err(f"NVD sorgu hatası: {e}")
    
    return []


    jarvis.speak("Tüm versiyonlar için CVE taraması tamamlandı.")

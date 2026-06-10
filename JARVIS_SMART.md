# 🧠 Akıllı JARVIS - Intelligent Autonomous Penetration Testing AI

## 🎯 Genel Bakış

**Akıllı JARVIS**, kernel-cli'nin merkezi zeka sistemidir. Bulgular, kontekst ve dinamik öğrenme üzerinde temellenen **otonom penetration testing** yapır.

---

## ✨ Temel Özellikler

### 1. **Context-Aware Decision Making** 🧠
- Her tarama sonrası konteksti kaydet
- Önceki bulguları referans al
- Adaptif soru sorma
- Hedef profil oluşturma

### 2. **Risk Scoring & Prioritization** 📊
```
Critical   → Risk +4  (Derhal müdahale)
High       → Risk +3  (1 hafta içinde)
Medium     → Risk +2  (1 ay içinde)
Low        → Risk +1  (3 ay içinde)
Info       → Risk +0  (İzleme)
```

### 3. **Adaptive Scanning Strategies** 🎯

| Strateji | Durum | Hız | Portlar |
|----------|-------|-----|---------|
| **Aggressive** | İç ağ | T5 | Tüm |
| **Balanced** | Harici | T3 | 10K+ |
| **Stealth** | CDN/WAF | T1 | 100 |

### 4. **Vulnerability Database** 🔍
- Bilinen zafiyetli versiyonlar
- Konfigürasyon hataları
- CVE mappings
- Severity skorları

### 5. **Finding Correlation** 🔗
```
Apache 2.4.49 (Zafiyet) + Port 80 Açık (Açık) 
→ Exploit Riski Yüksek
```

### 6. **Confidence Scoring** 💯
```
0.95 = Çok güvenli (CVE referanslı)
0.85 = Güvenli (Tekrarlanmış)
0.70 = Orta düzey
0.50 = Düşük güven
```

### 7. **Pattern Recognition** 🔎
- `all_ports_filtered` - Firewalled sistem
- `old_services` - Eski yazılım versiyonları
- `many_vulnerabilities` - Kritik ortam

### 8. **Intelligent Recommendations** 💡
```
Critical Zafiyetler
  → Exploitation + Doğrulama
  
High Risk Issues
  → Derinlemesine Analiz

Henüz Port Taraması Yok
  → Ağ Keşfine Devam
```

### 9. **Remediation Planning** 🛠️
```
- Critical: Immediately
- High: Within 1 week
- Medium: Within 1 month
- Low: Within 3 months
```

### 10. **Executive Summary** 📋
- Yönetici özeti
- Risk seviyesi
- Bulgu dağılımı
- Tavsiyeler

---

## 📂 Dosya Yapısı

```
modules/
├── jarvis_smart.py       # Ana SmartJarvis sınıfı
├── jarvis_engine.py      # İkinci seviye zeka motoru
│   ├── ContextManager    # Kontekst yönetimi
│   ├── VulnerabilityDB   # Zafiyet veritabanı
│   ├── FindingAnalyzer   # Bulgu analiz
│   ├── ConfidenceScorer  # Güven puanı
│   ├── AdaptiveEngine    # Dinamik strateji
│   └── ReportCustomizer  # Rapor özelleştirme
└── jarvis.py            # Eski Jarvis (compatible)
```

---

## 🚀 Kullanım

### Ana Menüden

```
Seçim: J
→ Efendim, hedefi giriniz: example.com
```

### Programatik Olarak

```python
from modules.jarvis_smart import SmartJarvis

jarvis = SmartJarvis(silent_mode=False, target="example.com")
jarvis.execute_smart_flow("example.com")
```

---

## 🧩 Akıllı Akış Örnekleri

### Senaryo 1: Harici Hedef Taraması

```
1. OSINT Analiz
   ↓ (Hedef profili oluşturuldı)
2. Port Taraması (Balanced)
   ↓ (22, 80, 443, 3306 açık bulundu)
3. CVE Taraması
   ↓ (Apache 2.4.49 zafiyet bulundu → Critical)
4. Dinamik Karar: "Exploitation"
   ↓ (JARVIS: "Kritik zafiyet var, sömürü öneriyor")
5. Web Analiz
   ↓ (XSS parametresi tespit edildi)
6. Final Report
   → Risk: KRITIK (4 High, 2 Critical)
```

### Senaryo 2: İç Ağ Pentest'i

```
1. OSINT Atlandı
2. Port Taraması (Aggressive - T5)
   ↓ (8080 portlarında servisler)
3. Servis Enumerasyon
4. Web Katmanı Analiz
5. Network Segmentation Test
6. Privilege Escalation Suggestions
```

### Senaryo 3: CDN/WAF Arkasında

```
1. OSINT Analiz
   ↓ (CDN tespit)
2. Port Taraması (Stealth - T1)
   ↓ (Sadece 100 port, yavaş)
3. Fingerprinting
4. Alternative Entry Points
5. API Fuzzing
6. Stealth Report
```

---

## 🎯 Confidence Puanlaması

```
def score_finding(finding, context):
    score = 0.5  # Temel
    
    if finding.severity == "Critical":
        score += 0.3
    
    if finding in previous_findings:
        score += 0.15  # Tekrarlanmış
    
    if "CVE" in finding:
        score += 0.15  # Doğrulanmış
    
    return min(1.0, score)
```

**Sonuç:** 0.95 = ✓ Çok güvenli!

---

## 🔬 Vulnerability Database Örneği

```python
VULNERABLE_VERSIONS = {
    "Apache": {
        "2.4.0-2.4.48": {
            "cve": ["CVE-2021-26690"],
            "severity": "High"
        },
        "2.4.49": {
            "cve": ["CVE-2021-41773"],
            "severity": "Critical"
        }
    }
}
```

---

## 📊 Report Customization

### Executive Summary
```
Total Findings: 12
Critical Issues: 2
High Risk Issues: 4
Overall Risk Score: 45

⚠️  IMMEDIATE ACTION REQUIRED
🔴 Multiple high-risk vulnerabilities detected
```

### Remediation Plan
```
Critical: 2 issue(s) - Immediately
High: 4 issue(s) - Within 1 week
Medium: 6 issue(s) - Within 1 month
Low: 0 issue(s) - Within 3 months
```

---

## 🔧 Configuration

### Config File (.env)
```
JARVIS_LEARNING=true          # Öğrenme sistemi etkin
JARVIS_AUTO_ADAPT=true        # Otomatik uyarlama
JARVIS_CONFIDENCE_THRESHOLD=0.75
JARVIS_MAX_SCAN_TIME=3600     # Max 1 saat
```

---

## 📈 Gelişmiş Özellikler

### 1. **Pattern Recognition**
```
OSINT → Port Scan → Web Scan
↓         ↓           ↓
Domain  Services   Technologies
│         │           │
└─────────┴───────────┘
      ↓
  Pattern: "Old Stack"
  (2015 Apache + 2010 PHP)
  → HIGH RISK
```

### 2. **Correlation Engine**
```
Finding A: Web Server Zafiyet
Finding B: Web Portu Açık
Finding C: LFI Parametresi

Correlation: A + B + C = RCE Riski KRITIK
```

### 3. **Adaptive Timing**
```
T1 (Stealth):  80ms   bekleme
T3 (Balanced): 20ms   bekleme
T5 (Aggressive): 5ms  bekleme
```

### 4. **Context Persistence**
```
Tarama 1:
- Kontekst kaydedildi: context_example.com.json

Tarama 2:
- Önceki kontekst yüklendi
- 6 önceki bulgu ile karşılaştırıldı
- Yeni bulguların 85% guvenilirliği tespit edildi
```

---

## 🎓 Stratejik Karar Sistemi

```python
def decide_next_action():
    if critical_vulns > 0:
        return "exploitation"
    elif high_vulns > 2:
        return "deep_analysis"
    elif not ports_scanned:
        return "network_scan"
    elif not web_analyzed:
        return "web_analysis"
    else:
        return "continue_scan"
```

---

## 📋 Örnek Output

```
🤖 AKILLI JARVIS - OTONOM TARAMA
================================

[JARVIS] Merhaba efendim. example.com hedefini akıllı bir şekilde analiz edeceğim.

[JARVIS] OSINT ile başlayalım (hedef profili oluşturmak için)? (Çok güvenli)
└─➤ (E/h) - Varsayılan: E: E

[JARVIS Düşünüyor] ....

[JARVIS TESPİT] [Info] Domain: example.com
[JARVIS TESPİT] [Medium] Nameserver: ns1.example.com (✓ Güvenli tespit: 92% emin)
[JARVIS TESPİT] [High] CVE-2021-41773: Apache 2.4.49 zafiyet (✓ Güvenli tespit: 98% emin)

[JARVIS Düşünüyor] ...

KRİTİK: Sömürü ve doğrulamaya geçmeliyiz.

📊 JARVIS TARAMA RAPORU
=======================

EXECUTIVE SUMMARY
=================
Total Findings: 8
Critical Issues: 1
High Risk Issues: 3
Overall Risk Score: 24

🔴 Risk Seviyesi: YÜKSEK

📋 Düzeltme Planı:
  - Critical: 1 issue(s) - Immediately
  - High: 3 issue(s) - Within 1 week
```

---

## 🛡️ Güvenlik Notları

1. **Context Manager** - `.json` dosyaları şifreli tutun
2. **Vulnerability DB** - Düzenli güncelleyin
3. **Confidence Scores** - Her zaman doğrulayın
4. **Report Customization** - Hassas bilgileri redact edin

---

## 🚀 İleri Seviye İpuçları

### Özel Strateji Tanımla
```python
jarvis.scanning_strategy = "aggressive"
jarvis.context["custom_ports"] = [8000, 8080, 9000]
```

### Learning Disable
```python
jarvis.context_manager = None  # Context depolamayı devre dışı bırak
```

### Confidence Threshold
```python
min_confidence = 0.85
for finding in findings:
    if score_finding(finding) >= min_confidence:
        process(finding)
```

---

**SmartJarvis = Akıllı + Hızlı + Güvenilir Pentesting! 🚀**

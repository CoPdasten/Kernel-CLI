# Kernel-CLI

Kernel-CLI, Python ile yazılmış modüler bir pentesting çerçevesidir. Ağ keşfi, web zafiyet testi, CVE taraması, SSL/DNS analizi ve akıllı Jarvis otonom saldırı akışı gibi gelişmiş özellikleri tek bir konsol uygulamasında bir araya getirir.

## Özellikler

- **Akıllı Jarvis Modu**: Konteks bazlı kararlar, risk skoru, adaptif tarama ve otomasyon.
- **Case Yönetimi**: Tespitleri, raporları ve tarama geçmişini organize eder.
- **Ağ Analizi**: Nmap benzeri tarama, servis keşfi, port analizi.
- **Web Zafiyet Testi**: Web uygulaması taramaları, form keşfi, XSS/SQLi analizleri.
- **OSINT**: Hedef profili çıkartma ve istihbarat toplama.
- **Payload Üretici**: Reverse shell, XSS ve SQL enjeksiyon yükleri.
- **Saldırı Modülleri**: SMB, DoS, MitM, IP/DNS spoofing gibi saldırı senaryoları.
- **SSL/TLS Analiz**: Sertifika zayıflıkları, protokol ve şifreleme kontrolü.
- **DNS Keşfi**: Subdomain bulma, zone transfer testi, SPF/DKIM/DMARC doğrulama.
- **API Fuzzing**: API endpoint keşfi, parametre fuzzing ve kötü amaçlı giriş denemeleri.
- **Webhook/Callback Server**: Ters bağlantı, callback yakalama ve canlı olay takibi.
- **Raporlama**: HTML, PDF ve JSON çıktıları; SQLite tabanlı bulgu kaydı.

## Gereksinimler

- Python 3.11+
- Linux/Unix tabanlı sistem önerilir

### Python paketleri

`requirements.txt` dosyasında listelenmiştir. Başlıca paketler:

- requests
- beautifulsoup4
- lxml
- dnspython
- pyOpenSSL
- reportlab
- PySocks

## Kurulum

```bash
cd /home/copdasten/Documents/kernel-cli
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Çalıştırma

```bash
python3 main.py
```

## Ana Menü Seçenekleri

- `J` - Jarvis Modu (akıllı, otonom tarama)
- `1` - Case Yönetimi
- `2` - Kriptografi & Şifre Kırma
- `3` - Ağ Analizi & Nmap
- `4` - Web Zafiyet Testi
- `5` - Reverse Engineering & Pwn
- `6` - OSINT & İstihbarat
- `7` - Payload Üretici
- `8` - Saldırı Modülleri
- `9` - Ağ Saldırıları
- `A` - SSL/TLS Analiz
- `B` - DNS Keşfi & Zone Transfer
- `C` - API Fuzzing
- `D` - Rapor & Veritabanı Yönetimi
- `E` - Webhook/Callback Server

## Akıllı Jarvis (SmartJarvis)

`J` seçeneği, hedefe göre adaptif bir tarama izler:

- OSINT ile hedef profili oluşturur
- Dynamic port taraması yapar
- Bulunan servislerin CVE taramasını gerçekleştirir
- Risk seviyesine göre sonraki adımı seçer
- Sonuçları raporlar ve konteksti kaydeder

## Raporlama

- HTML rapor
- PDF rapor
- JSON rapor
- SQLite tabanlı bulgu arşivi

## Dosya Yapısı

- `main.py` - Ana CLI menüsü
- `core/` - Konfigürasyon, kullanıcı arayüzü, loglama ve raporlama
- `modules/` - Pentest fonksiyonları ve modüller
- `cases/` - Çıktılar, raporlar ve tarama kayıtları

## Tavsiyeler

- `requirements.txt` dosyasındaki paketleri güncel tutun.
- Jarvis ile otomatik akışı test ederken hedefinize uygun sorgu seviyesini seçin.
- Konteks kaydı için `cases/default/context_*.json` dosyalarını inceleyin.

## Lisans

Bu proje açık kaynaklıdır ve kendi kullanım koşullarınıza göre uyarlanabilir.

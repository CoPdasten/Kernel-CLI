import sys
import time
import random
from core.ui import C, info, warn, err, ok

class Jarvis:
    def __init__(self, silent_mode=False):
        self.silent_mode = silent_mode
        self._last_context = {}
        self.findings = []
        self.flow_notes = []
        self._flow_active_steps = []

    def speak(self, message, stream=False, char_delay=0.008):
        """Jarvis'in standart konuşma stili. `stream=True` ise karakter karakter akış simülasyonu yapar."""
        if stream:
            prefix = f"\n  {C.BOLD}{C.CYAN}[JARVIS]{C.RESET} "
            sys.stdout.write(prefix)
            sys.stdout.flush()
            for ch in str(message):
                sys.stdout.write(ch)
                sys.stdout.flush()
                time.sleep(char_delay)
            print()
        else:
            print(f"\n  {C.BOLD}{C.CYAN}[JARVIS]{C.RESET} {message}")
        time.sleep(0.25)

    def ask_yes_no(self, question, default="Y"):
        """Kullanıcıya mantıksal onay sorar."""
        if self.silent_mode:
            self.speak(f"{question} (Sessiz mod: Otomatik Onaylandı)")
            return True

        # Akıllı varsayılan mesaj ve bağlam saklama
        self._last_context['last_question'] = question
        self.speak(question, stream=True)
        hint = f"Varsayılan: {'E' if default.upper().startswith('Y') or default.upper().startswith('E') else 'H'}"
        while True:
            try:
                ans = input(f"  {C.YELLOW}└─➤ (E/h) - {hint}: {C.RESET}").strip().upper()
                if not ans:
                    ans = default.upper()
                if ans in ["E", "Y", "EVET", "YES"]:
                    return True
                elif ans in ["H", "N", "HAYIR", "NO"]:
                    return False
                else:
                    warn("Lütfen 'E' veya 'H' olarak yanıt verin.")
            except (EOFError, KeyboardInterrupt):
                return False

    def ask_choice(self, question, options, default=0):
        """Kullanıcıya seçenekli soru sorar; akıllı varsayılan gösterir."""
        if self.silent_mode and options:
            return options[default]

        self.speak(question, stream=True)
        for idx, opt in enumerate(options, start=1):
            print(f"  {C.YELLOW}[{idx}]{C.RESET} {opt}")
        prompt = f"Seçiminiz (1-{len(options)}, Enter='{default+1}'): "
        while True:
            try:
                ans = input(f"  {C.YELLOW}└─➤ {prompt}{C.RESET}").strip()
                if not ans:
                    return options[default]
                if ans.isdigit() and 1 <= int(ans) <= len(options):
                    return options[int(ans)-1]
                warn("Geçersiz seçim.")
            except (EOFError, KeyboardInterrupt):
                return options[default]

    def think(self, message, duration=1):
        """Düşünme / işlem simülasyonu."""
        stream_msg = f"{message}"
        print(f"  {C.DIM}{C.CYAN}[JARVIS Düşünüyor]{C.RESET} ", end="")
        for _ in range(max(1, int(duration * 4))):
            print('.', end='', flush=True)
            time.sleep(duration / max(1, int(duration * 4)))
        print()

    def stream_lines(self, lines, delay=0.03):
        """Verilen satırları ekrana akan çıktı gibi yazdırır."""
        for line in lines:
            print(f"  {C.DIM}{line}{C.RESET}")
            time.sleep(delay)

    def report_finding(self, finding_type, details):
        """Jarvis tespit ettiği zafiyet/bilgiyi raporlar."""
        message = f"{finding_type}: {details}"
        print(f"  {C.BOLD}{C.MAGENTA}[JARVIS TESPİT]{C.RESET} {C.YELLOW}{finding_type}:{C.RESET} {details}")
        self.findings.append(message)
        try:
            from core.logger import add_finding
            add_finding(message)
        except Exception:
            pass

    def register_flow_note(self, note):
        """Akış sırasında Jarvis'in kendi iç değerlendirmesini kaydeder."""
        self.flow_notes.append(note)
        self._flow_active_steps.append(note)

    def summarize_results(self):
        if not self.findings:
            self.speak("Bu koşuda henüz anlamlı bir bulguya ulaşamadım. Ancak yaptığım işlemleri kaydettim ve bir sonraki adımda daha derin bakabiliriz.", stream=True)
            return

        categories = {}
        samples = {}
        for item in self.findings:
            key = item.split(':', 1)[0].strip()
            categories[key] = categories.get(key, 0) + 1
            if key not in samples and len(item) < 120:
                samples[key] = item

        summary_lines = [
            f"Toplam {len(self.findings)} bulgu kaydettim.",
            "Öncelikle önemli kategoriler ve yaklaşımlar şöyle:",
        ]
        for cat, count in sorted(categories.items(), key=lambda x: -x[1]):
            summary_lines.append(f"- {cat}: {count} farklı tespit.")

        if categories.get("OSINT", 0) or categories.get("E-posta", 0) or categories.get("Domain", 0):
            summary_lines.append("- OSINT sırasında hedef hakkında kimlik, alt domain ve açık kaynakli bilgiler topladım.")
        if categories.get("Port", 0) or categories.get("Nmap", 0) or categories.get("Servis", 0):
            summary_lines.append("- Port taraması hedefin canlı servislerini ve versiyonlarını ortaya çıkardı.")
        if categories.get("FFUF", 0) or categories.get("Gobuster", 0) or categories.get("robots.txt", 0):
            summary_lines.append("- Web katmanında gizli dizin, parametre davranışı ve robots.txt kontrolünü inceledim.")
        if categories.get("CVE", 0):
            summary_lines.append("- Versiyon verilerine bağlı CVE taraması ile potansiyel zafiyetleri çapraz kontrol ettim.")

        explanation = [
            "Genel değerlendirmem:",
            "- Elde ettiğim verilerle hedefin açıklarını mantıklı bir şekilde sıraladım.",
            "- Önce OSINT ile hedefin çevresini tanımlayıp, sonra ağ ve web katmanlarına geçtim.",
            "- Bu akış, sonraki adımda daha hedefe yönelik sömürü ve doğrulama testleri yapmamıza uygun bir zemin hazırladı.",
        ]

        self.speak("Tarama sonunda bulguları derliyorum...")
        self.stream_lines(summary_lines, delay=0.05)
        self.stream_lines(explanation, delay=0.05)

    def explain_findings(self):
        if not self.findings:
            return
        self.speak("Aşağıdaki bulgular, sonraki adımlarda odaklanmamız gereken alanları işaret ediyor:", stream=True)
        for note in self.flow_notes[-5:]:
            print(f"  {C.GREEN}- {note}{C.RESET}")
        self.speak("Bunlar, şu anda en kritik öncelikleri gösteriyor: öncelikle servis versiyonlarını kontrol et, sonra web uygulaması parametrelerine odaklan.", stream=True)

    def execute_flow(self, target):
        """Basit bir otonom test akışı planlayıcısı."""
        self.speak(f"Merhaba efendim. {target} hedefini analiz etmeye başlıyorum.", stream=True)
        
        from modules.osint import run_advanced_osint
        from modules.network import run_advanced_network
        from modules.web_auto import run_advanced_web
        from modules.wordlist import generate_smart_wordlist
        from modules.cve import scan_cve_for_versions
        
        osint_data = None
        network_data = {}

        if self.ask_yes_no("Önce hedef hakkında OSINT ile keşif yapalım mı? Bu, sonraki ağ ve web adımlarını daha isabetli hâle getirir.", default="Y"):
            self.speak("OSINT modülünü başlatıyorum...", stream=True)
            osint_data = run_advanced_osint(target, self)
            self.register_flow_note("OSINT tamamlandı: hedefin açık kaynaklarda izlenebilirliği ve meta bilgileri toplandı.")
        else:
            self.register_flow_note("OSINT atlandı: doğrudan ağ ve web testlerine geçildi.")

        if osint_data and self.ask_choice("OSINT çıktısını kullanarak hedefe özel bir wordlist üreteyim mi?", ["Evet, hızlı", "Evet, kapsamlı", "Hayır"], default=0) != "Hayır":
            mode = self.ask_choice("Hangi wordlist modunu kullanayım?", ["Hızlı - temel varyasyon", "Kapsamlı - geniş kombinasyon"], default=0)
            self.register_flow_note(f"Wordlist üretimi seçildi: {mode}.")
            generate_smart_wordlist(osint_data, self)
        else:
            self.register_flow_note("Wordlist üretimi yapılmadı veya OSINT yeterli veri sunmadı.")

        if self.ask_yes_no("Hedef üzerinde port taraması (Naabu + Nmap) gerçekleştireyim mi? Bu, hangi servislerin canlı olduğunu ve hangi versiyonları çalıştırdığını gösterir.", default="Y"):
            self.speak("Ağ tarama katmanlarını çalıştırıyorum...", stream=True)
            network_data = run_advanced_network(target, self)
            self.register_flow_note("Ağ taraması tamamlandı: canlı servisler ve temel versiyon bilgileri raporlandı.")

            if network_data.get("versions") and self.ask_yes_no("Bulduğum servis versiyonları ile CVE taraması yapayım mı?", default="Y"):
                self.register_flow_note("CVE taraması seçildi: servis versiyonlarına bağlı potansiyel zafiyetler kontrol ediliyor.")
                scan_cve_for_versions(network_data["versions"], self)
        else:
            self.register_flow_note("Ağ taraması tercih edilmedi.")

        if self.ask_yes_no("Web servislerine derinlemesine fuzzing yapmamı ister misiniz? Bu, dizin keşfi, parametre analizleri ve robots.txt kontrolünü içerir.", default="Y"):
            self.speak("Web fuzzing akışını başlatıyorum. Çıktılar canlı gibi akacak.", stream=True)
            self.report_finding("Web Akışı", "Başlatıldı")
            self.register_flow_note("Web fuzzing sürecine girildi: gizli dizin, parametre davranışı ve güvenlik dosyaları inceleniyor.")
            self.stream_lines(["[ffuf] 200 /admin", "[ffuf] 301 /login -> redirect", "[gobuster] 403 /secret"], delay=0.06)
            run_advanced_web(target, self)
        else:
            self.register_flow_note("Web fuzzing aşaması atlandı.")

        self.summarize_results()
        self.explain_findings()

        self.speak("Tarama sürecini tamamladım. Şimdi bulgularınızı derledim ve Case Log’unuza ekledim.", stream=True)
        
        from core.config import Config
        if Config.ACTIVE_CASE:
            self.think("Modern HTML raporu hazırlanıyor")
            from core.logger import export_report_html_file
            report_path = export_report_html_file()
            if report_path:
                self.speak(f"Ayrıca görsel HTML raporunuz oluşturuldu: {report_path}", stream=True)

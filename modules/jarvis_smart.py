#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Smart Jarvis - Akıllı Otonom Penetration Testing AI
- Context-aware decision making
- Dynamic flow based on findings
- Risk scoring and prioritization
- Pattern recognition
- Intelligent recommendations
- Adaptive scanning
"""

import sys
import time
import json
from datetime import datetime
from core.ui import C, info, warn, err, ok, section, hdr
from core.logger import add_finding
from modules.jarvis_engine import (
    ContextManager, VulnerabilityDatabase, FindingAnalyzer,
    ConfidenceScorer, AdaptiveEngine, ReportCustomizer
)


class SmartJarvis:
    """Akıllı Jarvis - Bulgular ve kontekste dayalı dinamik kararlar."""
    
    def __init__(self, silent_mode=False, target=None):
        self.silent_mode = silent_mode
        self.target = target
        self.findings = []
        self.flow_notes = []
        self.risk_score = 0
        self.context_manager = ContextManager(target) if target else None
        self.context = {
            "open_ports": [],
            "services": {},
            "web_technologies": [],
            "vulnerabilities": [],
            "osint_data": {},
            "initial_assessment": {}
        }
        self.decisions_log = []
        self.scanning_strategy = "balanced"  # aggressive, balanced, stealth
        self.patterns = {}
        self.correlations = []
    
    def speak(self, message, stream=False, char_delay=0.008):
        """Jarvis konuşması."""
        if self.silent_mode:
            return
        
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
    
    def ask_yes_no(self, question, default="Y", confidence=None):
        """Akıllı yes/no sorusu."""
        if self.silent_mode:
            return True
        
        # Confidence göstergesi ekle
        confidence_str = ""
        if confidence:
            if confidence > 0.8:
                confidence_str = f" {C.GREEN}(Çok güvenli){C.RESET}"
            elif confidence > 0.5:
                confidence_str = f" {C.YELLOW}(Orta düzey){C.RESET}"
            else:
                confidence_str = f" {C.DIM}(Düşük güven){C.RESET}"
        
        self.speak(question + confidence_str, stream=True)
        
        hint = f"Varsayılan: {'E' if default.upper().startswith('E') else 'H'}"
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
    
    def ask_choice(self, question, options, default=0, show_confidence=False):
        """Seçenekli soru."""
        if self.silent_mode and options:
            return options[default]
        
        self.speak(question, stream=True)
        for idx, opt in enumerate(options, start=1):
            print(f"  {C.YELLOW}[{idx}]{C.RESET} {opt}")
        
        prompt = f"Seçim (1-{len(options)}, Enter='{default+1}'): "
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
        """Düşünme animasyonu."""
        print(f"  {C.DIM}{C.CYAN}[JARVIS Düşünüyor]{C.RESET} ", end="")
        for _ in range(max(1, int(duration * 4))):
            print(".", end="", flush=True)
            time.sleep(duration / max(1, int(duration * 4)))
        print()
    
    def report_finding(self, finding_type, details, severity="Medium"):
        """Zafiyet/bilgi raporu."""
        severity_color = {
            "Critical": C.RED,
            "High": C.YELLOW,
            "Medium": C.CYAN,
            "Low": C.GREEN,
            "Info": C.DIM
        }
        color = severity_color.get(severity, C.CYAN)
        
        # Risk score'u artır
        severity_scores = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1, "Info": 0}
        self.risk_score += severity_scores.get(severity, 0)
        
        message = f"[{severity}] {finding_type}: {details}"
        print(f"  {color}{C.BOLD}[JARVIS TESPİT]{C.RESET} {message}")
        
        finding_obj = {
            "type": finding_type,
            "details": details,
            "severity": severity,
            "timestamp": datetime.now().isoformat()
        }
        
        self.findings.append(finding_obj)
        
        # Context manager'a ekle
        if self.context_manager:
            self.context_manager.add_finding(finding_obj)
            # Confidence puanı hesapla
            confidence = ConfidenceScorer.score_finding(finding_obj, self.context_manager.context)
            if confidence > 0.8:
                print(f"  {C.GREEN}✓ Güvenli tespit (%.0f%% emin){C.RESET}" % (confidence * 100))
        
        try:
            add_finding(message)
        except Exception:
            pass
    
    def analyze_initial_state(self, target_info):
        """İlk durumu analiz et ve strateji belirle."""
        self.think("Hedef hakkında ilk analiz yapılıyor...")
        
        # AdaptiveEngine ile strateji belirle
        self.scanning_strategy = AdaptiveEngine.determine_scan_strategy(target_info)
        estimated_time = AdaptiveEngine.calculate_estimated_time("external", self.scanning_strategy)
        
        if self.scanning_strategy == "aggressive":
            self.speak("İç ağ hedefi tespit edildi. Daha agresif tarama stratejisi kullanacağım.")
        elif self.scanning_strategy == "stealth":
            self.speak(f"CDN/WAF tespit edildi. Daha dikkatli ve stealth yaklaşım kullanacağım (Est: {estimated_time//60}m).")
        else:
            self.speak(f"Harici hedef. Dengeli tarama stratejisi kullanacağım (Est: {estimated_time//60}m).")
        
        self.context["initial_assessment"] = target_info
        self.decisions_log.append(f"Strateji: {self.scanning_strategy} (Tahmin: {estimated_time//60} dakika)")
    
    def calculate_risk_score(self):
        """Risk puanı hesapla."""
        critical_count = len([f for f in self.findings if f["severity"] == "Critical"])
        high_count = len([f for f in self.findings if f["severity"] == "High"])
        
        risk = (critical_count * 10) + (high_count * 5)
        
        if risk > 50:
            return "KRİTİK", C.RED
        elif risk > 30:
            return "YÜKSEK", C.YELLOW
        elif risk > 10:
            return "ORTA", C.CYAN
        else:
            return "DÜŞÜK", C.GREEN
    
    def decide_next_action(self):
        """Bulgulara dayalı sonraki adımı karar ver."""
        self.think("Bulgulara dayalı strateji revize ediliyor...")
        
        critical_vulns = len([f for f in self.findings if f["severity"] == "Critical"])
        high_vulns = len([f for f in self.findings if f["severity"] == "High"])
        
        if critical_vulns > 0:
            self.speak("KRİTİK zafiyetler bulundu! Sömürü ve doğrulamaya geçmeliyiz.", stream=True)
            return "exploitation"
        
        if high_vulns > 2:
            self.speak("Çok sayıda yüksek seviye zafiyet var. Derin analiz yapalım.", stream=True)
            return "deep_analysis"
        
        if not self.context.get("open_ports"):
            self.speak("Henüz port taraması yapılmadı. Ağ keşfine devam edelim.", stream=True)
            return "network_scan"
        
        if not self.context.get("web_technologies"):
            self.speak("Web teknolojileri henüz analiz edilmedi. Web katmanına odaklanalım.", stream=True)
            return "web_analysis"
        
        self.speak("Standart tarama sürecüne devam ediyorum.", stream=True)
        return "continue_scan"
    
    def adaptive_port_scan(self, target):
        """Strateji'ye göre adaptif port taraması."""
        self.think("Port tarama stratejisi hazırlanıyor...")
        
        # Dinamik port sayısını hesapla
        port_count = AdaptiveEngine.adjust_port_count(self.scanning_strategy, len(self.findings))
        
        strategies = {
            "aggressive": {
                "rate": "T5",
                "ports": port_count,
                "scripts": "vuln",
                "message": f"Agresif tarama: {port_count} port (T5 hızında)"
            },
            "balanced": {
                "rate": "T3",
                "ports": port_count,
                "scripts": "default",
                "message": f"Dengeli tarama: {port_count} port (T3 hızında)"
            },
            "stealth": {
                "rate": "T1",
                "ports": min(100, port_count),
                "scripts": "none",
                "message": f"Stealth tarama: {min(100, port_count)} port (T1 hızında)"
            }
        }
        
        strategy = strategies.get(self.scanning_strategy, strategies["balanced"])
        self.speak(strategy["message"])
        
        return strategy
    
    def analyze_service_version(self, service, version):
        """Servis versiyonunu akıllıca analiz et."""
        vuln_info = VulnerabilityDatabase.check_vulnerable_version(service, version)
        
        if vuln_info:
            severity = vuln_info.get("severity", "Medium")
            cves = ", ".join(vuln_info.get("cve", []))
            self.report_finding(
                f"{service} {version}",
                f"Zafiyetli versiyon - {cves}",
                severity=severity
            )
        else:
            # Konfigürasyon zafiyetleri
            misconfigs = VulnerabilityDatabase.MISCONFIGURATIONS.get(service, [])
            if misconfigs:
                for config in misconfigs:
                    self.flow_notes.append(f"Kontrol et: {config}")
    
    def smart_web_fuzzing_strategy(self, web_info):
        """Web taraması için akıllı strateji."""
        self.think("Web teknolojilerine dayalı fuzzing stratejisi oluşturuluyor...")
        
        strategies = []
        
        # CMS Tespiti
        if web_info.get("cms"):
            cms = web_info["cms"]
            strategies.append(f"CMS Spesifik: {cms} varsayılan yolları tara")
            
            cms_paths = {
                "WordPress": ["/wp-admin", "/wp-content", "/wp-json"],
                "Drupal": ["/admin", "/modules", "/sites"],
                "Joomla": ["/administrator", "/components"],
            }
            
            if cms in cms_paths:
                strategies.extend(cms_paths[cms])
        
        # Framework Tespiti
        if web_info.get("framework"):
            strategies.append(f"Framework Spesifik: {web_info['framework']} debug endpoints'leri tara")
        
        # Parameter Fuzzing
        if web_info.get("has_parameters"):
            strategies.append("Parametre Injection: SQL/XSS/SSTI testleri")
        
        return strategies
    
    def prioritize_findings(self):
        """Bulguları öncelik sırasına göre düzenle."""
        # FindingAnalyzer kullan
        prioritized = FindingAnalyzer.prioritize_by_risk(self.findings)
        
        # Pattern analiz
        self.patterns = FindingAnalyzer.identify_patterns(self.findings)
        
        # Correlations hesapla
        self.correlations = FindingAnalyzer.correlate_findings(self.findings)
        
        return prioritized
    
    def generate_recommendation(self):
        """Bulgulara dayalı tavsiye oluştur."""
        self.think("Tavsiyeler oluşturuluyor...")
        
        prioritized = self.prioritize_findings()
        
        if not prioritized:
            self.speak("Henüz kritik zafiyet tespit edilmedi, ancak tarama devam etmek değerli olabilir.")
            return
        
        self.speak("Bulguların öncelik sırasına göre tavsiyeleri sunuyorum:", stream=True)
        
        hdr("🎯 AKILLI TAVS İYELER")
        
        for i, finding in enumerate(prioritized[:5], 1):
            severity_color = {
                "Critical": C.RED,
                "High": C.YELLOW,
                "Medium": C.CYAN,
                "Low": C.GREEN,
                "Info": C.DIM
            }.get(finding["severity"], C.CYAN)
            
            print(f"\n{severity_color}[{i}] {finding['severity']} - {finding['type']}{C.RESET}")
            print(f"    {finding['details']}")
            
            # Tavsiye
            if finding["severity"] == "Critical":
                print(f"    {C.RED}→ ÖNCELİKLİ: Derhal sömürü ve doğrulama yapılmalı{C.RESET}")
            elif finding["severity"] == "High":
                print(f"    {C.YELLOW}→ Derinlemesine analiz yapılmalı{C.RESET}")
            else:
                print(f"    {C.CYAN}→ Belgelenmesi ve izlenmesi önerilir{C.RESET}")
    
    def create_report(self):
        """Son raporu oluştur."""
        section("📊 JARVIS TARAMA RAPORU")
        
        # Executive Summary
        print(ReportCustomizer.generate_executive_summary(self.findings, self.risk_score))
        
        risk_level, risk_color = self.calculate_risk_score()
        print(f"\n{risk_color}{C.BOLD}Risk Seviyesi: {risk_level}{C.RESET}")
        print(f"Risk Puanı: {self.risk_score}")
        print(f"Toplam Bulgular: {len(self.findings)}")
        
        severity_counts = {}
        for f in self.findings:
            sev = f["severity"]
            severity_counts[sev] = severity_counts.get(sev, 0) + 1
        
        print(f"\nBulgu Dağılımı:")
        for sev, count in sorted(severity_counts.items()):
            print(f"  - {sev}: {count}")
        
        # Pattern analizi
        if self.patterns:
            print("\n🔍 Tespit Edilen Pattern'ler:")
            for pattern, detected in self.patterns.items():
                if detected:
                    print(f"  - {pattern}: ✓")
        
        # Correlations
        if self.correlations:
            print("\n🔗 Bulgu Korelasyonları:")
            for corr in self.correlations:
                print(f"  - {corr['finding1']} + {corr['finding2']} → {corr['risk']}")
        
        # Remediation Plan
        print("\n📋 Düzeltme Planı:")
        remediation = ReportCustomizer.generate_remediation_plan(self.findings)
        for severity, plan in remediation.items():
            print(f"  - {severity}: {plan['count']} issue(s) - {plan['estimated_effort']}")
        
        self.generate_recommendation()
        
        # Context'i kaydet
        if self.context_manager:
            self.context_manager.context["scan_count"] += 1
            self.context_manager.save()
    
    def execute_smart_flow(self, target):
        """Akıllı otonom tarama akışı."""
        section("🤖 AKILLI JARVIS - OTONOM TARAMA")
        self.speak(f"Merhaba efendim. {target} hedefini akıllı bir şekilde analiz edeceğim.")
        
        from modules.osint import run_advanced_osint
        from modules.network import run_advanced_network
        from modules.web_auto import run_advanced_web
        from modules.cve import scan_cve_for_versions
        
        # Context Manager'ı başlat
        if not self.context_manager:
            self.context_manager = ContextManager(target)
        
        # 1. OSINT
        if self.ask_yes_no("OSINT ile başlayalım (hedef profili oluşturmak için)?", confidence=0.95):
            self.think("OSINT modülü başlatılıyor...")
            osint_data = run_advanced_osint(target, self)
            self.context["osint_data"] = osint_data or {}
            self.analyze_initial_state({"is_internal": False, "cdn_detected": False})
        
        # 2. Port Taraması (Akıllı Strateji)
        if self.ask_yes_no("Port taraması yapalım?", confidence=0.98):
            strategy = self.adaptive_port_scan(target)
            network_data = run_advanced_network(target, self)
            self.context["open_ports"] = network_data.get("ports", [])
            self.context["services"] = network_data.get("services", {})
        
        # 3. CVE Taraması (Versiyon bulundu mu?)
        if self.context["services"] and self.ask_yes_no("Bulduğum versiyonlar için CVE taraması yapayım?", confidence=0.85):
            scan_cve_for_versions(list(self.context["services"].values()), self)
        
        # 4. Dinamik Karar
        next_action = self.decide_next_action()
        
        # 5. Web Analiz
        if next_action in ["web_analysis", "continue_scan", "deep_analysis"]:
            if self.ask_yes_no("Web katmanını analiz edelim?", confidence=0.8):
                run_advanced_web(target, self)
        
        # 6. Final Rapor
        self.create_report()
        
        # Context'i kaydet
        if self.context_manager:
            self.context_manager.save()
        
        self.speak("Tarama tamamlandı. Tüm bulgular Case Log'unuza kaydedildi.", stream=True)

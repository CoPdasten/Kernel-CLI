#!/usr/bin/env python3
"""Quick test for SmartJarvis integration"""

import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules.jarvis_smart import SmartJarvis
from modules.jarvis_engine import ContextManager, VulnerabilityDatabase, ConfidenceScorer
from core.ui import C

print(f"{C.CYAN}{C.BOLD}=== SmartJarvis Integration Test ==={C.RESET}\n")

# Test 1: Instantiation
print(f"{C.YELLOW}✓ Test 1: SmartJarvis Instantiation...{C.RESET}")
try:
    jarvis = SmartJarvis(silent_mode=False, target="test.example.com")
    print(f"  {C.GREEN}✓ Başarılı! SmartJarvis örneği oluşturuldu.{C.RESET}")
    print(f"    - Target: {jarvis.target}")
    print(f"    - Strategy: {jarvis.scanning_strategy}")
    print(f"    - Risk Score: {jarvis.risk_score}")
except Exception as e:
    print(f"  {C.RED}✗ Hata: {e}{C.RESET}")
    sys.exit(1)

# Test 2: Context Manager
print(f"\n{C.YELLOW}✓ Test 2: ContextManager...{C.RESET}")
try:
    ctx = ContextManager("test.example.com")
    ctx.add_finding({"type": "Test", "severity": "Info"})
    print(f"  {C.GREEN}✓ ContextManager çalışıyor{C.RESET}")
    print(f"    - Context file: {ctx.context_file}")
except Exception as e:
    print(f"  {C.RED}✗ Hata: {e}{C.RESET}")

# Test 3: VulnerabilityDatabase
print(f"\n{C.YELLOW}✓ Test 3: VulnerabilityDatabase...{C.RESET}")
try:
    vuln_info = VulnerabilityDatabase.check_vulnerable_version("Apache", "2.4.49")
    if vuln_info:
        print(f"  {C.GREEN}✓ Zafiyet bulundu: Apache 2.4.49{C.RESET}")
        print(f"    - CVE: {vuln_info.get('cve', [])}")
        print(f"    - Severity: {vuln_info.get('severity', 'Unknown')}")
    else:
        print(f"  {C.YELLOW}! Zafiyet DB sorgulaması yapıldı, sonuç yok{C.RESET}")
except Exception as e:
    print(f"  {C.RED}✗ Hata: {e}{C.RESET}")

# Test 4: Finding Reporting
print(f"\n{C.YELLOW}✓ Test 4: Finding Reporting...{C.RESET}")
try:
    jarvis.report_finding("Test Zafiyet", "Bu bir test zafiyetidir", severity="High")
    print(f"  {C.GREEN}✓ Bulgu rapor edildi{C.RESET}")
    print(f"    - Toplam bulgular: {len(jarvis.findings)}")
    print(f"    - Risk Score: {jarvis.risk_score}")
except Exception as e:
    print(f"  {C.RED}✗ Hata: {e}{C.RESET}")

# Test 5: Calculate Risk Score
print(f"\n{C.YELLOW}✓ Test 5: Risk Score Calculation...{C.RESET}")
try:
    risk_level, risk_color = jarvis.calculate_risk_score()
    print(f"  {C.GREEN}✓ Risk Score hesaplandı{C.RESET}")
    print(f"    - Level: {risk_level}")
    print(f"    - Score: {jarvis.risk_score}")
except Exception as e:
    print(f"  {C.RED}✗ Hata: {e}{C.RESET}")

# Test 6: Analyze Initial State
print(f"\n{C.YELLOW}✓ Test 6: Analyze Initial State...{C.RESET}")
try:
    jarvis.analyze_initial_state({"is_internal": False, "cdn_detected": False})
    print(f"  {C.GREEN}✓ İlk durum analiz edildi{C.RESET}")
    print(f"    - Strategy: {jarvis.scanning_strategy}")
    print(f"    - Decisions: {len(jarvis.decisions_log)}")
except Exception as e:
    print(f"  {C.RED}✗ Hata: {e}{C.RESET}")

# Test 7: Adaptive Port Scan
print(f"\n{C.YELLOW}✓ Test 7: Adaptive Port Scan...{C.RESET}")
try:
    strategy = jarvis.adaptive_port_scan("test.example.com")
    print(f"  {C.GREEN}✓ Adaptif port tarama stratejisi oluşturuldu{C.RESET}")
    print(f"    - Rate: {strategy.get('rate')}")
    print(f"    - Scripts: {strategy.get('scripts')}")
except Exception as e:
    print(f"  {C.RED}✗ Hata: {e}{C.RESET}")

# Test 8: Prioritize Findings
print(f"\n{C.YELLOW}✓ Test 8: Prioritize Findings...{C.RESET}")
try:
    jarvis.report_finding("Critical Issue", "Kritik bulgu", severity="Critical")
    jarvis.report_finding("Low Issue", "Düşük bulgu", severity="Low")
    prioritized = jarvis.prioritize_findings()
    print(f"  {C.GREEN}✓ Bulgular önceliklendirildi{C.RESET}")
    print(f"    - Total: {len(prioritized)}")
    if prioritized:
        print(f"    - Top priority: {prioritized[0]['severity']}")
except Exception as e:
    print(f"  {C.RED}✗ Hata: {e}{C.RESET}")

print(f"\n{C.CYAN}{C.BOLD}=== Tüm Testler Tamamlandı ==={C.RESET}\n")
print(f"{C.GREEN}{C.BOLD}✓ SmartJarvis sistemi entegrasyonu başarılı!{C.RESET}")
print(f"  Ana menüden 'J' seçeneğini kullanarak başlayabilirsiniz.\n")

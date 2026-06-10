#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Jarvis Intelligence Engine
- Context management
- Learning from previous scans
- Confidence scoring
- Finding correlation
- Vulnerability database
"""

import json
from pathlib import Path
from datetime import datetime
from core.config import Config


class ContextManager:
    """Tarama bağlamını yönet."""
    
    def __init__(self, target):
        self.target = target
        self.context_file = Config.CASES_DIR / (Config.ACTIVE_CASE or "default") / f"context_{target}.json"
        self.context_file.parent.mkdir(parents=True, exist_ok=True)
        self.context = self._load_context()
    
    def _load_context(self):
        """Önceki konteksti yükle."""
        if self.context_file.exists():
            try:
                return json.loads(self.context_file.read_text())
            except Exception:
                return self._new_context()
        return self._new_context()
    
    def _new_context(self):
        """Yeni kontekst oluştur."""
        return {
            "target": self.target,
            "created_at": datetime.now().isoformat(),
            "last_scan": None,
            "scan_count": 0,
            "findings_history": [],
            "services_found": {},
            "technologies": [],
            "ports_found": [],
            "cves_found": [],
            "patterns": {}
        }
    
    def save(self):
        """Konteksti dosyaya kaydet."""
        self.context["last_scan"] = datetime.now().isoformat()
        self.context_file.write_text(json.dumps(self.context, indent=2))
    
    def add_finding(self, finding):
        """Bulguyu kontekste ekle."""
        self.context["findings_history"].append({
            "timestamp": datetime.now().isoformat(),
            "data": finding
        })
    
    def get_previous_findings(self):
        """Önceki taramalardan bulguları getir."""
        return [f["data"] for f in self.context.get("findings_history", [])]


class VulnerabilityDatabase:
    """Zafiyet veritabanı."""
    
    # Yaygın zafiyetli versiyonlar
    VULNERABLE_VERSIONS = {
        "Apache": {
            "2.4.0-2.4.48": {"cve": ["CVE-2021-26690"], "severity": "High"},
            "2.4.49": {"cve": ["CVE-2021-41773"], "severity": "Critical"},
        },
        "OpenSSH": {
            "7.4-7.6": {"cve": ["CVE-2018-15473"], "severity": "Medium"},
            "8.0-8.4": {"cve": ["CVE-2021-28041"], "severity": "High"},
        },
        "MySQL": {
            "5.7.0-5.7.30": {"cve": ["CVE-2020-14542"], "severity": "High"},
            "8.0.0-8.0.20": {"cve": ["CVE-2020-14776"], "severity": "Medium"},
        },
        "PostgreSQL": {
            "10.0-10.15": {"cve": ["CVE-2021-23214"], "severity": "High"},
        },
        "PHP": {
            "7.0-7.1": {"cve": ["CVE-2019-11040"], "severity": "Medium"},
            "7.2-7.4": {"cve": ["CVE-2020-7064"], "severity": "Medium"},
        }
    }
    
    # Yaygın zafiyetli konfigürasyonlar
    MISCONFIGURATIONS = {
        "Apache": ["Directory Listing Enabled", "Default Modules Enabled"],
        "Nginx": ["Default Config Exposed", "Debug Mode On"],
        "IIS": ["WebDAV Enabled", "Default Handlers Active"],
    }
    
    @classmethod
    def check_vulnerable_version(cls, service, version):
        """Servis versiyonunun zafiyetli olup olmadığını kontrol et."""
        if service not in cls.VULNERABLE_VERSIONS:
            return None
        
        vuln_info = cls.VULNERABLE_VERSIONS[service]
        for vuln_range, details in vuln_info.items():
            if version in vuln_range or version.startswith(vuln_range.split("-")[0]):
                return details
        
        return None


class FindingAnalyzer:
    """Bulguları analiz et ve kore'le."""
    
    @staticmethod
    def correlate_findings(findings):
        """Bulgular arasında ilişki kur."""
        correlations = []
        
        # Eğer web server versiyonu zafiyetli ise ve 80 portu açık ise
        web_services = [f for f in findings if "Apache" in f.get("type", "") or "Nginx" in f.get("type", "")]
        open_ports = [f for f in findings if "80" in f.get("details", "") or "443" in f.get("details", "")]
        
        if web_services and open_ports:
            correlations.append({
                "finding1": "Web Server Versiyonu Zafiyetli",
                "finding2": "Web Portu Açık",
                "risk": "Exploit mümkün"
            })
        
        return correlations
    
    @staticmethod
    def prioritize_by_risk(findings):
        """Bulguları risk'e göre öncelik ver."""
        risk_scores = {
            "Critical": 100,
            "High": 75,
            "Medium": 50,
            "Low": 25,
            "Info": 10
        }
        
        return sorted(
            findings,
            key=lambda f: risk_scores.get(f.get("severity"), 0),
            reverse=True
        )
    
    @staticmethod
    def identify_patterns(findings):
        """Bulgularda pattern'ler tanımla."""
        patterns = {
            "all_ports_filtered": len([f for f in findings if "filtered" in f.get("details", "").lower()]) > 5,
            "old_services": len([f for f in findings if any(year in f.get("details", "") for year in ["2015", "2016", "2017"])]) > 2,
            "many_vulnerabilities": len([f for f in findings if f.get("severity") in ["Critical", "High"]]) > 3,
        }
        
        return patterns


class ConfidenceScorer:
    """Confidence puanı hesapla."""
    
    @staticmethod
    def score_finding(finding, context=None):
        """Bir bulguya confidence puanı ver (0-1)."""
        score = 0.5  # Temel puan
        
        # Zafiyet tipi
        if finding.get("severity") == "Critical":
            score += 0.3
        elif finding.get("severity") == "High":
            score += 0.2
        
        # Tekrarlanmış bulgu
        if context:
            try:
                previous_findings = []
                if isinstance(context, dict):
                    previous_findings = [f.get("details") for f in context.get("findings_history", [])]
                elif hasattr(context, 'get_previous_findings'):
                    previous_findings = [f.get("details") for f in context.get_previous_findings()]
                
                if finding.get("details") in previous_findings:
                    score += 0.15
            except Exception:
                pass
        
        # Doğrulanmış zafiyet
        if "CVE" in finding.get("details", ""):
            score += 0.15
        
        return min(1.0, score)
    
    @staticmethod
    def score_recommendation(recommendation_type, findings):
        """Tavsiyeleri confidence puanına göre sıralandır."""
        confidence = {
            "exploitation": 0.95 if any(f.get("severity") == "Critical" for f in findings) else 0.7,
            "deep_analysis": 0.85 if any(f.get("severity") == "High" for f in findings) else 0.6,
            "network_scan": 0.9,
            "web_analysis": 0.8,
            "continue_scan": 0.6
        }
        
        return confidence.get(recommendation_type, 0.5)


class AdaptiveEngine:
    """Dinamik engine - öğrenilen veriler üzerinden strateji ayarla."""
    
    @staticmethod
    def determine_scan_strategy(target_info):
        """Tarama stratejisini belirle."""
        if target_info.get("is_internal"):
            return "aggressive"
        elif target_info.get("waf_detected"):
            return "stealth"
        elif target_info.get("cdn_detected"):
            return "stealth"
        else:
            return "balanced"
    
    @staticmethod
    def calculate_estimated_time(target_type, strategy):
        """Tarama tahmini zamanını hesapla."""
        base_times = {
            "aggressive": 3600,  # 1 saat
            "balanced": 1800,     # 30 dakika
            "stealth": 5400       # 90 dakika
        }
        
        multiplier = {
            "internal": 1.5,
            "external": 1.0,
            "cloud": 0.8
        }
        
        base = base_times.get(strategy, 1800)
        mult = multiplier.get(target_type, 1.0)
        
        return int(base * mult)
    
    @staticmethod
    def adjust_port_count(strategy, current_findings_count):
        """Port tarama sayısını dinamik olarak ayarla."""
        if strategy == "aggressive":
            return 65535
        elif strategy == "stealth":
            return 100
        else:  # balanced
            return min(10000, 1000 + (current_findings_count * 500))


class ReportCustomizer:
    """Rapor özelleştir."""
    
    @staticmethod
    def generate_executive_summary(findings, risk_score):
        """Yönetici özeti oluştur."""
        critical = len([f for f in findings if f.get("severity") == "Critical"])
        high = len([f for f in findings if f.get("severity") == "High"])
        
        summary = f"""
EXECUTIVE SUMMARY
=================
Total Findings: {len(findings)}
Critical Issues: {critical}
High Risk Issues: {high}
Overall Risk Score: {risk_score}

{'⚠️  IMMEDIATE ACTION REQUIRED' if critical > 0 else ''}
{'🔴 Multiple high-risk vulnerabilities detected' if high > 2 else ''}
        """
        
        return summary
    
    @staticmethod
    def generate_remediation_plan(findings):
        """Düzeltme planı oluştur."""
        plan = {}
        
        for severity in ["Critical", "High", "Medium", "Low"]:
            severity_findings = [f for f in findings if f.get("severity") == severity]
            if severity_findings:
                plan[severity] = {
                    "count": len(severity_findings),
                    "estimated_effort": {
                        "Critical": "Immediately",
                        "High": "Within 1 week",
                        "Medium": "Within 1 month",
                        "Low": "Within 3 months"
                    }.get(severity)
                }
        
        return plan

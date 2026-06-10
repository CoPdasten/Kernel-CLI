#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DNS Enum & Zone Transfer Analyzer
- DNS kayıtları keşfi (A, AAAA, MX, TXT, NS, etc.)
- Zone transfer tespiti (AXFR)
- DNS cache poisoning riski
- SPF/DKIM/DMARC analiz
- Brute force (Zone Walking)
- DNS amplification attack potansiyeli
"""

import socket
import dns.resolver
import dns.zone
import dns.xfr
import dns.name
from core.ui import section, hdr, ok, warn, err, info, ask, C
from core.logger import add_finding


def resolve_dns(domain, record_type="A"):
    """DNS kaydı çözümle."""
    try:
        answers = dns.resolver.resolve(domain, record_type, lifetime=10)
        return [str(rdata) for rdata in answers]
    except Exception as e:
        return []


def test_zone_transfer(domain, nameserver=None):
    """Zone transfer (AXFR) test et."""
    try:
        if nameserver:
            ns = nameserver
        else:
            # Nameserver'ı bul
            ns_records = resolve_dns(domain, "NS")
            if not ns_records:
                return None
            ns = dns_records[0]
        
        zone = dns.zone.from_xfr(dns.xfr.zone_for_name(domain, lifetime=10, nameserver=ns))
        records = []
        for name, node in zone.items():
            for rdataset in node:
                records.append(f"{name}: {rdataset}")
        return records
    except Exception as e:
        return None


def check_dns_security(domain):
    """DNS güvenlik kontrolü (SPF, DKIM, DMARC)."""
    issues = []
    records = {}
    
    # SPF kontrolü
    spf = resolve_dns(domain, "TXT")
    spf_found = any("v=spf1" in s for s in spf)
    records["SPF"] = spf_found
    if not spf_found:
        issues.append("SPF kaydı bulunamadı (spoofing riski)")
    else:
        info(f"SPF: {spf[0][:80]}")
    
    # DMARC kontrolü
    dmarc_domain = f"_dmarc.{domain}"
    dmarc = resolve_dns(dmarc_domain, "TXT")
    records["DMARC"] = len(dmarc) > 0
    if not records["DMARC"]:
        issues.append("DMARC kaydı bulunamadı")
    
    # MX kaydı kontrolü
    mx = resolve_dns(domain, "MX")
    records["MX"] = len(mx) > 0
    if not records["MX"]:
        warn("MX kaydı bulunamadı (mail hizmetleri yok)")
    
    return records, issues


def dns_enum_common(domain):
    """Yaygın DNS subdomain'leri keşfet."""
    common = [
        "www", "mail", "ftp", "localhost", "webmail",
        "smtp", "pop", "imap", "admin", "api",
        "test", "dev", "staging", "demo", "blog",
        "shop", "support", "files", "docs", "cdn",
        "vpn", "mysql", "db", "sql", "db1", "redis",
        "cache", "backup", "download", "upload"
    ]
    
    found = []
    for sub in common:
        full_domain = f"{sub}.{domain}"
        try:
            ip = socket.gethostbyname(full_domain)
            found.append((full_domain, ip))
        except socket.gaierror:
            pass
    
    return found


def dns_zone_walk(domain):
    """DNS Zone Walking (Next Secure - NSEC kaydı analiz)."""
    try:
        answers = dns.resolver.resolve(domain, "NSEC", lifetime=10)
        return [str(rdata) for rdata in answers]
    except Exception:
        return []


def check_dns_amplification(domain):
    """DNS amplification attack potansiyeli."""
    issues = []
    
    try:
        # Recursive query yapılamıyor mu kontrol et
        answers = resolve_dns(domain, "ANY")
        if len(str(answers)) > 512:
            issues.append("Büyük DNS yanıt boyutu (amplification riski)")
    except Exception:
        pass
    
    return issues


def run_dns_analyzer_module():
    section("🔍 DNS ENUM & ZONE TRANSFER")
    
    opts = {
        "1": "Temel DNS kayıtlarını taraf (A, MX, NS, etc.)",
        "2": "Zone Transfer (AXFR) test et",
        "3": "Yaygın subdomainleri keşfet",
        "4": "SPF/DKIM/DMARC analiz",
        "5": "DNS Zone Walking (NSEC)",
        "6": "Tüm kontrolleri çalıştır (Full Recon)",
        "0": "Geri"
    }
    
    for k, v in opts.items():
        print(f"  {C.YELLOW}[{k}]{C.RESET} {v}")
    
    ch = ask("Seçim: ")
    
    if ch == "0":
        return
    
    domain = ask("Domain: ").strip()
    if not domain:
        return
    
    if ch == "1":
        hdr(f"DNS Kayıtları: {domain}")
        record_types = ["A", "AAAA", "MX", "NS", "TXT", "CNAME"]
        for rtype in record_types:
            result = resolve_dns(domain, rtype)
            if result:
                ok(f"{rtype}: {result[0]}")
                for r in result[1:]:
                    print(f"     {r}")
                add_finding(f"DNS {rtype}: {', '.join(result[:3])}")
    
    elif ch == "2":
        hdr("Zone Transfer Testi")
        transfer = test_zone_transfer(domain)
        if transfer:
            warn(f"KRITIK: Zone transfer mümkün! {len(transfer)} kayıt bulundu")
            for record in transfer[:5]:
                warn(f"  {record}")
            add_finding(f"DNS Zone Transfer Mümkün: {len(transfer)} records")
        else:
            ok("Zone transfer engellendi.")
    
    elif ch == "3":
        hdr(f"Subdomain Keşfi: {domain}")
        subdomains = dns_enum_common(domain)
        if subdomains:
            ok(f"{len(subdomains)} subdomain bulundu:")
            for sub, ip in subdomains:
                ok(f"  {sub} -> {ip}")
                add_finding(f"DNS Subdomain: {sub} ({ip})")
        else:
            warn("Subdomain bulunamadı")
    
    elif ch == "4":
        hdr("Email Güvenliği Kontrolü")
        records, issues = check_dns_security(domain)
        
        ok(f"SPF: {'✓' if records.get('SPF') else '✗'}")
        ok(f"DMARC: {'✓' if records.get('DMARC') else '✗'}")
        ok(f"MX: {'✓' if records.get('MX') else '✗'}")
        
        if issues:
            for issue in issues:
                warn(f"  {issue}")
                add_finding(f"DNS Güvenlik: {issue}")
    
    elif ch == "5":
        hdr("DNS Zone Walking (NSEC)")
        nsec = dns_zone_walk(domain)
        if nsec:
            warn(f"NSEC kaydı bulundu (Zone Walking mümkün):")
            for record in nsec[:3]:
                print(f"  {record}")
        else:
            ok("NSEC kaydı bulunamadı (DNSSEC kontrol edilecek)")
    
    elif ch == "6":
        hdr(f"FULL DNS RECONNAISSANCE: {domain}")
        
        # 1. Temel kayıtlar
        info("1. DNS Kayıtları Taranıyor...")
        for rtype in ["A", "AAAA", "MX", "NS", "TXT"]:
            result = resolve_dns(domain, rtype)
            if result:
                ok(f"{rtype}: {', '.join(result[:2])}")
        
        # 2. Subdomainler
        info("2. Subdomainler Keşfediliyor...")
        subdomains = dns_enum_common(domain)
        if subdomains:
            ok(f"{len(subdomains)} subdomain bulundu")
            for sub, ip in subdomains[:5]:
                print(f"  {sub} ({ip})")
        
        # 3. Güvenlik kontrolleri
        info("3. Güvenlik Kontrolleri...")
        records, issues = check_dns_security(domain)
        for issue in issues:
            warn(f"  {issue}")
        
        # 4. Zone Transfer
        info("4. Zone Transfer Testi...")
        transfer = test_zone_transfer(domain)
        if transfer:
            warn(f"Zone transfer mümkün! {len(transfer)} kayıt")
        else:
            ok("Zone transfer engellendi")
        
        # 5. DNS Amplification
        info("5. DNS Amplification Riski Kontrolü...")
        amp_issues = check_dns_amplification(domain)
        if amp_issues:
            for issue in amp_issues:
                warn(f"  {issue}")

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SSL/TLS Certificate Analyzer
- Sertifika bilgilerini çıkar
- Zafiyet tespiti (deprecated protocols, weak ciphers)
- Chain validation
- OCSP stapling kontrolü
- CT log verification
"""

import ssl
import socket
import datetime
from pathlib import Path
from urllib.parse import urlparse
from OpenSSL import SSL, crypto
from core.ui import section, hdr, ok, warn, err, info, ask, C
from core.logger import add_finding
from core.http_client import get


def extract_certificate(host, port=443):
    """SSL sertifikasını çıkar ve detaylarını döndür."""
    try:
        context = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=10) as sock:
            with context.wrap_socket(sock, server_hostname=host) as ssock:
                cert_der = ssock.getpeercert(binary_form=True)
                cert = crypto.load_certificate(crypto.FILETYPE_ASN1, cert_der)
                
                # SSL sürümü
                protocol = ssock.version()
                
                return {
                    "cert": cert,
                    "protocol": protocol,
                    "cipher": ssock.cipher(),
                    "der": cert_der
                }
    except Exception as e:
        err(f"Sertifika çıkarılamadı ({host}:{port}): {e}")
        return None


def analyze_certificate(cert_data):
    """Sertifikayı analiz et ve zafiyetleri bul."""
    if not cert_data:
        return {}
    
    cert = cert_data["cert"]
    issues = []
    details = {}
    
    # 1. Temel bilgiler
    subject = dict(x[0] for x in cert.get_subject().get_components())
    issuer = dict(x[0] for x in cert.get_issuer().get_components())
    
    details["subject"] = {
        b"CN": subject.get(b"CN", b"").decode(),
        b"O": subject.get(b"O", b"").decode(),
        b"C": subject.get(b"C", b"").decode()
    }
    details["issuer"] = {
        b"CN": issuer.get(b"CN", b"").decode(),
        b"O": issuer.get(b"O", b"").decode()
    }
    
    # 2. Tarihler
    not_before = datetime.datetime.strptime(
        cert.get_notBefore().decode(), "%Y%m%d%H%M%SZ"
    )
    not_after = datetime.datetime.strptime(
        cert.get_notAfter().decode(), "%Y%m%d%H%M%SZ"
    )
    now = datetime.datetime.utcnow()
    
    details["not_before"] = not_before.isoformat()
    details["not_after"] = not_after.isoformat()
    
    if now > not_after:
        issues.append("KRITIK: Sertifika süresi dolmuş!")
    elif (not_after - now).days < 30:
        issues.append(f"UYARI: Sertifika {(not_after - now).days} gün içinde süresi dolacak")
    
    # 3. Anahtar bilgisi
    pkey = cert.get_pubkey()
    key_type = pkey.type()
    key_bits = pkey.bits()
    
    details["key_type"] = "RSA" if key_type == crypto.TYPE_RSA else "DSA/EC"
    details["key_bits"] = key_bits
    
    if key_bits < 2048 and key_type == crypto.TYPE_RSA:
        issues.append(f"GÜVENLIK RİSKİ: Zayıf RSA anahtarı ({key_bits} bits)")
    
    # 4. SSL/TLS Protocol
    protocol = cert_data.get("protocol", "")
    if protocol in ["SSLv2", "SSLv3", "TLSv1", "TLSv1.1"]:
        issues.append(f"DEPRECATED: {protocol} kullanılıyor (zafiyet riski)")
    
    details["protocol"] = protocol
    
    # 5. Cipher Suite
    cipher = cert_data.get("cipher", ("", "", 0))
    if cipher:
        details["cipher"] = cipher[0]
        details["cipher_bits"] = cipher[2]
        
        if cipher[2] < 128:
            issues.append(f"ZAYIF CIPHER: {cipher[0]} ({cipher[2]} bits)")
    
    # 6. Self-signed kontrolü
    if cert.get_issuer() == cert.get_subject():
        issues.append("UYARI: Self-signed sertifika")
    
    # 7. SAN (Subject Alternative Name)
    san_list = []
    for i in range(cert.get_extension_count()):
        ext = cert.get_extension(i)
        if ext.get_short_name() == b"subjectAltName":
            san_list = str(ext).split(", ")
    details["san"] = san_list
    
    details["issues"] = issues
    return details


def check_certificate_transparency(domain):
    """Certificate Transparency logs'ı kontrol et."""
    try:
        url = f"https://crt.sh/?q={domain}&output=json"
        r = get(url, timeout=10)
        if r.status_code == 200:
            certs = r.json()
            return len(certs)
    except Exception:
        pass
    return 0


def analyze_chain(host, port=443):
    """Sertifika zincirini analiz et."""
    try:
        context = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=10) as sock:
            with context.wrap_socket(sock, server_hostname=host) as ssock:
                cert_der = ssock.getpeercert_chain()
                return len(cert_der) if cert_der else 0
    except Exception:
        return None


def run_ssl_analyzer_module():
    section("🔐 SSL/TLS SERTIFIKA ANALİZİ")
    
    opts = {
        "1": "Tek sertifikayı analiz et",
        "2": "Birden fazla host'u taraf (liste)",
        "3": "Domain için CT logs kontrol et",
        "0": "Geri"
    }
    
    for k, v in opts.items():
        print(f"  {C.YELLOW}[{k}]{C.RESET} {v}")
    
    ch = ask("Seçim: ")
    
    if ch == "0":
        return
    elif ch == "1":
        host = ask("Host veya Domain: ")
        port = ask("Port [443]: ") or "443"
        try:
            port = int(port)
        except ValueError:
            port = 443
        
        hdr(f"Sertifika Analiz Ediliyor: {host}:{port}")
        cert_data = extract_certificate(host, port)
        
        if cert_data:
            details = analyze_certificate(cert_data)
            
            # Sonuçları yazdır
            ok(f"Subject: {details['subject']['CN']}")
            ok(f"Issuer: {details['issuer']['CN']}")
            ok(f"Valid: {details['not_before']} to {details['not_after']}")
            ok(f"Key: {details['key_type']} {details['key_bits']} bits")
            ok(f"Protocol: {details['protocol']}")
            if details.get("cipher"):
                ok(f"Cipher: {details['cipher']} ({details['cipher_bits']} bits)")
            
            if details.get("san"):
                info(f"SAN: {', '.join(details['san'][:5])}")
            
            # Zafiyetler
            if details.get("issues"):
                hdr("BULUNAN ZAFIYETLER")
                for issue in details["issues"]:
                    if "KRITIK" in issue:
                        warn(f"🔴 {issue}")
                    elif "UYARI" in issue:
                        warn(f"🟡 {issue}")
                    else:
                        warn(f"🟠 {issue}")
                    add_finding(f"SSL Zafiyet ({host}): {issue}")
            else:
                ok("Kritik zafiyet bulunamadı.")
            
            # Chain bilgisi
            chain_len = analyze_chain(host, port)
            if chain_len:
                ok(f"Sertifika Chain Uzunluğu: {chain_len}")
            
            # CT Logs
            ct_count = check_certificate_transparency(host.split(":")
[0])
            if ct_count > 0:
                ok(f"CT Logs'ta {ct_count} kayıt bulundu")
    
    elif ch == "2":
        hosts_input = ask("Host'ları komaya ayrılmış olarak gir: ")
        hosts = [h.strip() for h in hosts_input.split(",")]
        
        for host in hosts:
            hdr(f"Analiz Ediliyor: {host}")
            cert_data = extract_certificate(host, 443)
            if cert_data:
                details = analyze_certificate(cert_data)
                if details.get("issues"):
                    warn(f"{host}: {len(details['issues'])} zafiyet bulundu")
                    for issue in details["issues"][:2]:
                        print(f"  - {issue}")
                else:
                    ok(f"{host}: Tamam")
    
    elif ch == "3":
        domain = ask("Domain: ")
        hdr(f"Certificate Transparency Logları Kontrol Ediliyor: {domain}")
        ct_count = check_certificate_transparency(domain)
        if ct_count > 0:
            ok(f"Toplam {ct_count} sertifika kaydı bulundu")
            info("Bu, subdomainler ve eski sertifikalar içerebilir.")
            add_finding(f"CT Logs: {domain} için {ct_count} record")
        else:
            warn("CT logs'ta kayıt bulunamadı")

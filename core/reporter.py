import os
import re
import json
import shutil
import smtplib
from email.message import EmailMessage
from core.config import Config
from core.http_client import get
from core.ui import ok, warn, info, err


def send_report_email(to_addrs=None, subject="Kernel-CLI Report", body="See attached report.", attachments=None):
    to_addrs = to_addrs or (Config.REPORT_TO.split(',') if Config.REPORT_TO else [])
    if not to_addrs:
        warn("Alıcı adresi belirtilmedi ve Config.REPORT_TO boş.")
        return False

    msg = EmailMessage()
    msg['From'] = Config.REPORT_FROM
    msg['To'] = ', '.join(to_addrs) if isinstance(to_addrs, (list, tuple)) else to_addrs
    msg['Subject'] = subject
    msg.set_content(body)

    attachments = attachments or []
    for path in attachments:
        try:
            with open(path, 'rb') as f:
                data = f.read()
            maintype = 'application'
            subtype = 'octet-stream'
            msg.add_attachment(data, maintype=maintype, subtype=subtype, filename=os.path.basename(path))
        except Exception as e:
            warn(f"Eklenti okunamadı: {path} -> {e}")

    try:
        server = Config.SMTP_SERVER
        port = Config.SMTP_PORT
        if not server:
            warn('SMTP sunucusu yapılandırılmamış (SMTP_SERVER).')
            return False
        s = smtplib.SMTP(server, port, timeout=20)
        s.ehlo()
        if port in (587, 25):
            s.starttls()
            s.ehlo()
        if Config.SMTP_USER and Config.SMTP_PASS:
            s.login(Config.SMTP_USER, Config.SMTP_PASS)
        s.send_message(msg)
        s.quit()
        ok('Rapor e-posta ile gönderildi.')
        return True
    except Exception as e:
        err(f"E-posta gönderilemedi: {e}")
        return False


def check_hibp_email(email):
    """Query HaveIBeenPwned API for breaches related to email."""
    if not Config.HIBP_API_KEY:
        warn('HIBP API anahtarı yapılandırılmamış (HIBP_API_KEY).')
        return None
    url = f"https://haveibeenpwned.com/api/v3/breachedaccount/{email}"
    headers = {
        'hibp-api-key': Config.HIBP_API_KEY,
        'User-Agent': 'kernel-cli'
    }
    try:
        r = get(url, headers=headers, params={'truncateResponse': 'false'}, timeout=15)
        if r.status_code == 200:
            data = r.json()
            ok(f"{len(data)} adet breach bulundu for {email}.")
            return data
        elif r.status_code == 404:
            ok(f"{email} için breach bulunamadı.")
            return []
        else:
            warn(f'HIBP sorgu hatası: {r.status_code}')
            return None
    except Exception as e:
        err(f"HIBP sorgu hatası: {e}")
        return None


def spiderfoot_scan(target):
    """Run SpiderFoot CLI if available."""
    from core.executor import run_tool
    if shutil.which('spiderfoot'):
        return run_tool(['spiderfoot', '-s', target], timeout=0)
    elif shutil.which('sf.py'):
        return run_tool(['sf.py', '-s', target], timeout=0)
    else:
        warn('SpiderFoot CLI bulunamadı.')
        return None


def spiderfoot_start_server(host='127.0.0.1', port=5001):
    """Start SpiderFoot server in interactive mode (user must have binary installed)."""
    bin_path = None
    if shutil.which('spiderfoot'):
        bin_path = 'spiderfoot'
    elif shutil.which('sf.py'):
        bin_path = 'sf.py'

    if not bin_path:
        warn('SpiderFoot yüklü değil.')
        return None

    info(f'SpiderFoot sunucusu başlatılıyor: http://{host}:{port} (arka planda)')
    # Note: This will block if run in realtime; recommend user runs in a separate terminal.
    return os.system(f"{bin_path} -l {host}:{port} &")


def spiderfoot_scan_cli(target, save_json=None):
    """Run SpiderFoot CLI and capture output; optionally save stdout to JSON file."""
    bin_path = None
    if shutil.which('spiderfoot'):
        bin_path = 'spiderfoot'
    elif shutil.which('sf.py'):
        bin_path = 'sf.py'

    if not bin_path:
        warn('SpiderFoot CLI bulunamadı.')
        return None

    cmd = [bin_path, '-s', target]
    info(f'SpiderFoot CLI çalıştırılıyor: {" ".join(cmd)}')
    out = run_tool(cmd, timeout=0, realtime=False)
    if out and save_json:
        try:
            with open(save_json, 'w', encoding='utf-8') as f:
                f.write(out)
            ok(f'SpiderFoot çıktı dosyası kaydedildi: {save_json}')
        except Exception as e:
            warn(f'Çıktı kaydedilemedi: {e}')

    # Parse basic artifacts from output and add as findings
    if out:
        import re
        emails = set(re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', out))
        ips = set(re.findall(r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b', out))
        domains = set()
        for line in out.splitlines():
            if '.' in line and 'http' not in line:
                # crude domain extraction
                parts = line.split()
                for p in parts:
                    if '.' in p and '/' not in p and len(p) > 3:
                        domains.add(p.strip(',:'))

        for e in emails:
            add_finding(f"SpiderFoot Email: {e}")
        for ip in ips:
            add_finding(f"SpiderFoot IP: {ip}")
        for d in list(domains)[:50]:
            add_finding(f"SpiderFoot Domain: {d}")

    return out


def spiderfoot_import_report(path):
    """Import a SpiderFoot JSON/text report file and extract artifacts as findings."""
    if not os.path.exists(path):
        warn(f'Rapor dosyası bulunamadı: {path}')
        return False
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = f.read()
        import re
        emails = set(re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', data))
        ips = set(re.findall(r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b', data))
        for e in emails:
            add_finding(f"Imported SpiderFoot Email: {e}")
        for ip in ips:
            add_finding(f"Imported SpiderFoot IP: {ip}")
        ok(f'Rapor içe aktarıldı: {path} (Emails: {len(emails)}, IPs: {len(ips)})')
        return True
    except Exception as e:
        err(f'Rapor içe aktarılamadı: {e}')
        return False


def export_report_html(case_name, findings, path=None):
    """Bulgu listesini modern, filtreleme özelliklerine sahip ve şık tasarımlı bir HTML raporu olarak dışa aktarır."""
    import time
    
    if not case_name:
        return None

    # Bulguları kategorize edelim ve seviye belirleyelim
    processed_findings = []
    stats = {"total": len(findings), "high": 0, "medium": 0, "low": 0, "info": 0}

    for idx, f in enumerate(findings):
        severity = "info"
        badge_class = "bg-info"
        icon = "info-circle"
        
        # Basit kelime eşleşmesi ile seviye tespiti
        f_lower = f.lower()
        if any(w in f_lower for w in ["cve", "eternalblue", "ms17-010", "exploit", "zafiyet", "vuln"]):
            severity = "critical"
            badge_class = "bg-danger"
            icon = "exclamation-triangle"
            stats["high"] += 1
        elif any(w in f_lower for w in ["xss", "sqli", "reflected", "injection", "breach"]):
            severity = "high"
            badge_class = "bg-warning"
            icon = "exclamation-circle"
            stats["high"] += 1
        elif any(w in f_lower for w in ["port", "dizin", "found", "bulundu", "subdomain"]):
            severity = "medium"
            badge_class = "bg-primary"
            icon = "search"
            stats["medium"] += 1
        else:
            severity = "info"
            badge_class = "bg-secondary"
            icon = "info-circle"
            stats["info"] += 1

        processed_findings.append({
            "id": idx + 1,
            "text": f,
            "severity": severity,
            "badge": badge_class,
            "icon": icon
        })

    html_content = f"""<!DOCTYPE html>
<html lang="tr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Kernel-CLI - Rapor: {case_name}</title>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <style>
        :root {{
            --bg-dark: #0f172a;
            --bg-card: #1e293b;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
            --primary: #6366f1;
            --primary-hover: #4f46e5;
            --danger: #ef4444;
            --warning: #f59e0b;
            --success: #10b981;
            --info: #0ea5e9;
            --border: #334155;
        }}

        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
            font-family: 'Plus Jakarta Sans', sans-serif;
        }}

        body {{
            background-color: var(--bg-dark);
            color: var(--text-main);
            line-height: 1.6;
            padding: 2rem 1rem;
        }}

        .container {{
            max-width: 1100px;
            margin: 0 auto;
        }}

        header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 2.5rem;
            padding-bottom: 1.5rem;
            border-bottom: 1px solid var(--border);
        }}

        .logo-area h1 {{
            font-size: 1.8rem;
            font-weight: 700;
            background: linear-gradient(to right, #818cf8, #c084fc);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }}

        .logo-area p {{
            color: var(--text-muted);
            font-size: 0.9rem;
            margin-top: 0.2rem;
        }}

        .meta-info {{
            text-align: right;
            font-size: 0.85rem;
            color: var(--text-muted);
        }}

        .meta-info span {{
            display: block;
            margin-bottom: 0.2rem;
        }}

        .meta-info strong {{
            color: var(--text-main);
        }}

        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
            margin-bottom: 2.5rem;
        }}

        .stat-card {{
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 1.5rem;
            display: flex;
            align-items: center;
            justify-content: space-between;
            transition: all 0.3s ease;
        }}

        .stat-card:hover {{
            transform: translateY(-2px);
            border-color: var(--primary);
        }}

        .stat-details h3 {{
            font-size: 0.85rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: var(--text-muted);
            margin-bottom: 0.5rem;
        }}

        .stat-details p {{
            font-size: 1.8rem;
            font-weight: 700;
        }}

        .stat-icon {{
            width: 48px;
            height: 48px;
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.25rem;
        }}

        .icon-total {{ background: rgba(99, 102, 241, 0.15); color: var(--primary); }}
        .icon-high {{ background: rgba(239, 68, 68, 0.15); color: var(--danger); }}
        .icon-medium {{ background: rgba(245, 158, 11, 0.15); color: var(--warning); }}
        .icon-info {{ background: rgba(14, 165, 233, 0.15); color: var(--info); }}

        .controls {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 1.5rem;
            flex-wrap: wrap;
            gap: 1rem;
        }}

        .filter-buttons {{
            display: flex;
            gap: 0.5rem;
        }}

        .btn-filter {{
            background: var(--bg-card);
            border: 1px solid var(--border);
            color: var(--text-main);
            padding: 0.5rem 1rem;
            border-radius: 8px;
            cursor: pointer;
            font-size: 0.85rem;
            font-weight: 500;
            transition: all 0.2s ease;
        }}

        .btn-filter:hover {{
            border-color: var(--text-muted);
        }}

        .btn-filter.active {{
            background: var(--primary);
            border-color: var(--primary);
        }}

        .search-box {{
            position: relative;
        }}

        .search-box i {{
            position: absolute;
            left: 1rem;
            top: 50%;
            transform: translateY(-50%);
            color: var(--text-muted);
            font-size: 0.9rem;
        }}

        .search-box input {{
            background: var(--bg-card);
            border: 1px solid var(--border);
            color: var(--text-main);
            padding: 0.5rem 1rem 0.5rem 2.5rem;
            border-radius: 8px;
            outline: none;
            width: 250px;
            font-size: 0.85rem;
            transition: all 0.2s ease;
        }}

        .search-box input:focus {{
            border-color: var(--primary);
            box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.2);
        }}

        .findings-list {{
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }}

        .finding-card {{
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 12px;
            padding: 1.25rem;
            display: flex;
            align-items: flex-start;
            gap: 1rem;
            transition: all 0.2s ease;
        }}

        .finding-card:hover {{
            border-color: #475569;
        }}

        .finding-card.severity-critical {{ border-left: 4px solid var(--danger); }}
        .finding-card.severity-high {{ border-left: 4px solid var(--warning); }}
        .finding-card.severity-medium {{ border-left: 4px solid var(--primary); }}
        .finding-card.severity-info {{ border-left: 4px solid var(--info); }}

        .severity-badge {{
            font-size: 0.75rem;
            text-transform: uppercase;
            font-weight: 700;
            padding: 0.25rem 0.6rem;
            border-radius: 9999px;
            display: inline-block;
            margin-bottom: 0.5rem;
        }}

        .bg-danger {{ background: rgba(239, 68, 68, 0.2); color: var(--danger); }}
        .bg-warning {{ background: rgba(245, 158, 11, 0.2); color: var(--warning); }}
        .bg-primary {{ background: rgba(99, 102, 241, 0.2); color: #818cf8; }}
        .bg-info {{ background: rgba(14, 165, 233, 0.2); color: var(--info); }}
        .bg-secondary {{ background: rgba(148, 163, 184, 0.2); color: var(--text-muted); }}

        .finding-content {{
            flex: 1;
        }}

        .finding-content p {{
            font-size: 0.95rem;
            color: var(--text-main);
            word-break: break-word;
        }}

        .finding-id {{
            color: var(--text-muted);
            font-size: 0.85rem;
            font-weight: 600;
        }}

        .empty-state {{
            text-align: center;
            padding: 3rem;
            color: var(--text-muted);
            background: var(--bg-card);
            border: 1px dashed var(--border);
            border-radius: 12px;
        }}

        .empty-state i {{
            font-size: 2.5rem;
            margin-bottom: 1rem;
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <div class="logo-area">
                <h1><i class="fa-solid fa-shield-halved"></i> KERNEL-CLI</h1>
                <p>Advanced Security Audit & Penetration Testing Report</p>
            </div>
            <div class="meta-info">
                <span>Olay Adı: <strong>{case_name}</strong></span>
                <span>Tarih: <strong>{time.strftime('%d.%m.%Y %H:%M:%S')}</strong></span>
            </div>
        </header>

        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-details">
                    <h3>Toplam Bulgu</h3>
                    <p>{stats["total"]}</p>
                </div>
                <div class="stat-icon icon-total">
                    <i class="fa-solid fa-list-check"></i>
                </div>
            </div>
            <div class="stat-card">
                <div class="stat-details">
                    <h3>Kritik / Yüksek</h3>
                    <p>{stats["high"]}</p>
                </div>
                <div class="stat-icon icon-high">
                    <i class="fa-solid fa-radiation"></i>
                </div>
            </div>
            <div class="stat-card">
                <div class="stat-details">
                    <h3>Orta Derece</h3>
                    <p>{stats["medium"]}</p>
                </div>
                <div class="stat-icon icon-medium">
                    <i class="fa-solid fa-triangle-exclamation"></i>
                </div>
            </div>
            <div class="stat-card">
                <div class="stat-details">
                    <h3>Bilgi / Düşük</h3>
                    <p>{stats["info"]}</p>
                </div>
                <div class="stat-icon icon-info">
                    <i class="fa-solid fa-circle-info"></i>
                </div>
            </div>
        </div>

        <div class="controls">
            <div class="filter-buttons">
                <button class="btn-filter active" onclick="filterFindings('all')">Hepsi</button>
                <button class="btn-filter" onclick="filterFindings('critical')">Kritik</button>
                <button class="btn-filter" onclick="filterFindings('high')">Yüksek</button>
                <button class="btn-filter" onclick="filterFindings('medium')">Orta</button>
                <button class="btn-filter" onclick="filterFindings('info')">Bilgi</button>
            </div>
            <div class="search-box">
                <i class="fa-solid fa-magnifying-glass"></i>
                <input type="text" id="searchInput" placeholder="Bulgularda ara..." onkeyup="searchFindings()">
            </div>
        </div>

        <div class="findings-list" id="findingsList">
        """

    if not processed_findings:
        html_content += """
            <div class="empty-state">
                <i class="fa-solid fa-folder-open"></i>
                <p>Henüz herhangi bir bulgu kaydedilmedi.</p>
            </div>
        """
    else:
        for pf in processed_findings:
            html_content += f"""
            <div class="finding-card severity-{pf["severity"]}" data-severity="{pf["severity"]}">
                <div class="finding-id">#{pf["id"]}</div>
                <div class="finding-content">
                    <span class="severity-badge {pf["badge"]}"><i class="fa-solid fa-{pf["icon"]}"></i> {pf["severity"]}</span>
                    <p>{pf["text"]}</p>
                </div>
            </div>
            """

    html_content += """
        </div>
    </div>

    <script>
        function filterFindings(severity) {
            // Update active class on buttons
            const buttons = document.querySelectorAll('.btn-filter');
            buttons.forEach(btn => btn.classList.remove('active'));
            event.target.classList.add('active');

            const cards = document.querySelectorAll('.finding-card');
            cards.forEach(card => {
                if (severity === 'all') {
                    card.style.display = 'flex';
                } else {
                    const cardSeverity = card.getAttribute('data-severity');
                    if (cardSeverity === severity) {
                        card.style.display = 'flex';
                    } else {
                        card.style.display = 'none';
                    }
                }
            });
        }

        function searchFindings() {
            const input = document.getElementById('searchInput').value.toLowerCase();
            const cards = document.querySelectorAll('.finding-card');
            
            cards.forEach(card => {
                const text = card.querySelector('.finding-content p').innerText.toLowerCase();
                if (text.includes(input)) {
                    card.style.display = 'flex';
                } else {
                    card.style.display = 'none';
                }
            });
        }
    </script>
</body>
</html>
"""
    return html_content


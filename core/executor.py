import subprocess
from .logger import log_to_case
from .ui import info, err, warn, C

def run_tool(cmd, timeout=60, realtime=True):
    """Sistem aracını çalıştır, çıktıyı akış olarak göster."""
    info(f"Komut: {' '.join(cmd)}")
    proc = None
    lines = []
    try:
        proc = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace"
        )
        if realtime:
            if proc.stdout:
                for line in proc.stdout:
                    line = line.rstrip()
                    print(f"  {C.DIM}{line}{C.RESET}")
                    lines.append(line)
        else:
            out, _ = proc.communicate(timeout=timeout)
            lines = out.splitlines() if out else []
            for line in lines:
                print(f"  {C.DIM}{line}{C.RESET}")
        proc.wait()
        return "\n".join(lines)
    except FileNotFoundError:
        err(f"Araç bulunamadı: {cmd[0]}")
        return None
    except subprocess.TimeoutExpired:
        if proc:
            proc.kill()
        warn("Timeout - araç durduruldu")
        return None
    except Exception as ex:
        err(str(ex))
        return None
    finally:
        log_to_case(f"Komut: {' '.join(cmd)}\nÇıktı:\n{lines or 'Hata veya boş çıktı'}")

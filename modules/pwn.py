import shutil
from core.ui import section, err, ask, C, ok, info
from core.executor import run_tool

def binary_analysis():
    section("💥 BİNARY ANALİZ & PWN")
    f_path = ask("Dosya Yolu: ")
    if not f_path: return
    
    opts = {
        "1": "Strings Çıkar (En az 6 karakter)",
        "2": "Binwalk ile Analiz",
        "0": "Geri"
    }
    for k, v in opts.items():
        print(f"  {C.YELLOW}[{k}]{C.RESET} {v}")
    
    ch = ask("Seçim: ")
    if ch == "1":
        if shutil.which("strings"):
            run_tool(["strings", "-n", "6", f_path])
        else:
            err("strings komutu bulunamadı.")
    elif ch == "2":
        if shutil.which("binwalk"):
            run_tool(["binwalk", "-e", f_path])
        else:
            err("binwalk komutu bulunamadı.")

def run_pwn_module():
    while True:
        section("💥 Pwn / Reverse Engineering")
        opts = {
            "1": "Binary Analiz Araçları",
            "0": "Ana Menüye Dön"
        }
        for k, v in opts.items():
            print(f"  {C.YELLOW}[{k}]{C.RESET} {v}")
            
        ch = ask("Seçim: ")
        if ch == "0": break
        elif ch == "1":
            binary_analysis()

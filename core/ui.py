import time

class C:
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RESET = "\033[0m"

def banner(active_case=None):
    colors = [C.CYAN, C.BLUE, C.MAGENTA]
    c1 = colors[int(time.time()) % 3]
    print(f"{c1}{C.BOLD}")
    print(r"  _  __                    _        _____ _      _____ ")
    print(r" | |/ /                   | |      / ____| |    |_   _|")
    print(r" | ' / ___ _ __ _ __   ___| |_____| |    | |      | |  ")
    print(r" |  < / _ \ '__| '_ \ / _ \ |_____| |    | |      | |  ")
    print(r" | . \  __/ |  | | | |  __/ |     | |____| |____ _| |_ ")
    print(r" |_|\_\___|_|  |_| |_|\___|_|      \_____|______|_____|")
    print(f"{C.RESET}")
    print(f"{C.YELLOW}  »»» Kernel-CLI | Advanced Pentest & OSINT Toolkit «««")
    print(f"  {C.DIM}---------------------------------------------------------------{C.RESET}")
    if active_case:
        print(f"  {C.MAGENTA}● ACTIVE CASE:{C.RESET} {C.BOLD}{active_case}{C.RESET}")
    print()

def section(t):
    print(f"\n{C.BOLD}{C.MAGENTA}╔" + "═"*66 + "╗")
    print(f"║ {t.center(64)} ║")
    print(f"╚" + "═"*66 + "╝{C.RESET}\n")

def hdr(t):
    print(f"\n{C.CYAN}{C.BOLD}──[ {t} ]──{C.RESET}")

def ok(m): print(f"  {C.GREEN}[+]{C.RESET} {m}")
def warn(m): print(f"  {C.YELLOW}[!]{C.RESET} {m}")
def err(m): print(f"  {C.RED}[-]{C.RESET} {m}")
def info(m): print(f"  {C.BLUE}[*]{C.RESET} {m}")
def result(k, v): print(f"  {C.CYAN}{k:<20}:{C.RESET} {C.BOLD}{v}{C.RESET}")

def ask(prompt=""):
    try:
        print(f"{C.BOLD}{C.YELLOW}┌──({C.RESET}{C.CYAN}Kernel-CLI{C.RESET}{C.YELLOW})─[{C.RESET}{C.WHITE}ops{C.RESET}{C.YELLOW}]")
        return input(f"└─➤ {C.RESET}{prompt}").strip()
    except EOFError:
        return ""
    except KeyboardInterrupt:
        print()
        return ""

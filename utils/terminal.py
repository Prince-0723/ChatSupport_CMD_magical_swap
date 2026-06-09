"""
utils/terminal.py — Terminal colours and shared print helpers.
"""


class C:
    BOLD   = "\033[1m"
    CYAN   = "\033[96m"
    GREEN  = "\033[92m"
    YELLOW = "\033[93m"
    RED    = "\033[91m"
    DIM    = "\033[2m"
    RESET  = "\033[0m"


def banner():
    print(f"\n{C.CYAN}{C.BOLD}")
    # print("╔══════════════════════════════════════╗")
    # print("║      🤖  AI Service Chatbot          ║")
    # print("║        Powered by OpenAI             ║")
    # print("╚══════════════════════════════════════╝")
    print("AI Service Chatbot,Powered by OpenAI")
    print(C.RESET)


def hr():
    print(f"{C.DIM}{'─'*42}{C.RESET}")

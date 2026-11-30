import shutil

C = {
    "cyan": "\x1b[96m",
    "cyan_bold": "\x1b[96m\x1b[1m",
    "green": "\x1b[92m",
    "green_bold": "\x1b[92m\x1b[1m",
    "red": "\x1b[91m",
    "red_bold": "\x1b[91m\x1b[1m",
    "yellow": "\x1b[93m",
    "blue": "\x1b[94m",
    "dim": "\x1b[90m",
    "dim_bold": "\x1b[90m\x1b[1m",
    "white": "\x1b[97m",
    "bold": "\x1b[1m",
    "reset": "\x1b[0m",
}

def s(code, text):
    return f"{C[code]}{text}{C['reset']}"

def cyan(text): return s("cyan", text)
def cyan_bold(text): return s("cyan_bold", text)
def green(text): return s("green", text)
def green_bold(text): return s("green_bold", text)
def red(text): return s("red", text)
def red_bold(text): return s("red_bold", text)
def yellow(text): return s("yellow", text)
def blue(text): return s("blue", text)
def white(text): return s("white", text)
def dim(text): return s("dim", text)
def bold(text): return s("bold", text)
def tick(): return green("✓")
def cross(): return red("✗")
def warn(): return yellow("⚠")

LEFT_FG = "\x1b[97m"
RIGHT_FG = "\x1b[97m"
RESET = "\x1b[0m"

_WORDMARK_LINES = [
    "  ██████╗ ███████╗██████╗ ██╗   ██╗██████╗ ",
    "  ██╔══██╗██╔════╝██╔══██╗██║   ██║██╔══██╗",
    "  ██║  ██║█████╗  ██║  ██║██║   ██║██████╔╝",
    "  ██║  ██║██╔══╝  ██║  ██║██║   ██║██╔═══╝ ",
    "  ██████╔╝███████╗██████╔╝╚██████╔╝██║     ",
    "  ╚═════╝ ╚══════╝╚═════╝  ╚═════╝ ╚═╝     ",
]

def render_wordmark():
    w = max(len(l) for l in _WORDMARK_LINES)
    mid = w // 2
    out = []
    for line in _WORDMARK_LINES:
        padded = line.ljust(w)
        left = padded[:mid]
        right = padded[mid:]
        out.append(f"{LEFT_FG}{left}{RESET}{RIGHT_FG}{right}{RESET}")
    return "\n".join(out)

HEADER_LINE = "═" * 70
SUBHEADER_LINE = "─" * 70

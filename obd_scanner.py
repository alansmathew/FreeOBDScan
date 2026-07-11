#!/usr/bin/env python3
"""
Professional OBD-II Vehicle Scanner
Arrow-key navigated interactive tool — scan, clear, live data, and more.
"""

import os
import sys
import time
import signal
import logging
import shutil
from typing import Optional, Callable, Any

import obd
from obd import OBDStatus

VERSION = "1.0.0"

C = {
    "RST":  "\033[0m",
    "B":    "\033[1m",
    "D":    "\033[2m",
    "I":    "\033[3m",
    "U":    "\033[4m",
    "BLK":  "\033[30m",
    "R":    "\033[31m",
    "G":    "\033[32m",
    "Y":    "\033[33m",
    "BU":   "\033[34m",
    "M":    "\033[35m",
    "C":    "\033[36m",
    "W":    "\033[37m",
    "BOLD_W":  "\033[1;37m",
    "BG_R": "\033[41m",
    "BG_G": "\033[42m",
    "BG_Y": "\033[43m",
    "BG_BU": "\033[44m",
    "BG_M": "\033[45m",
    "BG_C": "\033[46m",
    "BG_W": "\033[47m",
    "CLR":  "\033[2J\033[H",
    "SAVE": "\033[s",
    "RESTORE": "\033[u",
    "DIM_W": "\033[2;37m",
    "BOLD_BU": "\033[1;34m",
    "BOLD_G": "\033[1;32m",
    "BOLD_R": "\033[1;31m",
    "BOLD_Y": "\033[1;33m",
    "BOLD_C": "\033[1;36m",
    "BOLD_M": "\033[1;35m",
    "ORANGE": "\033[38;5;208m",
    "BOLD_ORANGE": "\033[1;38;5;208m",
}

BOX = {
    "TL": "\u256d", "TR": "\u256e", "BL": "\u2570", "BR": "\u256f",
    "H":  "\u2500", "V":  "\u2502", "ML": "\u251c", "MR": "\u2524",
    "MT": "\u252c", "MB": "\u2534", "X":  "\u253c",
}

CONNECTION: Optional[obd.OBD] = None
_terminal_width = shutil.get_terminal_size((80, 24)).columns
obd.logger.setLevel(logging.WARNING)


def p(text: str, color: str = "", end: str = "\n"):
    print(f"{color}{text}{C['RST']}", end=end)


def clear_screen():
    print(C['CLR'], end="")


def _box_line(width: int, left: str, fill: str, right: str) -> str:
    inner = fill * (width - 2)
    return f"  {left}{inner}{right}"


def _box_content_line(text: str, width: int, color: str = "") -> str:
    plain_len = len(text.replace("\033[", "").replace("[0m", "").replace("[1m", "").replace("[2m", ""))
    padding = max(0, width - 2 - plain_len)
    inner = text + " " * padding
    return f"  {BOX['V']}{inner}{BOX['V']}"


def _box_text(text: str, width: int, color: str = "", align: str = "left") -> str:
    stripped = text
    for code in [C['RST'], C['B'], C['D'], C['I'], C['U'], C['G'], C['R'], C['Y'], C['BU'], C['M'], C['C'], C['W'], C['BOLD_W'], C['BOLD_G'], C['BOLD_R'], C['BOLD_Y'], C['BOLD_C'], C['BOLD_BU'], C['BOLD_M'], C['DIM_W'], C['ORANGE'], C['BOLD_ORANGE']]:
        stripped = stripped.replace(code, "")
    visible_len = len(stripped)
    inner_w = width - 2
    if align == "center":
        left_pad = max(0, (inner_w - visible_len) // 2)
        right_pad = max(0, inner_w - visible_len - left_pad)
    elif align == "right":
        left_pad = max(0, inner_w - visible_len)
        right_pad = 0
    else:
        left_pad = 0
        right_pad = max(0, inner_w - visible_len)
    return f"  {BOX['V']}{color}{' ' * left_pad}{text}{' ' * right_pad}{C['RST']}{BOX['V']}"


def _box_top(width: int) -> str:
    return _box_line(width, BOX['TL'], BOX['H'], BOX['TR'])


def _box_bottom(width: int) -> str:
    return _box_line(width, BOX['BL'], BOX['H'], BOX['BR'])


def _box_mid(width: int) -> str:
    return _box_line(width, BOX['ML'], BOX['H'], BOX['MR'])


def _box_separator(width: int) -> str:
    return _box_line(width, BOX['ML'], BOX['H'], BOX['MR'])


def get_width(min_w: int = 60) -> int:
    return max(min_w, min(_terminal_width - 4, 80))


if os.name == 'nt':
    import msvcrt

    def get_key() -> str:
        ch = msvcrt.getwch()
        if ch == '\xe0':
            n = msvcrt.getwch()
            return {'H': 'UP', 'P': 'DOWN', 'M': 'RIGHT', 'K': 'LEFT'}.get(n, 'ESC')
        if ch == '\x1b':
            return 'ESC'
        if ch in ('\r',):
            return 'ENTER'
        return ch
else:
    import termios, tty

    def get_key() -> str:
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
        if ch == '\x1b':
            n1 = sys.stdin.read(1)
            if n1 == '[':
                n2 = sys.stdin.read(1)
                return {'A': 'UP', 'B': 'DOWN', 'C': 'RIGHT', 'D': 'LEFT'}.get(n2, 'ESC')
            return 'ESC'
        if ch in ('\r', '\n'):
            return 'ENTER'
        return ch


def banner_lines() -> list:
    return [
        f"{C['BOLD_ORANGE']} _____               ___  ____  ____  ____                  {C['RST']}",
        f"{C['BOLD_ORANGE']}|  ___| __ ___  ___ / _ \\| __ )|  _ \\/ ___|  ___ __ _ _ __  {C['RST']}",
        f"{C['BOLD_ORANGE']}| |_ | '__/ _ \\/ _ \\ | | |  _ \\| | | \\___ \\ / __/ _` | '_ \\ {C['RST']}",
        f"{C['BOLD_ORANGE']}|  _|| | |  __/  __/ |_| | |_) | |_| |___) | (_| (_| | | | |{C['RST']}",
        f"{C['BOLD_ORANGE']}|_|  |_|  \\___|\\___|\\___/|____/|____/|____/ \\___\\__,_|_| |_|{C['RST']}",
    ]


def banner_with_tagline() -> str:
    w = get_width()
    lines = banner_lines()
    tagline = f"v{VERSION}  \u2022  Professional OBD-II Vehicle Scanner"
    stripped_tag = tagline
    left = (w - len(stripped_tag)) // 2
    centered = " " * max(0, left) + f"{C['D']}{tagline}{C['RST']}"
    return "\n".join(lines) + "\n" + centered


def status_line() -> str:
    w = get_width()
    if CONNECTION is None:
        left = f" {C['BOLD_R']}\u2717  NOT CONNECTED{C['RST']}"
        right = f"{C['D']}FreeOBDScan v{VERSION}{C['RST']} "
    else:
        s = CONNECTION.status()
        color_map = {
            OBDStatus.CAR_CONNECTED: (C['BOLD_G'], "\u2713  CAR CONNECTED"),
            OBDStatus.OBD_CONNECTED: (C['BOLD_Y'], "\u25cf  OBD CONNECTED"),
            OBDStatus.ELM_CONNECTED: (C['BOLD_BU'], "\u25cb  ELM ONLY"),
        }
        color, label = color_map.get(s, (C['BOLD_R'], "\u2717  DISCONNECTED"))
        port = CONNECTION.port_name() or "?"
        left = f" {color}{label}{C['RST']}  {C['D']}\u2502{C['RST']}  {port}"
        right = f"{C['D']}FreeOBDScan v{VERSION}{C['RST']} "
    padding = w - len(left.replace("\033[", "").replace("[0m", "").replace("[1m", "").replace("[2m", "")) - len(right.replace("\033[", "").replace("[0m", "").replace("[1m", "").replace("[2m", ""))
    return f"  {left}{' ' * max(1, padding)}{right}"


def footer_line() -> str:
    w = get_width()
    hints = "\u2191\u2193 navigate  \u25b6 select  \u232b back  q quit"
    stripped = hints
    left = (w - len(stripped)) // 2
    return f"  {C['D']}{' ' * max(0, left)}{hints}{C['RST']}"


def render_menu(title: str, options: list, selected: int, status: str):
    global _terminal_width
    _terminal_width = shutil.get_terminal_size((80, 24)).columns
    w = get_width()
    clear_screen()
    print(banner_with_tagline())
    print()
    print(status)
    print()
    print(_box_top(w))
    title_text = f" {title} "
    print(_box_text(title_text, w, C['B'], "center"))
    print(_box_separator(w))
    skip_next = False
    for i, (label, _) in enumerate(options):
        if skip_next:
            skip_next = False
            continue
        if label.startswith("\u2500"):
            sep_label = label.strip("\u2500 ")
            if sep_label:
                print(_box_text(f" {C['D']}\u2500 {sep_label} {C['RST']}", w, "", "left"))
            else:
                print(_box_mid(w))
            continue
        if i == selected:
            num = f"{i + 1:2d}"
            stripped_label = f"  {num}.  {label}"
            inner_w = w - 2
            pad = max(0, inner_w - len(stripped_label))
            text = f" \u25b6  {num}.  {label}" + " " * pad
            print(f"  {BOX['V']}\033[44m\033[1;37m{text}\033[0m{BOX['V']}")
        else:
            num = f"{C['D']}{i + 1:2d}{C['RST']}"
            print(_box_text(f"     {num}.  {label}", w, "", "left"))
    print(_box_bottom(w))
    print()
    print(footer_line())


def navigate_menu(title: str, options: list, status: str = "") -> Optional[int]:
    if not status:
        status = status_line()
    selected = 0
    render_menu(title, options, selected, status)
    while True:
        key = get_key()
        if key == 'UP':
            selected = (selected - 1) % len(options)
            render_menu(title, options, selected, status)
        elif key == 'DOWN':
            selected = (selected + 1) % len(options)
            render_menu(title, options, selected, status)
        elif key == 'ENTER':
            return selected
        elif key == 'ESC' or key == 'q' or key == 'Q':
            return None


def wait_for_key(msg: str = "Press Enter to continue..."):
    w = get_width()
    print()
    print(_box_top(w))
    print(_box_text(f" {C['D']}{msg}{C['RST']}", w, "", "center"))
    print(_box_bottom(w))
    while True:
        k = get_key()
        if k == 'ENTER' or k == 'ESC':
            break


def confirm_action(prompt: str) -> bool:
    w = get_width()
    print()
    print(_box_top(w))
    print(_box_text(f" {C['BOLD_Y']}\u26a0  {prompt}{C['RST']}", w, "", "left"))
    print(_box_text(f"   {C['D']}Press [Y]es to confirm, [N]o to cancel{C['RST']}", w, "", "left"))
    print(_box_bottom(w))
    while True:
        k = get_key()
        if k == 'y' or k == 'Y':
            return True
        if k == 'n' or k == 'N' or k == 'ENTER' or k == 'ESC':
            return False


def query_safe(cmd, force: bool = False) -> obd.OBDResponse:
    if CONNECTION is None:
        return obd.OBDResponse(cmd)
    try:
        return CONNECTION.query(cmd, force=force)
    except Exception as e:
        p(f"  Query error: {e}", C['R'])
        return obd.OBDResponse(cmd)


def show_info_screen(title: str, lines: list, subtitle: str = ""):
    w = get_width()
    clear_screen()
    print(banner_with_tagline())
    print()
    print(status_line())
    print()
    print(_box_top(w))
    print(_box_text(f" {title}", w, C['B'], "center"))
    if subtitle:
        print(_box_text(f" {C['D']}{subtitle}{C['RST']}", w, "", "center"))
    print(_box_separator(w))
    for line in lines:
        print(_box_content_line(line, w))
    print(_box_bottom(w))
    wait_for_key()


def show_loading(message: str, duration: float = 1.5):
    frames = ["\u25d4", "\u25d1", "\u25d5", "\u25d0"]
    end_time = time.time() + duration
    i = 0
    sys.stdout.write(f"\r  {C['D']}{frames[i % len(frames)]}{C['RST']}  {message}")
    sys.stdout.flush()
    while time.time() < end_time:
        time.sleep(0.12)
        i += 1
        sys.stdout.write(f"\r  {C['C']}{frames[i % len(frames)]}{C['RST']}  {message}")
        sys.stdout.flush()
    sys.stdout.write(f"\r  {C['BOLD_G']}\u2713{C['RST']}  {message}{' ' * 10}")
    sys.stdout.write("\r\033[K")
    sys.stdout.flush()


def connect_auto():
    global CONNECTION
    print(f"\n  {C['C']}Searching for OBD-II adapters...{C['RST']}")
    show_loading("Scanning for ELM327 adapters", 2.0)
    CONNECTION = obd.OBD()
    s = CONNECTION.status()
    if s == OBDStatus.CAR_CONNECTED:
        p(f"  {C['BOLD_G']}\u2713 Connected{C['RST']} via {C['B']}{CONNECTION.port_name()}{C['RST']}", end="\n")
        p(f"  {C['D']}Protocol: {CONNECTION.protocol_name()}{C['RST']}")
    elif s == OBDStatus.ELM_CONNECTED:
        p(f"  {C['BOLD_Y']}\u25cf ELM327 found on {CONNECTION.port_name()} — no vehicle detected{C['RST']}")
        p(f"  {C['D']}Turn ignition ON and try again{C['RST']}")
    elif s == OBDStatus.OBD_CONNECTED:
        p(f"  {C['BOLD_Y']}\u25cf OBD port on {CONNECTION.port_name()} — ignition may be off{C['RST']}")
    else:
        p(f"  {C['BOLD_R']}\u2717 No adapter found{C['RST']}")
        p(f"  {C['D']}Ensure your ELM327 is paired and powered on{C['RST']}")


def connect_scan_all():
    global CONNECTION
    ports = obd.scan_serial()
    if not ports:
        p(f"  {C['D']}No serial ports detected. Falling back to auto-detect...{C['RST']}")
        connect_auto()
        return
    print(f"  {C['C']}\u25b8 Found {len(ports)} serial port(s):{C['RST']}")
    for port in ports:
        print(f"    {C['D']}\u25b8 {port}{C['RST']}  ", end="", flush=True)
        try:
            conn = obd.OBD(portstr=port)
            s = conn.status()
            if s == OBDStatus.CAR_CONNECTED:
                print(f"{C['BOLD_G']}\u2713 CAR CONNECTED{C['RST']}")
                p(f"      {C['D']}Protocol: {conn.protocol_name()}{C['RST']}")
                CONNECTION = conn
                return
            elif s == OBDStatus.ELM_CONNECTED:
                print(f"{C['BOLD_BU']}\u25cb ELM FOUND{C['RST']}")
            elif s == OBDStatus.OBD_CONNECTED:
                print(f"{C['BOLD_Y']}\u25cf OBD PORT{C['RST']}")
            else:
                print(f"{C['BOLD_R']}\u2717 FAILED{C['RST']}")
                conn.close()
        except Exception as e:
            print(f"{C['BOLD_R']}\u2717 ERROR: {e}{C['RST']}")
    p(f"\n  {C['R']}No working connection found.{C['RST']}")


def connect_custom_port():
    global CONNECTION
    print(f"\n  {C['D']}Enter port path (e.g. /dev/ttyUSB0 or COM3):{C['RST']}")
    print(f"  {C['C']}\u25b8 {C['RST']}", end="", flush=True)
    port = input().strip()
    if not port:
        return
    show_loading(f"Connecting to {port}", 1.5)
    CONNECTION = obd.OBD(portstr=port)
    s = CONNECTION.status()
    if s == OBDStatus.CAR_CONNECTED:
        p(f"  {C['BOLD_G']}\u2713 Connected{C['RST']} — {CONNECTION.protocol_name()}")
    else:
        p(f"  {C['BOLD_Y']}\u25cf Status: {s}{C['RST']}")


def dtc_scan_stored():
    show_loading("Querying stored DTCs (Mode 03)", 1.0)
    r = query_safe(obd.commands.GET_DTC)
    if r.is_null() or not r.value:
        show_info_screen("Stored DTCs", [f"{C['BOLD_G']}\u2713 No stored DTCs found — system clean{C['RST']}"])
    else:
        lines = [f"{C['BOLD_Y']}\u25cf Found {len(r.value)} stored DTC(s):{C['RST']}", ""]
        for code, desc in r.value:
            lines.append(f"  {C['BOLD_R']}{code}{C['RST']}   {C['D']}{desc}{C['RST']}")
        show_info_screen("Stored DTCs", lines, f"{len(r.value)} fault(s) detected")


def dtc_scan_pending():
    show_loading("Querying pending DTCs (Mode 07)", 1.0)
    r = query_safe(obd.commands.GET_CURRENT_DTC)
    if r.is_null() or not r.value:
        show_info_screen("Pending DTCs", [f"{C['BOLD_G']}\u2713 No pending DTCs found{C['RST']}"])
    else:
        lines = [f"{C['BOLD_Y']}\u25cf Found {len(r.value)} pending DTC(s):{C['RST']}", ""]
        for code, desc in r.value:
            lines.append(f"  {C['BOLD_R']}{code}{C['RST']}   {C['D']}{desc}{C['RST']}")
        show_info_screen("Pending DTCs", lines, f"{len(r.value)} pending fault(s)")


def dtc_freeze_frame():
    show_loading("Reading freeze frame data", 1.0)
    r = query_safe(obd.commands.FREEZE_DTC)
    if r.is_null() or r.value is None:
        show_info_screen("Freeze Frame", [f"{C['Y']}No freeze frame data available{C['RST']}"])
    else:
        code, desc = r.value
        show_info_screen("Freeze Frame DTC", [
            f"  {C['D']}Trigger Code:{C['RST']}  {C['BOLD_R']}{code}{C['RST']}",
            f"  {C['D']}Description:{C['RST']}  {desc}",
        ])


def dtc_clear():
    global _terminal_width
    _terminal_width = shutil.get_terminal_size((80, 24)).columns
    w = get_width()
    clear_screen()
    print(banner_with_tagline())
    print()
    print(status_line())
    print()
    print(_box_top(w))
    print(_box_text(" Clear All DTCs (Mode 04) ", w, C['B'], "center"))
    print(_box_separator(w))
    print(_box_text(f" {C['BOLD_Y']}\u26a0  WARNING: Clearing codes resets readiness monitors{C['RST']}", w, "", "left"))
    print(_box_text(f" {C['D']}This action is irreversible for this session{C['RST']}", w, "", "left"))
    print(_box_bottom(w))
    if not confirm_action("  Clear ALL DTCs? (y/n): "):
        return
    if CONNECTION is None:
        show_info_screen("Clear DTCs", [f"{C['BOLD_R']}\u2717 Not connected{C['RST']}"])
        return

    print()
    steps = [
        ("Step 1/4: Standard clear via library", _try_clear_via_query),
        ("Step 2/4: Repeated burst clear (5x)", None),
        ("Step 3/4: Raw ELM327 CAN header method", _raw_clear_can_headers),
        ("Step 4/4: Protocol reset + clear", _raw_clear_with_proto_reset),
    ]

    for step_label, step_fn in steps:
        print(f"  {C['BOLD_C']}\u25b8 {step_label}{C['RST']}")
        if step_fn:
            show_loading(step_label, 1.0)
            step_fn()
        else:
            show_loading(step_label, 1.2)
            for i in range(5):
                try:
                    CONNECTION.query(obd.commands.CLEAR_DTC, force=True)
                except Exception:
                    pass
                time.sleep(0.3)

        verify = CONNECTION.query(obd.commands.GET_DTC)
        if verify.is_null() or not verify.value:
            print(f"  {C['BOLD_G']}  \u2713 Codes cleared successfully{C['RST']}")
            wait_for_key()
            return
        print(f"  {C['BOLD_R']}  \u2717 Still present ({len(verify.value)} DTCs){C['RST']}")

    print()
    print(_box_top(w))
    print(_box_text(f" {C['BOLD_R']}\u2717 All methods exhausted{C['RST']}", w, "", "center"))
    print(_box_separator(w))
    tips = [
        "Turn ignition OFF, wait 10s, then ON and retry",
        "Some cheap ELM327 adapters physically cannot clear",
        "Try with engine running vs ignition-only mode",
        "A mechanic's scanner may use specific CAN arbitration IDs",
    ]
    for tip in tips:
        print(_box_text(f"   {C['C']}\u2022{C['RST']}  {tip}", w, "", "left"))
    print(_box_bottom(w))
    wait_for_key()


def _try_clear_via_query():
    try:
        r = CONNECTION.query(obd.commands.CLEAR_DTC, force=True)
        if r.is_null():
            print(f"    {C['D']}Response: null (no confirmation){C['RST']}")
        else:
            print(f"    {C['D']}Response received{C['RST']}")
    except Exception as e:
        print(f"    {C['R']}{e}{C['RST']}")


def _raw_clear_can_headers():
    elm = getattr(CONNECTION, 'interface', None)
    if elm is None:
        print(f"    {C['R']}Cannot access ELM327 interface{C['RST']}")
        return

    headers = [
        b"7DF", b"7E0", b"7E1", b"7E2", b"7E3",
        b"7E4", b"7E5", b"7E6", b"7E7",
    ]

    for hdr in headers:
        try:
            elm.send_and_parse(b"AT SH " + hdr + b" ")
            elm.send_and_parse(b"04")
        except Exception:
            pass
        print(f"    {C['D']}\u25b8 Header {hdr.decode()}{C['RST']}")

    try:
        elm.send_and_parse(b"AT SH")
    except Exception:
        pass


def _raw_clear_with_proto_reset():
    elm = getattr(CONNECTION, 'interface', None)
    if elm is None:
        return

    try:
        elm.send_and_parse(b"AT RST")
    except Exception:
        pass
    time.sleep(1)

    try:
        elm.send_and_parse(b"AT SP 0")
    except Exception:
        pass
    time.sleep(1)

    for _ in range(3):
        try:
            elm.send_and_parse(b"04")
        except Exception:
            pass


def dtc_status():
    show_loading("Reading MIL and readiness status", 1.0)
    r = query_safe(obd.commands.STATUS)
    if r.is_null():
        show_info_screen("MIL Status", [f"{C['R']}Status unavailable{C['RST']}"])
        return
    s = r.value
    mil = f"{C['BOLD_R']}\u25cf ON{C['RST']}" if s.MIL else f"{C['BOLD_G']}\u25cb OFF{C['RST']}"
    lines = [
        f"  {C['D']}Check Engine Light (MIL):{C['RST']}  {mil}",
        f"  {C['D']}Stored DTC Count:{C['RST']}         {C['B']}{s.DTC_count}{C['RST']}",
        f"  {C['D']}Ignition Type:{C['RST']}            {s.ignition_type}",
        "",
        f"  {C['D']}Readiness Monitors:{C['RST']}",
    ]
    for name in dir(s):
        if name.isupper():
            t = getattr(s, name, None)
            if hasattr(t, 'available'):
                avail = f"{C['BOLD_G']}\u2713{C['RST']}" if t.available else f"{C['D']}\u2717{C['RST']}"
                comp = f"{C['BOLD_G']}PASS{C['RST']}" if t.complete else f"{C['BOLD_Y']}INC{C['RST']}"
                lines.append(f"    {avail}  {name:30s} {comp}")
    show_info_screen("MIL & Readiness Status", lines)


def dtc_list_known():
    try:
        from obd.codes import DTC
    except ImportError:
        show_info_screen("DTC Definitions", [f"{C['R']}Database not available{C['RST']}"])
        return
    codes_list = list(DTC.items())
    page_size = 15
    total = len(codes_list)
    page = 0
    while page * page_size < total:
        start = page * page_size
        end = min(start + page_size, total)
        total_pages = (total + page_size - 1) // page_size
        lines = [f"  {C['D']}\u2630 {total} codes in database  \u2022  Page {page + 1}/{total_pages}{C['RST']}", ""]
        for code, desc in codes_list[start:end]:
            lines.append(f"  {C['B']}{code}{C['RST']}  {C['D']}{desc}{C['RST']}")
        if end < total:
            lines.append("")
            lines.append(f"  {C['D']}\u25b8 Enter for next page  \u2022  Esc to exit{C['RST']}")
        show_info_screen("DTC Definitions", lines)
        if end >= total:
            break
        page += 1
        if page * page_size >= total:
            break


def menu_dtc():
    opts = [
        ("Scan Stored DTCs (Mode 03)", dtc_scan_stored),
        ("Scan Pending DTCs (Mode 07)", dtc_scan_pending),
        ("Freeze Frame DTC", dtc_freeze_frame),
        ("Clear All DTCs (Mode 04)", dtc_clear),
        ("Check MIL / Readiness Status", dtc_status),
        ("List Known DTC Definitions", dtc_list_known),
    ]
    while True:
        idx = navigate_menu("Diagnostic Trouble Codes", opts)
        if idx is None:
            break
        opts[idx][1]()


def show_sensor_group(group_name: str, sensors: list):
    global _terminal_width
    _terminal_width = shutil.get_terminal_size((80, 24)).columns
    w = get_width()
    clear_screen()
    print(banner_with_tagline())
    print()
    print(status_line())
    print()
    print(_box_top(w))
    print(_box_text(f" {group_name} ", w, C['B'], "center"))
    print(_box_separator(w))
    for label, cmd in sensors:
        if cmd is None:
            print(_box_text(f" {label:24s}   {C['D']}\u2014{C['RST']}", w, "", "left"))
            continue
        supported = CONNECTION.supports(cmd) if CONNECTION else False
        if not supported:
            print(_box_text(f" {C['D']}{label:24s}   N/S{C['RST']}", w, "", "left"))
            continue
        r = query_safe(cmd)
        if r.is_null():
            val_text = f"{C['R']}\u2014\u2014\u2014{C['RST']}"
        else:
            val = r.value
            if hasattr(val, 'magnitude'):
                m = val.magnitude
                u = str(val.units)
                display = f"{m:.1f} {u}" if isinstance(m, float) else f"{m} {u}"
            else:
                display = str(val)
            val_text = f"{C['BOLD_W']}{display}{C['RST']}"
        print(_box_text(f" {label:24s}   {val_text}", w, "", "left"))
    print(_box_bottom(w))
    wait_for_key()


def dashboard_multi():
    global _terminal_width
    dash = [
        ("Engine RPM", obd.commands.RPM, "rpm"),
        ("Vehicle Speed", obd.commands.SPEED, ""),
        ("Coolant Temp", obd.commands.COOLANT_TEMP, ""),
        ("Engine Load", obd.commands.ENGINE_LOAD, ""),
        ("Throttle Pos", obd.commands.THROTTLE_POS, ""),
        ("Fuel Level", obd.commands.FUEL_LEVEL, ""),
        ("Intake Temp", obd.commands.INTAKE_TEMP, ""),
        ("MAF Airflow", obd.commands.MAF, ""),
        ("Fuel Rate", obd.commands.FUEL_RATE, ""),
    ]
    try:
        while True:
            _terminal_width = shutil.get_terminal_size((80, 24)).columns
            w = get_width()
            clear_screen()
            print(banner_with_tagline())
            print()
            print(status_line())
            print()
            print(_box_top(w))
            print(_box_text(" Real-time Dashboard ", w, C['B'], "center"))
            print(_box_text(f" {C['D']}Refreshing every 0.5s \u2022 Press Esc to exit{C['RST']}", w, "", "center"))
            print(_box_separator(w))
            for label, cmd, unit_hint in dash:
                if not CONNECTION or not CONNECTION.supports(cmd):
                    val_text = f"{C['D']}\u2014 N/S {C['RST']}"
                else:
                    r = query_safe(cmd)
                    if r.is_null():
                        val_text = f"{C['R']}\u2014\u2014\u2014{C['RST']}"
                    else:
                        val = r.value
                        if hasattr(val, 'magnitude'):
                            m = val.magnitude
                            u = str(val.units)
                            if isinstance(m, float):
                                if abs(m) >= 1000:
                                    display = f"{m:,.0f} {u}"
                                else:
                                    display = f"{m:.1f} {u}"
                            else:
                                display = f"{m} {u}"
                        else:
                            display = str(val)
                        if isinstance(val, (int, float)) or (hasattr(val, 'magnitude') and isinstance(val.magnitude, (int, float))):
                            val_text = f"{C['BOLD_W']}{display:>12s}{C['RST']}"
                        else:
                            val_text = f"{C['BOLD_W']}{display}{C['RST']}"
                print(_box_text(f"  {label:18s}  {val_text}", w, "", "left"))
            print(_box_bottom(w))
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass


def menu_live_data():
    sensor_groups = {
        "Engine": [
            ("RPM", obd.commands.RPM),
            ("Engine Load", obd.commands.ENGINE_LOAD),
            ("Throttle Position", obd.commands.THROTTLE_POS),
            ("Absolute Load", obd.commands.ABSOLUTE_LOAD),
            ("Run Time", obd.commands.RUN_TIME),
            ("Fuel Rate", obd.commands.FUEL_RATE),
        ],
        "Temperatures": [
            ("Coolant Temp", obd.commands.COOLANT_TEMP),
            ("Intake Air Temp", obd.commands.INTAKE_TEMP),
            ("Oil Temp", obd.commands.OIL_TEMP),
            ("Ambient Air Temp", obd.commands.AMBIANT_AIR_TEMP),
            ("Catalyst B1S1", obd.commands.CATALYST_TEMP_B1S1),
            ("Catalyst B2S1", obd.commands.CATALYST_TEMP_B2S1),
        ],
        "Fuel System": [
            ("Fuel Level", obd.commands.FUEL_LEVEL),
            ("Fuel Pressure", obd.commands.FUEL_PRESSURE),
            ("Fuel Type", obd.commands.FUEL_TYPE),
            ("Ethanol %", obd.commands.ETHANOL_PERCENT),
            ("Short FT B1", obd.commands.SHORT_FUEL_TRIM_1),
            ("Long FT B1", obd.commands.LONG_FUEL_TRIM_1),
            ("Short FT B2", obd.commands.SHORT_FUEL_TRIM_2),
            ("Long FT B2", obd.commands.LONG_FUEL_TRIM_2),
            ("Fuel Rail Vac", obd.commands.FUEL_RAIL_PRESSURE_VAC),
            ("Fuel Rail Direct", obd.commands.FUEL_RAIL_PRESSURE_DIRECT),
            ("Fuel Inject Timing", obd.commands.FUEL_INJECT_TIMING),
        ],
        "Air & Intake": [
            ("MAF", obd.commands.MAF),
            ("Intake Pressure", obd.commands.INTAKE_PRESSURE),
            ("Barometric Pressure", obd.commands.BAROMETRIC_PRESSURE),
            ("Commanded EGR", obd.commands.COMMANDED_EGR),
            ("EGR Error", obd.commands.EGR_ERROR),
            ("Evap Purge", obd.commands.EVAPORATIVE_PURGE),
        ],
        "Speed & Timing": [
            ("Speed", obd.commands.SPEED),
            ("Timing Advance", obd.commands.TIMING_ADVANCE),
            ("Relative Throttle", obd.commands.RELATIVE_THROTTLE_POS),
            ("Throttle B", obd.commands.THROTTLE_POS_B),
            ("Throttle C", obd.commands.THROTTLE_POS_C),
            ("Accel Pos D", obd.commands.ACCELERATOR_POS_D),
            ("Accel Pos E", obd.commands.ACCELERATOR_POS_E),
            ("Throttle Actuator", obd.commands.THROTTLE_ACTUATOR),
        ],
        "Electrical": [
            ("Control Module Voltage", obd.commands.CONTROL_MODULE_VOLTAGE),
            ("Hybrid Battery %", obd.commands.HYBRID_BATTERY_REMAINING),
            ("O2 B1S1", obd.commands.O2_B1S1),
            ("O2 B1S2", obd.commands.O2_B1S2),
        ],
        "Odometer": [
            ("Dist w/ MIL", obd.commands.DISTANCE_W_MIL),
            ("Dist since DTC Clear", obd.commands.DISTANCE_SINCE_DTC_CLEAR),
            ("Warmups since Clear", obd.commands.WARMUPS_SINCE_DTC_CLEAR),
            ("Time since DTC Clear", obd.commands.TIME_SINCE_DTC_CLEARED),
            ("Run Time w/ MIL", obd.commands.RUN_TIME_MIL),
        ],
    }
    names = list(sensor_groups.keys())
    while True:
        opts = [(n, lambda n=n: show_sensor_group(n, sensor_groups[n])) for n in names]
        opts.append(("\u2500  Real-time Dashboard (multi-gauge)  \u2500", dashboard_multi))
        idx = navigate_menu("Live Sensor Data", opts)
        if idx is None:
            break
        opts[idx][1]()


def show_vin():
    show_loading("Reading VIN", 1.0)
    r = query_safe(obd.commands.VIN)
    if r.is_null():
        show_info_screen("VIN", [f"{C['Y']}VIN not available{C['RST']}"])
    else:
        show_info_screen("Vehicle Identification Number", [f"  {C['BOLD_G']}{r.value}{C['RST']}"])


def show_calibration():
    show_loading("Reading Calibration ID", 1.0)
    r = query_safe(obd.commands.CALIBRATION_ID)
    if r.is_null():
        show_info_screen("Calibration ID", [f"{C['Y']}Not available{C['RST']}"])
    else:
        show_info_screen("Calibration ID", [f"  {C['BOLD_G']}{r.value}{C['RST']}"])


def show_cvn():
    show_loading("Reading CVN", 1.0)
    r = query_safe(obd.commands.CVN)
    if r.is_null():
        show_info_screen("CVN", [f"{C['Y']}CVN not available{C['RST']}"])
    else:
        show_info_screen("Calibration Verification Numbers", [f"  {C['BOLD_G']}{r.value}{C['RST']}"])


def show_compliance():
    show_loading("Reading OBD compliance", 1.0)
    r = query_safe(obd.commands.OBD_COMPLIANCE)
    if r.is_null():
        show_info_screen("OBD Compliance", [f"{C['Y']}Not available{C['RST']}"])
    else:
        show_info_screen("OBD Compliance", [f"  {C['BOLD_G']}{r.value}{C['RST']}"])


def show_fuel_type():
    show_loading("Reading fuel type", 1.0)
    r = query_safe(obd.commands.FUEL_TYPE)
    if r.is_null():
        show_info_screen("Fuel Type", [f"{C['Y']}Not available{C['RST']}"])
    else:
        show_info_screen("Fuel Type", [f"  {C['BOLD_G']}{r.value}{C['RST']}"])


def show_elm_version():
    show_loading("Reading ELM327 firmware", 1.0)
    r = query_safe(obd.commands.ELM_VERSION)
    if r.is_null():
        show_info_screen("ELM327 Version", [f"{C['Y']}Not available{C['RST']}"])
    else:
        show_info_screen("ELM327 Firmware Version", [f"  {C['BOLD_G']}{r.value}{C['RST']}"])


def show_elm_voltage():
    show_loading("Reading adapter voltage", 1.0)
    r = query_safe(obd.commands.ELM_VOLTAGE)
    if r.is_null():
        show_info_screen("Adapter Voltage", [f"{C['Y']}Not available{C['RST']}"])
    else:
        show_info_screen("Adapter Voltage", [f"  {C['BOLD_G']}{r.value}{C['RST']}"])


def show_connection_details():
    if not CONNECTION:
        show_info_screen("Connection Details", [f"{C['BOLD_R']}\u2717 Not connected{C['RST']}"])
        return
    show_info_screen("Connection Details", [
        f"  {C['D']}Status:{C['RST']}        {CONNECTION.status()}",
        f"  {C['D']}Port:{C['RST']}          {CONNECTION.port_name()}",
        f"  {C['D']}Protocol Name:{C['RST']} {CONNECTION.protocol_name()}",
        f"  {C['D']}Protocol ID:{C['RST']}   {CONNECTION.protocol_id()}",
    ])


def show_supported_commands():
    if not CONNECTION:
        show_info_screen("Supported Commands", [f"{C['BOLD_R']}\u2717 Not connected{C['RST']}"])
        return
    show_loading("Enumerating supported commands", 1.5)
    supported = []
    not_supported = []
    for mode_list in obd.commands.modes:
        for cmd in mode_list:
            if cmd is None:
                continue
            try:
                (supported if CONNECTION.supports(cmd) else not_supported).append(cmd)
            except Exception:
                pass
    for cmd in obd.commands.__misc__:
        try:
            (supported if CONNECTION.supports(cmd) else not_supported).append(cmd)
        except Exception:
            pass
    lines = [
        f"  {C['BOLD_G']}\u2713 Supported:{C['RST']}   {len(supported):3d}  {C['D']}commands{C['RST']}",
        f"  {C['BOLD_R']}\u2717 Not supported:{C['RST']} {len(not_supported):3d}  {C['D']}commands{C['RST']}",
        "",
    ]
    for cmd in sorted(supported, key=lambda x: x.name):
        lines.append(f"    {C['BOLD_G']}\u2713{C['RST']}  {cmd.name:28s} {C['D']}{cmd.desc}{C['RST']}")
    show_info_screen("Supported Commands", lines, f"{len(supported)} supported out of {len(supported) + len(not_supported)}")


def menu_vehicle_info():
    opts = [
        ("Vehicle Identification Number (VIN)", show_vin),
        ("Calibration ID", show_calibration),
        ("Calibration Verification Numbers (CVN)", show_cvn),
        ("OBD Compliance Standard", show_compliance),
        ("Fuel Type", show_fuel_type),
        ("All Supported Commands", show_supported_commands),
    ]
    while True:
        idx = navigate_menu("Vehicle Information", opts)
        if idx is None:
            break
        opts[idx][1]()


def menu_elm():
    opts = [
        ("ELM327 Firmware Version", show_elm_version),
        ("Adapter Voltage", show_elm_voltage),
        ("Connection Details", show_connection_details),
    ]
    while True:
        idx = navigate_menu("ELM327 / Adapter Info", opts)
        if idx is None:
            break
        opts[idx][1]()


def format_monitor_value(val) -> str:
    if val is None:
        return f"{C['D']}\u2014{C['RST']}"
    inner = val.value if hasattr(val, 'value') else val
    if hasattr(inner, 'magnitude'):
        m = inner.magnitude
        u = str(inner.units)
        return f"{m:.2f} {u}" if isinstance(m, float) else f"{m} {u}"
    return str(inner)


def show_single_monitor(label: str, cmd):
    show_loading(f"Querying {label}", 1.0)
    r = query_safe(cmd)
    if r.is_null() or r.value is None:
        show_info_screen(label, [f"{C['Y']}Monitor data not available{C['RST']}"])
        return
    val = r.value
    lines = []
    for attr in sorted(dir(val)):
        if attr.startswith('_'):
            continue
        try:
            attr_val = getattr(val, attr)
        except Exception:
            continue
        if attr_val is None or callable(attr_val):
            continue
        if isinstance(attr_val, bool):
            display = f"{C['BOLD_G']}PASS{C['RST']}" if attr_val else f"{C['BOLD_R']}FAIL{C['RST']}"
        elif hasattr(attr_val, 'value') or hasattr(attr_val, 'magnitude'):
            display = format_monitor_value(attr_val)
        else:
            display = str(attr_val)
        lines.append(f"  {C['D']}{attr:25s}{C['RST']}  {display}")
    show_info_screen(label, lines)


def show_all_monitors(monitors: list):
    lines = []
    for label, cmd in monitors:
        r = query_safe(cmd)
        val = r.value if not r.is_null() else None
        if val is None:
            status = f"{C['D']}\u2014 N/A{C['RST']}"
        else:
            passed = getattr(val, 'passed', None)
            if passed is True:
                status = f"{C['BOLD_G']}\u2713 PASS{C['RST']}"
            elif passed is False:
                status = f"{C['BOLD_R']}\u2717 FAIL{C['RST']}"
            else:
                status = f"{C['BOLD_C']}\u25cf DATA{C['RST']}"
        lines.append(f"  {label:25s}  {status}")
    show_info_screen("All Monitors", lines)


def menu_monitor():
    monitors = [
        ("O2 Sensor B1S1", obd.commands.MONITOR_O2_B1S1),
        ("O2 Sensor B1S2", obd.commands.MONITOR_O2_B1S2),
        ("Catalyst B1", obd.commands.MONITOR_CATALYST_B1),
        ("Catalyst B2", obd.commands.MONITOR_CATALYST_B2),
        ("EGR B1", obd.commands.MONITOR_EGR_B1),
        ("VVT B1", obd.commands.MONITOR_VVT_B1),
        ("Misfire General", obd.commands.MONITOR_MISFIRE_GENERAL),
    ]
    while True:
        opts = [(l, lambda l=l, c=c: show_single_monitor(l, c)) for l, c in monitors]
        opts.append(("\u2500  View All Monitors  \u2500", lambda: show_all_monitors(monitors)))
        idx = navigate_menu("On-Board Monitors (Mode 06)", opts)
        if idx is None:
            break
        opts[idx][1]()


def menu_connection():
    global CONNECTION
    while True:
        opts = [
            ("Auto-connect (library auto-detect)", lambda: [CONNECTION and CONNECTION.close(), connect_auto(), wait_for_key()]),
            ("Scan all ports (try each)", lambda: [CONNECTION and CONNECTION.close(), connect_scan_all(), wait_for_key()]),
            ("Custom port (manual entry)", lambda: [CONNECTION and CONNECTION.close(), connect_custom_port(), wait_for_key()]),
            ("Show connection status", lambda: show_connection_details()),
            ("Disconnect", lambda: toggle_disconnect()),
        ]
        idx = navigate_menu("Connection Management", opts)
        if idx is None:
            break
        opts[idx][1]()


def toggle_disconnect():
    global CONNECTION
    if CONNECTION:
        show_loading("Disconnecting", 0.8)
        CONNECTION.close()
        CONNECTION = None
        p(f"\n  {C['BOLD_Y']}\u25cf Disconnected{C['RST']}")
        wait_for_key()
    else:
        p(f"\n  {C['D']}Not connected{C['RST']}")
        wait_for_key()


def main_menu():
    opts = [
        ("Diagnostic Trouble Codes", menu_dtc),
        ("Live Sensor Data", menu_live_data),
        ("Vehicle Information", menu_vehicle_info),
        ("On-Board Monitors (Mode 06)", menu_monitor),
        ("ELM327 / Adapter Info", menu_elm),
        ("Connection Management", menu_connection),
        ("Reconnect / Scan Ports", lambda: [CONNECTION and CONNECTION.close(), connect_scan_all(), wait_for_key()]),
        ("Exit", None),
    ]
    while True:
        idx = navigate_menu("MAIN MENU", opts)
        if idx is None or idx == len(opts) - 1:
            clear_screen()
            print()
            print(banner_with_tagline())
            print()
            print(f"  {C['D']}Thank you for using FreeOBDScan{C['RST']}")
            print(f"  {C['D']}https://github.com/alansmathew/FreeOBDScan{C['RST']}")
            print()
            if CONNECTION:
                CONNECTION.close()
            sys.exit(0)
        opts[idx][1]()


def signal_handler(sig, frame):
    print(f"\n\n  {C['BOLD_Y']}Shutting down...{C['RST']}")
    if CONNECTION:
        CONNECTION.close()
    sys.exit(0)


def main():
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    clear_screen()
    print(banner_with_tagline())
    print()
    show_loading("Initializing OBD-II Scanner", 1.5)
    connect_auto()
    time.sleep(0.5)
    main_menu()


if __name__ == "__main__":
    main()

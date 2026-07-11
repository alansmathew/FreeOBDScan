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
from typing import Optional, Callable, Any

import obd
from obd import OBDStatus

C = {
    "RST": "\033[0m",
    "B": "\033[1m",
    "D": "\033[2m",
    "BLK": "\033[30m",
    "R": "\033[31m",
    "G": "\033[32m",
    "Y": "\033[33m",
    "BU": "\033[34m",
    "M": "\033[35m",
    "C": "\033[36m",
    "W": "\033[37m",
    "BG_R": "\033[41m",
    "BG_G": "\033[42m",
    "BG_Y": "\033[43m",
    "BG_BU": "\033[44m",
    "BG_M": "\033[45m",
    "BG_C": "\033[46m",
    "BG_W": "\033[47m",
    "CLR": "\033[2J\033[H",
    "SAVE": "\033[s",
    "RESTORE": "\033[u",
}

CONNECTION: Optional[obd.OBD] = None
obd.logger.setLevel(logging.WARNING)


def p(text: str, color: str = "", end: str = "\n"):
    print(f"{color}{text}{C['RST']}", end=end)


def clear_screen():
    print(C['CLR'], end="")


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
        f"{C['B']}{C['BU']}   ____  ____  ____    _  ____  ____   __{C['RST']}",
        f"{C['B']}{C['BU']}  / __ \\/ __ \\/ __ \\  / |/ /  |/  / | / /{C['RST']}",
        f"{C['B']}{C['BU']} / / / / / / / / / / / /|   / /|_/ /  |/ /{C['RST']}",
        f"{C['B']}{C['BU']}/ /_/ / /_/ / /_/ / / / /| / /  / / /|  /{C['RST']}",
        f"{C['B']}{C['BU']}\\____/\\____/\\____/ /_/ |_/_/  /_/_/ |_/{C['RST']}",
        f"{C['G']}  Professional OBD-II Vehicle Scanner{C['RST']}",
    ]


def status_line() -> str:
    if CONNECTION is None:
        return f"  {C['R']}{C['B']}[ NOT CONNECTED ]{C['RST']}"
    s = CONNECTION.status()
    color_map = {
        OBDStatus.CAR_CONNECTED: C['G'],
        OBDStatus.OBD_CONNECTED: C['Y'],
        OBDStatus.ELM_CONNECTED: C['BU'],
    }
    color = color_map.get(s, C['R'])
    port = CONNECTION.port_name() or "?"
    return f"  {color}{C['B']}[ {s} @ {port} ]{C['RST']}"


def render_menu(title: str, options: list, selected: int, status: str):
    clear_screen()
    for line in banner_lines():
        print(line)
    print()
    print(status)
    print(f"\n  {C['B']}── {title} ──{C['RST']}\n")
    for i, (label, _) in enumerate(options):
        pointer = f"{C['C']}▶{C['RST']}" if i == selected else " "
        if label.startswith("──"):
            print(f"     {C['D']}{label}{C['RST']}")
        elif label.startswith("─ "):
            print(f"     {label}")
        else:
            print(f"  {pointer} {label}")
    print(f"\n  {C['D']}↑ ↓ navigate • Enter select • Esc back{C['RST']}")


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
        elif key == 'ESC':
            return None


def wait_for_key(msg: str = "Press Enter to continue..."):
    print(f"\n  {C['D']}{msg}{C['RST']}", end="", flush=True)
    while True:
        k = get_key()
        if k == 'ENTER' or k == 'ESC':
            break


def confirm_action(prompt: str) -> bool:
    print(f"\n  {C['Y']}{prompt}{C['RST']}", end="", flush=True)
    while True:
        k = get_key()
        if k == 'y' or k == 'Y':
            print(f" {C['G']}Yes{C['RST']}")
            return True
        if k == 'n' or k == 'N' or k == 'ENTER' or k == 'ESC':
            print(f" {C['D']}No{C['RST']}")
            return False


def query_safe(cmd, force: bool = False) -> obd.OBDResponse:
    if CONNECTION is None:
        return obd.OBDResponse(cmd)
    try:
        return CONNECTION.query(cmd, force=force)
    except Exception as e:
        p(f"  Query error: {e}", C['R'])
        return obd.OBDResponse(cmd)


def show_info_screen(title: str, lines: list):
    clear_screen()
    for line in banner_lines():
        print(line)
    print()
    print(status_line())
    print(f"\n  {C['B']}── {title} ──{C['RST']}\n")
    for line in lines:
        print(f"  {line}")
    wait_for_key()


def connect_auto():
    global CONNECTION
    p("  Scanning for OBD-II adapters...", C['Y'])
    CONNECTION = obd.OBD()
    s = CONNECTION.status()
    if s == OBDStatus.CAR_CONNECTED:
        p(f"  Connected to vehicle via {CONNECTION.port_name()}", C['G'])
        p(f"  Protocol: {CONNECTION.protocol_name()}", C['C'])
    elif s == OBDStatus.ELM_CONNECTED:
        p(f"  ELM327 found on {CONNECTION.port_name()}, but no vehicle detected", C['Y'])
    elif s == OBDStatus.OBD_CONNECTED:
        p(f"  OBD port detected on {CONNECTION.port_name()}, ignition may be off", C['Y'])
    else:
        p("  No adapter found.", C['R'])


def connect_scan_all():
    global CONNECTION
    ports = obd.scan_serial()
    if not ports:
        p("  No serial ports detected. Trying auto-detect...", C['Y'])
        connect_auto()
        return
    p(f"  Found {len(ports)} port(s): {', '.join(ports)}", C['C'])
    p("  Trying each port...\n", C['C'])
    for port in ports:
        print(f"    Trying {port} ... ", end="", flush=True)
        try:
            conn = obd.OBD(portstr=port)
            s = conn.status()
            if s == OBDStatus.CAR_CONNECTED:
                print(f"{C['G']}CAR CONNECTED ✓{C['RST']}")
                p(f"    Protocol: {conn.protocol_name()}", C['C'])
                CONNECTION = conn
                return
            elif s == OBDStatus.ELM_CONNECTED:
                print(f"{C['BU']}ELM FOUND (no vehicle){C['RST']}")
            elif s == OBDStatus.OBD_CONNECTED:
                print(f"{C['Y']}OBD PORT (ignition off?){C['RST']}")
            else:
                print(f"{C['R']}FAILED{C['RST']}")
                conn.close()
        except Exception as e:
            print(f"{C['R']}ERROR: {e}{C['RST']}")
    p("\n  No working connection found.", C['R'])


def connect_custom_port():
    global CONNECTION
    print(f"\n  Enter port path: {C['C']}", end="", flush=True)
    port = input().strip()
    print(C['RST'], end="")
    if not port:
        return
    CONNECTION = obd.OBD(portstr=port)
    s = CONNECTION.status()
    p(f"  Status: {s}", C['G'] if s == OBDStatus.CAR_CONNECTED else C['Y'])
    if s == OBDStatus.CAR_CONNECTED:
        p(f"  Protocol: {CONNECTION.protocol_name()}", C['C'])
    wait_for_key()


def dtc_scan_stored():
    r = query_safe(obd.commands.GET_DTC)
    if r.is_null() or not r.value:
        show_info_screen("Stored DTCs", [f"{C['G']}No stored DTCs found.{C['RST']}"])
    else:
        lines = [f"{C['Y']}Found {len(r.value)} DTC(s):{C['RST']}", ""]
        for code, desc in r.value:
            lines.append(f"  {C['B']}{code}{C['RST']}  {desc}")
        show_info_screen("Stored DTCs", lines)


def dtc_scan_pending():
    r = query_safe(obd.commands.GET_CURRENT_DTC)
    if r.is_null() or not r.value:
        show_info_screen("Pending DTCs", [f"{C['G']}No pending DTCs found.{C['RST']}"])
    else:
        lines = [f"{C['Y']}Found {len(r.value)} pending DTC(s):{C['RST']}", ""]
        for code, desc in r.value:
            lines.append(f"  {C['B']}{code}{C['RST']}  {desc}")
        show_info_screen("Pending DTCs", lines)


def dtc_freeze_frame():
    r = query_safe(obd.commands.FREEZE_DTC)
    if r.is_null() or r.value is None:
        show_info_screen("Freeze Frame", [f"{C['Y']}No freeze frame data available.{C['RST']}"])
    else:
        code, desc = r.value
        show_info_screen("Freeze Frame DTC", [
            f"  Trigger DTC: {C['B']}{code}{C['RST']}",
            f"  Description: {desc}",
        ])


def dtc_clear():
    clear_screen()
    for line in banner_lines():
        print(line)
    print()
    print(status_line())
    print(f"\n  {C['B']}── Clear DTCs ──{C['RST']}")
    print(f"\n  {C['Y']}{C['B']}⚠  WARNING:{C['RST']} {C['Y']}Clearing codes resets readiness monitors.{C['RST']}")
    if not confirm_action("  Clear ALL DTCs? (y/n): "):
        return
    if CONNECTION is None:
        show_info_screen("Clear DTCs", [f"{C['R']}Not connected.{C['RST']}"])
        return

    print(f"\n  {C['Y']}Step 1: Standard clear...{C['RST']}")
    _try_clear_via_query()

    verify = CONNECTION.query(obd.commands.GET_DTC)
    if verify.is_null() or not verify.value:
        print(f"\n  {C['G']}✓ Codes cleared.{C['RST']}")
        wait_for_key()
        return
    print(f"  {C['R']}Still present:{C['RST']}", [(c, d[:30]) for c, d in verify.value])

    print(f"\n  {C['Y']}Step 2: Repeated burst (5x)...{C['RST']}")
    for i in range(5):
        try:
            CONNECTION.query(obd.commands.CLEAR_DTC, force=True)
        except Exception:
            pass
        time.sleep(0.3)

    verify = CONNECTION.query(obd.commands.GET_DTC)
    if verify.is_null() or not verify.value:
        print(f"\n  {C['G']}✓ Codes cleared!{C['RST']}")
        wait_for_key()
        return

    print(f"\n  {C['Y']}Step 3: Raw ELM327 — try all CAN headers...{C['RST']}")
    _raw_clear_can_headers()

    verify = CONNECTION.query(obd.commands.GET_DTC)
    if verify.is_null() or not verify.value:
        print(f"\n  {C['G']}✓ Codes cleared via CAN header method!{C['RST']}")
        wait_for_key()
        return

    print(f"\n  {C['Y']}Step 4: Protocol reset + clear...{C['RST']}")
    _raw_clear_with_proto_reset()

    verify = CONNECTION.query(obd.commands.GET_DTC)
    if verify.is_null() or not verify.value:
        print(f"\n  {C['G']}✓ Codes cleared after protocol reset!{C['RST']}")
        wait_for_key()
        return

    print(f"\n  {C['R']}⚠ All methods exhausted. The ECU still won't clear.{C['RST']}")
    print(f"\n  {C['W']}Tips:{C['RST']}")
    print(f"    {C['C']}•{C['RST']} Turn ignition OFF, wait 10s, ON, try again")
    print(f"    {C['C']}•{C['RST']} Some cheap ELM327 adapters physically cannot clear codes")
    print(f"    {C['C']}•{C['RST']} Try with the engine running vs ignition-only")
    print(f"    {C['C']}•{C['RST']} The mechanic's tool likely sends mode 04 with specific CAN arbitration ID")
    wait_for_key()


def _try_clear_via_query():
    try:
        r = CONNECTION.query(obd.commands.CLEAR_DTC, force=True)
        print(f"  {C['D']}Sent, response: is_null={r.is_null()}{C['RST']}")
    except Exception as e:
        print(f"  {C['R']}{e}{C['RST']}")


def _raw_clear_can_headers():
    elm = getattr(CONNECTION, 'interface', None)
    if elm is None:
        print(f"  {C['R']}Can't access ELM327 driver{C['RST']}")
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
        print(f"  {C['D']}Tried header {hdr.decode()}{C['RST']}")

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
    r = query_safe(obd.commands.STATUS)
    if r.is_null():
        show_info_screen("MIL Status", [f"{C['R']}Status unavailable.{C['RST']}"])
        return
    s = r.value
    mil = f"{C['R']}ON{C['RST']}" if s.MIL else f"{C['G']}OFF{C['RST']}"
    lines = [
        f"  MIL (Check Engine): {mil}",
        f"  DTC Count:          {s.DTC_count}",
        f"  Ignition Type:      {s.ignition_type}",
    ]
    for name in dir(s):
        if name.isupper():
            t = getattr(s, name, None)
            if hasattr(t, 'available'):
                avail = f"{C['G']}Avail{C['RST']}" if t.available else f"{C['R']}N/A{C['RST']}"
                comp = f"{C['G']}OK{C['RST']}" if t.complete else f"{C['Y']}Inc{C['RST']}"
                lines.append(f"    {name:30s} {avail}  {comp}")
    show_info_screen("MIL & Readiness Status", lines)


def dtc_list_known():
    try:
        from obd.codes import DTC
    except ImportError:
        show_info_screen("DTC Definitions", [f"{C['R']}Database not available.{C['RST']}"])
        return
    codes_list = list(DTC.items())
    page_size = 20
    total = len(codes_list)
    page = 0
    while page * page_size < total:
        start = page * page_size
        end = min(start + page_size, total)
        lines = [f"  {C['D']}{len(DTC)} codes in database  |  Page {page + 1}/{(total + page_size - 1)//page_size}{C['RST']}", ""]
        for code, desc in codes_list[start:end]:
            lines.append(f"  {C['B']}{code}{C['RST']}  {desc}")
        if end < total:
            lines.append("")
            lines.append(f"  {C['D']}→ Enter for next page • Esc to stop{C['RST']}")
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
        ("List known DTC definitions", dtc_list_known),
    ]
    while True:
        idx = navigate_menu("Diagnostic Trouble Codes", opts)
        if idx is None:
            break
        opts[idx][1]()


def show_sensor_group(group_name: str, sensors: list):
    clear_screen()
    for line in banner_lines():
        print(line)
    print()
    print(status_line())
    print(f"\n  {C['B']}── {group_name} ──{C['RST']}\n")
    for label, cmd in sensors:
        if cmd is None:
            print(f"  {label:30s}  {C['D']}N/A{C['RST']}")
            continue
        supported = CONNECTION.supports(cmd) if CONNECTION else False
        if not supported:
            print(f"  {C['D']}{label:30s}  Not supported{C['RST']}")
            continue
        r = query_safe(cmd)
        if r.is_null():
            print(f"  {label:30s}  {C['R']}--{C['RST']}")
        else:
            val = r.value
            if hasattr(val, 'magnitude'):
                m = val.magnitude
                u = str(val.units)
                display = f"{m:.1f} {u}" if isinstance(m, float) else f"{m} {u}"
            else:
                display = str(val)
            print(f"  {label:30s}  {C['W']}{display}{C['RST']}")
    wait_for_key()


def dashboard_multi():
    dash = [
        ("RPM", obd.commands.RPM),
        ("Speed", obd.commands.SPEED),
        ("Coolant", obd.commands.COOLANT_TEMP),
        ("Load", obd.commands.ENGINE_LOAD),
        ("Throttle", obd.commands.THROTTLE_POS),
        ("Fuel Level", obd.commands.FUEL_LEVEL),
        ("Intake Temp", obd.commands.INTAKE_TEMP),
        ("MAF", obd.commands.MAF),
        ("Fuel Rate", obd.commands.FUEL_RATE),
    ]
    try:
        while True:
            clear_screen()
            for line in banner_lines():
                print(line)
            print()
            print(status_line())
            print(f"  {C['D']}── Real-time Dashboard (Esc to stop) ──{C['RST']}\n")
            for label, cmd in dash:
                if not CONNECTION or not CONNECTION.supports(cmd):
                    r_text = f"{C['D']}N/S{C['RST']}"
                else:
                    r = query_safe(cmd)
                    if r.is_null():
                        r_text = f"{C['R']}----{C['RST']}"
                    else:
                        val = r.value
                        if hasattr(val, 'magnitude'):
                            m = val.magnitude
                            u = str(val.units)
                            r_text = f"{m:.1f} {u}" if isinstance(m, float) else f"{m} {u}"
                        else:
                            r_text = str(val)
                print(f"  {label:15s}  {C['W']}{r_text}{C['RST']}")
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
        opts.append(("── Dashboard (multi-gauge view)──", dashboard_multi))
        idx = navigate_menu("Live Sensor Data", opts)
        if idx is None:
            break
        opts[idx][1]()


def show_vin():
    r = query_safe(obd.commands.VIN)
    if r.is_null():
        show_info_screen("VIN", [f"{C['Y']}VIN not available.{C['RST']}"])
    else:
        show_info_screen("Vehicle Identification Number", [f"  {C['G']}{r.value}{C['RST']}"])


def show_calibration():
    r = query_safe(obd.commands.CALIBRATION_ID)
    if r.is_null():
        show_info_screen("Calibration ID", [f"{C['Y']}Not available.{C['RST']}"])
    else:
        show_info_screen("Calibration ID", [f"  {C['G']}{r.value}{C['RST']}"])


def show_cvn():
    r = query_safe(obd.commands.CVN)
    if r.is_null():
        show_info_screen("CVN", [f"{C['Y']}CVN not available.{C['RST']}"])
    else:
        show_info_screen("Calibration Verification Numbers", [f"  {C['G']}{r.value}{C['RST']}"])


def show_compliance():
    r = query_safe(obd.commands.OBD_COMPLIANCE)
    if r.is_null():
        show_info_screen("OBD Compliance", [f"{C['Y']}Not available.{C['RST']}"])
    else:
        show_info_screen("OBD Compliance", [f"  {C['G']}{r.value}{C['RST']}"])


def show_fuel_type():
    r = query_safe(obd.commands.FUEL_TYPE)
    if r.is_null():
        show_info_screen("Fuel Type", [f"{C['Y']}Not available.{C['RST']}"])
    else:
        show_info_screen("Fuel Type", [f"  {C['G']}{r.value}{C['RST']}"])


def show_elm_version():
    r = query_safe(obd.commands.ELM_VERSION)
    if r.is_null():
        show_info_screen("ELM327 Version", [f"{C['Y']}Not available.{C['RST']}"])
    else:
        show_info_screen("ELM327 Version", [f"  {C['G']}{r.value}{C['RST']}"])


def show_elm_voltage():
    r = query_safe(obd.commands.ELM_VOLTAGE)
    if r.is_null():
        show_info_screen("Adapter Voltage", [f"{C['Y']}Not available.{C['RST']}"])
    else:
        show_info_screen("Adapter Voltage", [f"  {C['G']}{r.value}{C['RST']}"])


def show_connection_details():
    if not CONNECTION:
        show_info_screen("Connection Details", [f"{C['R']}Not connected.{C['RST']}"])
        return
    show_info_screen("Connection Details", [
        f"  Status:        {CONNECTION.status()}",
        f"  Port:          {CONNECTION.port_name()}",
        f"  Protocol Name: {CONNECTION.protocol_name()}",
        f"  Protocol ID:   {CONNECTION.protocol_id()}",
    ])


def show_supported_commands():
    if not CONNECTION:
        show_info_screen("Supported Commands", [f"{C['R']}Not connected.{C['RST']}"])
        return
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
        f"  {C['G']}✓ Supported:   {len(supported)}{C['RST']}",
        f"  {C['R']}✗ Unsupported: {len(not_supported)}{C['RST']}",
        "",
        f"  {C['B']}Supported Commands:{C['RST']}",
    ]
    for cmd in sorted(supported, key=lambda x: x.name):
        lines.append(f"    {C['G']}✓{C['RST']}  {cmd.name:30s} {C['D']}{cmd.desc}{C['RST']}")
    show_info_screen("All Supported Commands", lines)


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
        ("ELM327 Version", show_elm_version),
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
        return f"{C['D']}N/A{C['RST']}"
    inner = val.value if hasattr(val, 'value') else val
    if hasattr(inner, 'magnitude'):
        m = inner.magnitude
        u = str(inner.units)
        return f"{m:.2f} {u}" if isinstance(m, float) else f"{m} {u}"
    return str(inner)


def show_single_monitor(label: str, cmd):
    r = query_safe(cmd)
    if r.is_null() or r.value is None:
        show_info_screen(label, [f"{C['Y']}Monitor data not available.{C['RST']}"])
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
            display = f"{C['G']}PASS{C['RST']}" if attr_val else f"{C['R']}FAIL{C['RST']}"
        elif hasattr(attr_val, 'value') or hasattr(attr_val, 'magnitude'):
            display = format_monitor_value(attr_val)
        else:
            display = str(attr_val)
        lines.append(f"  {attr:25s}  {display}")
    show_info_screen(label, lines)


def show_all_monitors(monitors: list):
    lines = []
    for label, cmd in monitors:
        r = query_safe(cmd)
        val = r.value if not r.is_null() else None
        if val is None:
            status = f"{C['D']}N/A{C['RST']}"
        else:
            passed = getattr(val, 'passed', None)
            if passed is True:
                status = f"{C['G']}PASS{C['RST']}"
            elif passed is False:
                status = f"{C['R']}FAIL{C['RST']}"
            else:
                status = f"{C['C']}Data{C['RST']}"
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
        opts.append(("── View All Monitors ──", lambda: show_all_monitors(monitors)))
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
            ("Custom port (type path)", lambda: [CONNECTION and CONNECTION.close(), connect_custom_port()]),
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
        CONNECTION.close()
        CONNECTION = None
        p("  Disconnected.", C['Y'])
        wait_for_key()
    else:
        p("  Not connected.", C['D'])


def main_menu():
    opts = [
        ("🔧  Diagnostic Trouble Codes", menu_dtc),
        ("📊  Live Sensor Data", menu_live_data),
        ("🚗  Vehicle Information", menu_vehicle_info),
        ("📡  On-Board Monitors (Mode 06)", menu_monitor),
        ("💡  ELM327 / Adapter Info", menu_elm),
        ("🔌  Connection Management", menu_connection),
        ("🔄  Reconnect / Scan all ports", lambda: [CONNECTION and CONNECTION.close(), connect_scan_all(), wait_for_key()]),
        ("🚪  Exit", None),
    ]
    while True:
        idx = navigate_menu("MAIN MENU", opts)
        if idx is None or idx == len(opts) - 1:
            p("\nGoodbye!", C['C'])
            if CONNECTION:
                CONNECTION.close()
            sys.exit(0)
        opts[idx][1]()


def signal_handler(sig, frame):
    p("\n\nShutting down...", C['Y'])
    if CONNECTION:
        CONNECTION.close()
    sys.exit(0)


def main():
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    clear_screen()
    for line in banner_lines():
        print(line)
    print()
    p("Starting OBD-II Scanner...", C['C'])
    connect_auto()
    time.sleep(1)
    main_menu()


if __name__ == "__main__":
    main()

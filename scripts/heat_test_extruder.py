#!/usr/bin/env python3
import sys
import time
import json
import subprocess
import urllib.request
import urllib.error

BASE = 'http://127.0.0.1:7125'
LOG_PATH = '/home/printer/printer_data/logs/klippy.log'
CONTAINER = 'printer'

TARGET = 210
REACH_TOLERANCE = 2.0
HOLD_SECONDS = 45
READY_TIMEOUT = 180
RAMP_TIMEOUT = 900

FAIL_PATTERNS = [
    'Timer too close',
    'Klipper reports: SHUTDOWN',
    "MCU 'mcu' shutdown:",
    'MCU error during connect',
    'Unable to connect',
    'Heater extruder not heating at expected rate',
]


def moonraker_get(path):
    with urllib.request.urlopen(BASE + path, timeout=4) as r:
        return json.load(r)


def moonraker_post_gcode(script):
    req = urllib.request.Request(
        BASE + '/printer/gcode/script',
        data=json.dumps({'script': script}).encode(),
        headers={'Content-Type': 'application/json'},
    )
    with urllib.request.urlopen(req, timeout=5) as r:
        return r.read()


def docker_exec(cmd):
    return subprocess.check_output(
        ['docker', 'exec', CONTAINER, 'bash', '-lc', cmd]
    ).decode('utf-8', 'ignore')


def tail_log(n=200):
    return docker_exec(f'tail -n {n} {LOG_PATH}')


def full_log():
    return docker_exec(f'cat {LOG_PATH}')


def find_failure(lines):
    # Return index of last failure pattern occurrence, or -1
    last_idx = -1
    for idx, line in enumerate(lines):
        for pat in FAIL_PATTERNS:
            if pat in line:
                last_idx = idx
    return last_idx


def print_failure_context(all_lines, idx):
    start = max(0, idx - 40)
    ctx = all_lines[start:]
    sys.stdout.write('\n'.join(ctx) + '\n')


def wait_ready(timeout=READY_TIMEOUT):
    end = time.time() + timeout
    while time.time() < end:
        try:
            info = moonraker_get('/printer/info')
            state = info.get('result', {}).get('state')
            if state == 'ready':
                return True
        except Exception:
            pass
        time.sleep(1)
    return False


def main():
    # Check readiness first
    try:
        info = moonraker_get('/printer/info')
        state = info.get('result', {}).get('state')
    except Exception as e:
        sys.stderr.write(f'error: moonraker unreachable: {e}\n')
        sys.exit(2)

    if state != 'ready':
        # Not ready; show recent failure context
        log = full_log()
        lines = log.splitlines()
        idx = find_failure(lines)
        sys.stdout.write(f'klippy_state: {state}\n')
        if idx == -1:
            sys.stdout.write('no failure pattern found; last 200 lines:\n')
            sys.stdout.write('\n'.join(lines[-200:]) + '\n')
        else:
            sys.stdout.write('failure_context:\n')
            print_failure_context(lines, idx)
        sys.exit(1)

    # Ready: start test
    # Truncate log to focus on this run
    docker_exec(f'> { LOG_PATH }')

    # Send heat command, retry a couple times on transient close
    sent = False
    for _ in range(3):
        try:
            moonraker_post_gcode(f'SET_HEATER_TEMPERATURE HEATER=extruder TARGET={TARGET}')
            sent = True
            break
        except Exception as e:
            sys.stdout.write(f'gcode_send_retry: {e}\n')
            time.sleep(1)
    if not sent:
        sys.stdout.write('failed_to_send_gcode\n')
        sys.exit(3)

    # Monitor ramp to target-2C with incremental failure detection
    end = time.time() + RAMP_TIMEOUT
    reached = False
    last_progress = ''
    while time.time() < end:
        chunk = tail_log(200)
        lines = chunk.splitlines()
        fidx = find_failure(lines)
        if fidx != -1:
            sys.stdout.write('timer_or_shutdown_during_ramp\n')
            all_lines = full_log().splitlines()
            # Map fidx from tail slice to full log by re-searching
            fidx_full = find_failure(all_lines)
            print_failure_context(all_lines, fidx_full)
            sys.exit(4)
        # Track progress from Stats line containing extruder temps
        for line in reversed(lines):
            if 'extruder:' in line and 'target=' in line and 'temp=' in line:
                last_progress = line
                try:
                    # naive parse
                    seg = line.split('extruder:')[1].split()[0]
                    parts = seg.split('=')
                except Exception:
                    pass
                break
        # Parse with regex
        import re
        m = re.search(r'extruder: target=([0-9.]+) temp=([0-9.]+)', '\n'.join(lines))
        if m:
            tgt = float(m.group(1)); cur = float(m.group(2))
            if tgt >= (TARGET - 0.5) and cur >= tgt - REACH_TOLERANCE:
                reached = True
                break
        time.sleep(1)

    if not reached:
        # Check current state
        try:
            info = moonraker_get('/printer/info')
            state = info.get('result', {}).get('state')
        except Exception as e:
            sys.stdout.write(f'moonraker_unreachable_while_waiting: {e}\n')
            state = 'unknown'
        if state == 'ready':
            sys.stdout.write('did_not_reach_target_but_klippy_ready (unexpected)\n')
        else:
            sys.stdout.write(f'klippy_state_during_ramp: {state}\n')
            all_lines = full_log().splitlines()
            fidx_full = find_failure(all_lines)
            if fidx_full == -1:
                sys.stdout.write('no explicit failure line; last 200 lines:\n')
                sys.stdout.write('\n'.join(all_lines[-200:]) + '\n')
            else:
                print_failure_context(all_lines, fidx_full)
        sys.exit(5)

    # Hold window monitoring
    hold_end = time.time() + HOLD_SECONDS
    while time.time() < hold_end:
        lines = tail_log(220).splitlines()
        fidx = find_failure(lines)
        if fidx != -1:
            sys.stdout.write('timer_or_shutdown_during_hold\n')
            all_lines = full_log().splitlines()
            fidx_full = find_failure(all_lines)
            print_failure_context(all_lines, fidx_full)
            sys.exit(6)
        time.sleep(1)

    sys.stdout.write('success: reached_target_and_held\n')


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)


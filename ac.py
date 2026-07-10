#!/usr/bin/env python
# Local IR control for Midea/Coolix-protocol AC via Tuya IR hub (control_type=1)
# Usage:
#   ac.py on                     -> resend last state (default: cool 24 fan auto)
#   ac.py off                    -> power off
#   ac.py temp <17-30>           -> set temp
#   ac.py fan <auto|low|med|high>
#   ac.py mode <auto|cool|heat>  -> auto: <=25 cool, >=26 heat
#   ac.py state                  -> print saved state
import sys, os, json, time, base64, struct

DEV_ID = 'bf8c1a0f014b3e83f2o1hn'
DEV_IP = '192.168.0.10'
DEV_KEY = 'xIl4jqzyq^z5[gA.'
STATE_FILE = os.path.expanduser('~/ac_state.json')

# --- Coolix protocol (verified against code learned from the real remote) ---
HDR_MARK, HDR_SPACE = 4366, 4366
BIT_MARK, ONE_SPACE, ZERO_SPACE = 510, 1641, 571
FRAME_GAP, END_GAP = 5252, 30000

TEMP_MAP = {17: 0b0000, 18: 0b0001, 19: 0b0011, 20: 0b0010,
            21: 0b0110, 22: 0b0111, 23: 0b0101, 24: 0b0100,
            25: 0b1100, 26: 0b1101, 27: 0b1001, 28: 0b1000,
            29: 0b1010, 30: 0b1011}
FAN_MAP = {'auto': 0b101, 'low': 0b100, 'med': 0b010, 'high': 0b001}
MODE_COOL, MODE_HEAT = 0b00, 0b11
OFF_CODE = 0xB27BE0

_ir_device = None

def encode(mode, temp, fan):
    w = 0
    w |= 0b010 << 16              # fixed bits
    w |= 0xB << 20                # fixed prefix nibble
    w |= (mode & 0b11) << 2
    w |= TEMP_MAP[temp] << 4
    w |= 0b11111 << 8             # sensor temp: ignore
    w |= (FAN_MAP[fan] & 0b111) << 13
    return w

def word_to_pulses(w):
    frame_bytes = []
    for shift in (16, 8, 0):
        b = (w >> shift) & 0xFF
        frame_bytes += [b, b ^ 0xFF]
    p = []
    for rep in range(2):
        p += [HDR_MARK, HDR_SPACE]
        for byte in frame_bytes:
            for i in range(7, -1, -1):        # MSB first
                p.append(BIT_MARK)
                p.append(ONE_SPACE if (byte >> i) & 1 else ZERO_SPACE)
        p.append(BIT_MARK)
        p.append(FRAME_GAP if rep == 0 else END_GAP)
    return p

def to_b64(pulses):
    return base64.b64encode(struct.pack('<%dH' % len(pulses), *pulses)).decode()

def load_state():
    st = {'temp': 24, 'fan': 'auto', 'power': False, 'mode': 'auto'}
    try:
        with open(STATE_FILE) as f:
            st.update(json.load(f))
    except Exception:
        pass
    return st

def save_state(st):
    with open(STATE_FILE, 'w') as f:
        json.dump(st, f)

def get_ir_device():
    global _ir_device
    if _ir_device is None:
        from tinytuya import Contrib
        _ir_device = Contrib.IRRemoteControlDevice(
            dev_id=DEV_ID, address=DEV_IP, local_key=DEV_KEY,
            version=3.3, persist=True, control_type=1)
    return _ir_device

def send(b64):
    ir = get_ir_device()
    ir.send_button(b64)
    time.sleep(1.5)

def effective_mode(st):
    if st.get('mode') == 'cool':
        return MODE_COOL
    if st.get('mode') == 'heat':
        return MODE_HEAT
    return MODE_COOL if st['temp'] <= 25 else MODE_HEAT

def apply_state(st):
    mode = effective_mode(st)
    send(to_b64(word_to_pulses(encode(mode, st['temp'], st['fan']))))
    st['power'] = True
    save_state(st)
    print('AC: %s %dC fan-%s (%s)' % ('cool' if mode == MODE_COOL else 'heat',
                                      st['temp'], st['fan'], st['mode']))

def main():
    args = sys.argv[1:]
    st = load_state()
    if not args:
        print(__doc__ or 'usage: ac.py on|off|temp N|fan X|state'); return
    cmd = args[0]
    if cmd == 'on':
        apply_state(st)
    elif cmd == 'off':
        send(to_b64(word_to_pulses(OFF_CODE)))
        st['power'] = False
        save_state(st)
        print('AC: off')
    elif cmd == 'temp':
        t = int(args[1])
        if t not in TEMP_MAP:
            print('temp must be 17-30'); sys.exit(1)
        st['temp'] = t
        apply_state(st)
    elif cmd == 'fan':
        f = args[1].lower()
        if f not in FAN_MAP:
            print('fan must be auto|low|med|high'); sys.exit(1)
        st['fan'] = f
        apply_state(st)
    elif cmd == 'mode':
        m = args[1].lower()
        if m not in ('auto', 'cool', 'heat'):
            print('mode must be auto|cool|heat'); sys.exit(1)
        st['mode'] = m
        apply_state(st)
    elif cmd == 'state':
        print(json.dumps(st))
    else:
        print('unknown command:', cmd); sys.exit(1)

if __name__ == '__main__':
    main()

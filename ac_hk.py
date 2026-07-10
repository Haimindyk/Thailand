#!/usr/bin/env python
# HomeKit bridge for AC control via cmd4
# Characteristic mapping: Homebridge cmd4 calls this with Get/Set operations
import sys, json, os

# Import ac module directly (not subprocess) to reuse Tuya connection
sys.path.insert(0, os.path.dirname(__file__))
import ac

STATE_FILE = os.path.expanduser('~/ac_state.json')

def load():
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except Exception:
        return {'temp': 24, 'fan': 'auto', 'power': False, 'mode': 'auto'}

def main():
    a = sys.argv[1:]
    if len(a) < 3:
        return

    op, _name, char = a[0], a[1], a[2]
    st = load()
    on = st.get('power', False)
    mode = st.get('mode', 'auto')
    if mode == 'auto':
        cooling = st['temp'] <= 25
    else:
        cooling = (mode == 'cool')

    if op == 'Get':
        if char == 'Active':
            print(1 if on else 0)
        elif char == 'CurrentHeaterCoolerState':
            print((3 if cooling else 2) if on else 0)
        elif char == 'TargetHeaterCoolerState':
            print({'auto': 0, 'heat': 1, 'cool': 2}[mode])
        elif char in ('CurrentTemperature', 'CoolingThresholdTemperature',
                      'HeatingThresholdTemperature'):
            print(st.get('temp', 24))
        elif char == 'RotationSpeed':
            fan_pct = {'low': 25, 'med': 50, 'high': 75, 'auto': 100}
            print(fan_pct.get(st.get('fan', 'auto'), 100))
        elif char == 'TemperatureDisplayUnits':
            print(0)
        return

    if op == 'Set':
        val = a[3] if len(a) > 3 else ''
        try:
            if char == 'Active':
                if val == '1':
                    ac.apply_state(st)
                else:
                    mode_code = ac.encode(ac.MODE_COOL, st['temp'], st['fan'])
                    ac.send(ac.to_b64(ac.word_to_pulses(ac.OFF_CODE)))
                    st['power'] = False
                    ac.save_state(st)
            elif char == 'TargetHeaterCoolerState':
                new_mode = {'0': 'auto', '1': 'heat', '2': 'cool'}.get(val, 'auto')
                st['mode'] = new_mode
                if st['power']:
                    ac.apply_state(st)
                else:
                    ac.save_state(st)
            elif char in ('CoolingThresholdTemperature', 'HeatingThresholdTemperature'):
                t = max(17, min(30, int(round(float(val)))))
                st['temp'] = t
                if st['power']:
                    ac.apply_state(st)
                else:
                    ac.save_state(st)
            elif char == 'RotationSpeed':
                v = float(val)
                if v > 0:
                    if v <= 30:
                        fan = 'low'
                    elif v <= 60:
                        fan = 'med'
                    elif v <= 90:
                        fan = 'high'
                    else:
                        fan = 'auto'
                    st['fan'] = fan
                    if st['power']:
                        ac.apply_state(st)
                    else:
                        ac.save_state(st)
        except Exception as e:
            pass

if __name__ == '__main__':
    main()

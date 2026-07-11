# בקרת מזגן סלון דרך HomeKit

## מה זה?
מערכת בקרה מקומית 100% לא תלויה בענן. המזגן נשלט דרך Tuya IR hub באמצעות HomeKit app בטלפון.

## איך זה עובד?

### הקבצים:
1. **ac.py** - ממשק שורת הפקודה לבקרת המזגן
   - שולח קודי IR דרך Tuya hub
   - שומר מצב למקרה של ניתוק
   - תומך: on/off, טמפרטורה 17-30°C, מהירות מאוורר, מוד

2. **ac_hk.py** - גשר בין HomeKit ל-ac.py
   - Homebridge קורא לקובץ זה כשמשתנה משהו בHomeKit
   - מתרגם בקשות HomeKit לפקודות ac.py
   - **חיוני**: מייבא ac.py כישירות (לא subprocess) לשימוש בחיבור יחיד של Tuya

## למה זה שונה מהגרסאות הקודמות?

**הבעיה הישנה:**
- Homebridge מחזיק בחיבור היחיד המותר ל-Tuya hub
- כל פעם ש-HomeKit ביקש שינוי, ac_hk.py קרא ac.py דרך subprocess
- subprocess חדש = ניסיון להתחבר מחדש = כשלון ❌

**הפתרון:**
- ac.py משמר חיבור קבוע (_ir_device singleton)
- ac_hk.py מייבא את ac כמודול (לא subprocess)
- הכל משתמש בחיבור אחד = עובד! ✓

## שלבי התקנה

### 1. הנח את הקבצים בתיקיית הבית
```bash
cp ac.py ~
cp ac_hk.py ~
chmod +x ~/ac.py ~/ac_hk.py
```

### 2. בדוק את tinytuya
```bash
python3 -c "from tinytuya import Contrib; print('✓')"
```
אם לא עובד:
```bash
pip3 install tinytuya
```

### 3. בדוק שקובץ ac_hk.py עובד
```bash
python3 ~/ac_hk.py Get מזגן Active
```
צריך להדפיס `0` או `1`

### 4. עדכן את Homebridge config.json
```json
{
  "platforms": [
    {
      "platform": "Cmd4",
      "accessories": [
        {
          "displayName": "מזגן סלון",
          "type": "HeaterCooler",
          "state_cmd": "python3 /root/ac_hk.py"
        }
      ]
    }
  ]
}
```

### 5. כבה והדלק את Homebridge
```bash
# kill Homebridge
# חכה 3 שניות
# הדלק מחדש
```

## בדיקה

בHomeKit app:
- [ ] מזגן סלון מופיע וזמין
- [ ] לחיצה על Power עובדת
- [ ] שינוי טמפרטורה עובד
- [ ] בחירת מוד (Cool/Heat/Auto) עובדת
- [ ] בחירת מהירות מאוורר עובדת

## פקודות ישירות (CLI)

```bash
# הדלקה
python3 ~/ac.py on

# כיבוי
python3 ~/ac.py off

# טמפרטורה (17-30)
python3 ~/ac.py temp 24

# מאוורר
python3 ~/ac.py fan auto   # או: low, med, high

# מוד
python3 ~/ac.py mode cool  # או: heat, auto

# צפה במצב הנוכחי
python3 ~/ac.py state
```

## קבצי מצב

מצב המזגן נשמר בקובץ `~/ac_state.json`:
```json
{
  "power": true,
  "temp": 24,
  "fan": "auto",
  "mode": "cool"
}
```

## כל הפרטים של Tuya

- **Device ID**: bf8c1a0f014b3e83f2o1hn
- **Device IP**: 192.168.0.10
- **Local Key**: xIl4jqzyq^z5[gA.
- **Protocol**: Midea/Coolix (IR)
- **Control Type**: 1 (IR Remote)

## Troubleshooting

### "Available but Not Responding" בHomeKit
- בדוק שacd_hk.py מצביע על הנתיב הנכון
- בדוק שtinytuya מותקן
- כבה/הדלק את Homebridge

### בדיקות לא עובדות
```bash
# בדוק ש-ac.py עובד
python3 ~/ac.py state

# בדוק ש-ac_hk.py קורא את המצב
python3 ~/ac_hk.py Get מזגן Active

# בדוק logs של Homebridge
tail -f ~/.homebridge/Homebridge.log
```

### המזגן לא מגיב
- בדוק שהטלפון על אותה רשת WiFi כמו ה-hub (2.4GHz, לא 5GHz)
- בדוק שה-hub תקין
- כבה הדלק את ה-hub

---

**הערה**: קבצים אלה יעבדו רק כשHomebridge דלוק וק מוקד ל-ac_hk.py. ללא Homebridge, אתה יכול להשתמש בקובץ ac.py ישירות מטרמינל.

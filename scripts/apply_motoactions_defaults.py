#!/usr/bin/env python3
import os

SRC = "/mnt/backup-1tb/dotos_build/src"
MA = os.path.join(SRC, "packages", "apps", "MotoActions")

for rel in ["res/xml/actions_panel.xml", "res/xml/doze_panel.xml"]:
    p = os.path.join(MA, rel)
    s = open(p, "r", encoding="utf-8").read()
    s = s.replace('android:defaultValue="true"', 'android:defaultValue="false"')
    open(p, "w", encoding="utf-8", newline="\n").write(s)

java_p = os.path.join(MA, "src/com/moto/actions/MotoActionsSettings.java")
s = open(java_p, "r", encoding="utf-8").read()
for key in [
    "GESTURE_CAMERA_ACTION_KEY",
    "GESTURE_CHOP_CHOP_KEY",
    "GESTURE_IR_WAKEUP_KEY",
    "GESTURE_PICK_UP_KEY",
]:
    s = s.replace(f"{key}, true)", f"{key}, false)")
open(java_p, "w", encoding="utf-8", newline="\n").write(s)

# Also disable Ambient Display (doze_enabled) by default in SettingsProvider defaults.xml
sp_def = os.path.join(SRC, "frameworks/base/packages/SettingsProvider/res/values/defaults.xml")
if os.path.exists(sp_def):
    sp = open(sp_def, "r", encoding="utf-8").read()
    sp = sp.replace('<bool name="def_doze_enabled">true</bool>', '<bool name="def_doze_enabled">false</bool>')
    open(sp_def, "w", encoding="utf-8", newline="\n").write(sp)

print("OK: MotoActions gestures + Ambient Display set to OFF by default")

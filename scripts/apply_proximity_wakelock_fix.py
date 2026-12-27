#!/usr/bin/env python3
"""Neutraliza PROXIMITY_SCREEN_OFF_WAKE_LOCK no DisplayPowerController (Android 11 / dot11).

Motivacao (Moto G20 / java - ZF523PFMF3):
O sensor fisico mn78911 Proximity reporta 0.00 (NEAR) intermitentemente mesmo sem
obstrucao, causando mScreenOffBecauseOfProximity=true em 1-3 ms ao reproduzir audio
no WhatsApp ou em chamadas.

A guarda e controlada por SystemProperties:
  persist.sys.disable_proximity_wakelock (padrao: false)
Se o sensor fisico mn78911 voltar a travar em NEAR (0.00), basta ativar:
  setprop persist.sys.disable_proximity_wakelock true

Nao afeta acelerometro, giroscopio ou sensor de luz (brilho automatico).
"""

import os
import sys

MARKER = "persist.sys.disable_proximity_wakelock"


def main() -> int:
    if len(sys.argv) < 2:
        print("Uso: apply_proximity_wakelock_fix.py <dotos_src_root>")
        return 1

    dot_root = sys.argv[1]
    rel_path = (
        "frameworks/base/services/core/java/com/android/server/display/"
        "DisplayPowerController.java"
    )
    target_path = os.path.join(dot_root, rel_path)

    if not os.path.isfile(target_path):
        print(f"ERRO: Arquivo nao encontrado: {target_path}")
        return 1

    with open(target_path, "r", encoding="utf-8") as f:
        text = f.read()

    if MARKER in text:
        print("    [SKIP] DisplayPowerController.java ja possui guarda de proximidade.")
        return 0

    sig = "private void setProximitySensorEnabled(boolean enable) {"
    if sig not in text:
        print(f"ERRO: Assinatura nao encontrada em {rel_path}: {sig}")
        return 1

    guard = (
        f"{sig}\n"
        f"        // Moto G20 (java): optional kill-switch for PROXIMITY_SCREEN_OFF_WAKE_LOCK\n"
        f"        // (default false; enable only if mn78911 Proximity gets stuck at NEAR / 0.00).\n"
        f"        if (enable && android.os.SystemProperties.getBoolean(\n"
        f'                "{MARKER}", false)) {{\n'
        f"            return;\n"
        f"        }}"
    )

    new_text = text.replace(sig, guard, 1)
    with open(target_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(new_text)

    print(f"    [OK] Patch de proximidade aplicado em {rel_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

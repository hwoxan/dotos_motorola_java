#!/usr/bin/env python3
"""Aplica SELinux Enforcing + controles 60Hz/Adaptativo/90Hz + Quick Settings RefreshRateTile."""
import os
import re
import sys

SRC = sys.argv[1] if len(sys.argv) > 1 else "/work/src"


def read(rel):
    with open(os.path.join(SRC, rel), "r", encoding="utf-8") as f:
        return f.read()


def write(rel, content):
    p = os.path.join(SRC, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print(f"    [OK] Written {rel}")


# 1. Garantir SELinux Enforcing em system/core/init/selinux.cpp
sel_rel = "system/core/init/selinux.cpp"
sel = read(sel_rel)
if "SELINUX_PERMISSIVE; // TEMP DIAG" in sel:
    sel = sel.replace(
        "EnforcingStatus status = SELINUX_PERMISSIVE; // TEMP DIAG",
        "EnforcingStatus status = SELINUX_ENFORCING;",
    )
    write(sel_rel, sel)

# 2. Device overlays: liberar Adaptativo (config_defaultRefreshRate=0, peak=90), BiometricPrompt Strong e controles dotOS
fw_ov_rel = "device/motorola/java/overlay/frameworks/base/core/res/res/values/config.xml"
fw_ov = read(fw_ov_rel)
fw_ov_new = fw_ov.replace(
    '<integer name="config_defaultRefreshRate">60</integer>',
    '<integer name="config_defaultRefreshRate">0</integer>',
)
if "config_biometric_sensors" not in fw_ov_new:
    fw_ov_new = fw_ov_new.replace(
        "</resources>",
        "    <!-- BiometricPrompt / AuthService: ID 0, TYPE_FINGERPRINT (2), BIOMETRIC_STRONG (15) -->\n"
        '    <string-array name="config_biometric_sensors" translatable="false">\n'
        "        <item>0:2:15</item>\n"
        "    </string-array>\n"
        "</resources>",
    )
if fw_ov_new != fw_ov:
    write(fw_ov_rel, fw_ov_new)
else:
    print("    [SKIP] framework overlay ja contem config_defaultRefreshRate=0 e config_biometric_sensors")

set_ov_rel = "device/motorola/java/overlay/packages/apps/Settings/res/values/config.xml"
set_ov = read(set_ov_rel)
if "config_show_refresh_rate_controls" not in set_ov:
    set_ov = set_ov.replace(
        "</resources>",
        "    <!-- dotOS Settings: show Min/Peak refresh rate controls (60Hz / Adaptive / 90Hz) -->\n"
        '    <bool name="config_show_refresh_rate_controls">true</bool>\n'
        "</resources>",
    )
    write(set_ov_rel, set_ov)
else:
    print("    [SKIP] Settings overlay ja possui config_show_refresh_rate_controls")

# 3. MinRefreshRatePreferenceController: quando default=0 (adaptativo), mostrar menor taxa (60Hz)
min_ctrl_rel = "packages/apps/Settings/src/com/android/settings/display/MinRefreshRatePreferenceController.java"
min_ctrl = read(min_ctrl_rel)
old_min = """        int index = mListPreference.findIndexOfValue(
                String.format(Locale.US, "%.02f", currentValue));
        if (index < 0) index = 0;"""
new_min = """        int index = mListPreference.findIndexOfValue(
                String.format(Locale.US, "%.02f", currentValue));
        if (index < 0) {
            // Default to lowest supported refresh rate (e.g. 60Hz) when min_refresh_rate is 0 (Adaptive)
            float minVal = Float.MAX_VALUE;
            index = 0;
            for (int i = 0; i < mValues.size(); i++) {
                float v = Float.parseFloat(mValues.get(i));
                if (v < minVal) {
                    minVal = v;
                    index = i;
                }
            }
        }"""
if old_min in min_ctrl:
    min_ctrl = min_ctrl.replace(old_min, new_min, 1)
    write(min_ctrl_rel, min_ctrl)
else:
    print("    [SKIP] MinRefreshRatePreferenceController ja patched")

# 4. Criar RefreshRateTile.java no SystemUI (60Hz / Adaptativo 60-90Hz / 90Hz)
tile_java = """/*
 * Copyright (C) 2026 Moto G20 (java) dotOS v5.2.1 Port
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *      http://www.apache.org/licenses/LICENSE-2.0
 */

package com.android.systemui.qs.tiles;

import static android.provider.Settings.System.MIN_REFRESH_RATE;
import static android.provider.Settings.System.PEAK_REFRESH_RATE;

import android.content.ComponentName;
import android.content.Intent;
import android.database.ContentObserver;
import android.hardware.display.DisplayManager;
import android.net.Uri;
import android.provider.Settings;
import android.service.quicksettings.Tile;
import android.view.Display;

import com.android.internal.logging.nano.MetricsProto.MetricsEvent;
import com.android.systemui.R;
import com.android.systemui.plugins.qs.QSTile.State;
import com.android.systemui.qs.QSHost;
import com.android.systemui.qs.tileimpl.QSTileImpl;

import javax.inject.Inject;

/** Quick Settings tile cycling Adaptive (60-90Hz) -> 90Hz -> 60Hz. */
public class RefreshRateTile extends QSTileImpl<State> {

    private static final int MODE_ADAPTIVE = 0;
    private static final int MODE_HIGH = 1;
    private static final int MODE_LOW = 2;

    private final Icon mIcon = ResourceIcon.get(R.drawable.ic_qs_refresh_rate);
    private final float mLowRate;
    private final float mHighRate;
    private final boolean mAvailable;
    private boolean mListening;

    private final ContentObserver mObserver = new ContentObserver(mHandler) {
        @Override
        public void onChange(boolean selfChange, Uri uri) {
            refreshState();
        }
    };

    @Inject
    public RefreshRateTile(QSHost host) {
        super(host);
        float low = 60f;
        float high = 60f;
        DisplayManager dm = mContext.getSystemService(DisplayManager.class);
        Display display = dm != null ? dm.getDisplay(Display.DEFAULT_DISPLAY) : null;
        if (display != null) {
            Display.Mode active = display.getMode();
            float minFound = Float.MAX_VALUE;
            float maxFound = 0f;
            for (Display.Mode m : display.getSupportedModes()) {
                if (m.getPhysicalWidth() == active.getPhysicalWidth()
                        && m.getPhysicalHeight() == active.getPhysicalHeight()) {
                    float r = Math.round(m.getRefreshRate());
                    if (r < minFound) minFound = r;
                    if (r > maxFound) maxFound = r;
                }
            }
            if (maxFound > minFound && minFound < Float.MAX_VALUE) {
                low = minFound;
                high = maxFound;
            }
        }
        mLowRate = low;
        mHighRate = high;
        mAvailable = (mHighRate > mLowRate + 1f);
    }

    @Override
    public boolean isAvailable() {
        return mAvailable;
    }

    @Override
    public State newTileState() {
        return new State();
    }

    @Override
    public void handleSetListening(boolean listening) {
        if (mListening == listening) return;
        mListening = listening;
        if (listening) {
            mContext.getContentResolver().registerContentObserver(
                    Settings.System.getUriFor(MIN_REFRESH_RATE), false, mObserver);
            mContext.getContentResolver().registerContentObserver(
                    Settings.System.getUriFor(PEAK_REFRESH_RATE), false, mObserver);
            refreshState();
        } else {
            mContext.getContentResolver().unregisterContentObserver(mObserver);
        }
    }

    @Override
    public CharSequence getTileLabel() {
        return mContext.getString(R.string.quick_settings_refresh_rate_label);
    }

    @Override
    public int getMetricsCategory() {
        return MetricsEvent.CUSTOM_TILE;
    }

    @Override
    public Intent getLongClickIntent() {
        return new Intent().setComponent(new ComponentName(
                "com.android.settings", "com.android.settings.Settings$DisplaySettingsActivity"));
    }

    private int getCurrentMode() {
        float defaultPeak = (float) mContext.getResources().getInteger(
                com.android.internal.R.integer.config_defaultPeakRefreshRate);
        if (defaultPeak <= 0f) defaultPeak = mHighRate;
        float minRate = Settings.System.getFloat(mContext.getContentResolver(), MIN_REFRESH_RATE, 0f);
        float peakRate = Settings.System.getFloat(mContext.getContentResolver(), PEAK_REFRESH_RATE, defaultPeak);
        if (peakRate <= mLowRate + 1f) {
            return MODE_LOW;
        }
        if (minRate >= mHighRate - 1f) {
            return MODE_HIGH;
        }
        return MODE_ADAPTIVE;
    }

    @Override
    protected void handleClick() {
        int next = (getCurrentMode() + 1) % 3;
        switch (next) {
            case MODE_ADAPTIVE:
                Settings.System.putFloat(mContext.getContentResolver(), MIN_REFRESH_RATE, mLowRate);
                Settings.System.putFloat(mContext.getContentResolver(), PEAK_REFRESH_RATE, mHighRate);
                break;
            case MODE_HIGH:
                Settings.System.putFloat(mContext.getContentResolver(), MIN_REFRESH_RATE, mHighRate);
                Settings.System.putFloat(mContext.getContentResolver(), PEAK_REFRESH_RATE, mHighRate);
                break;
            case MODE_LOW:
            default:
                Settings.System.putFloat(mContext.getContentResolver(), MIN_REFRESH_RATE, mLowRate);
                Settings.System.putFloat(mContext.getContentResolver(), PEAK_REFRESH_RATE, mLowRate);
                break;
        }
        refreshState();
    }

    @Override
    protected void handleUpdateState(State state, Object arg) {
        int mode = getCurrentMode();
        state.icon = mIcon;
        state.label = mContext.getString(R.string.quick_settings_refresh_rate_label);
        if (mode == MODE_ADAPTIVE) {
            state.secondaryLabel = mContext.getString(R.string.quick_settings_refresh_rate_adaptive);
            state.state = Tile.STATE_ACTIVE;
        } else if (mode == MODE_HIGH) {
            state.secondaryLabel = String.format("%d Hz", Math.round(mHighRate));
            state.state = Tile.STATE_ACTIVE;
        } else {
            state.secondaryLabel = String.format("%d Hz", Math.round(mLowRate));
            state.state = Tile.STATE_INACTIVE;
        }
        state.contentDescription = state.label + ", " + state.secondaryLabel;
    }
}
"""
write("frameworks/base/packages/SystemUI/src/com/android/systemui/qs/tiles/RefreshRateTile.java", tile_java)

# 5. Icone vetorial do tile (24dp)
icon_xml = """<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="24"
    android:viewportHeight="24">
    <path
        android:fillColor="#FFFFFFFF"
        android:pathData="M17.65,6.35A7.958,7.958 0,0 0,12 4c-4.42,0 -7.99,3.58 -7.99,8s3.57,8 7.99,8c3.73,0 6.84,-2.55 7.73,-6h-2.08A5.99,5.99 0,0 1,12 18c-3.31,0 -6,-2.69 -6,-6s2.69,-6 6,-6c1.66,0 3.14,0.69 4.22,1.78L13,11h7V4l-2.35,2.35z" />
</vector>
"""
write("frameworks/base/packages/SystemUI/res/drawable/ic_qs_refresh_rate.xml", icon_xml)

# 6. Strings EN e PT-BR no SystemUI
for rel, label, adaptive in [
    ("frameworks/base/packages/SystemUI/res/values/dot_strings.xml", "Refresh rate", "Adaptive"),
    ("frameworks/base/packages/SystemUI/res/values-pt-rBR/dot_strings.xml", "Taxa de atualização", "Adaptativo"),
]:
    txt = read(rel)
    if "quick_settings_refresh_rate_label" not in txt:
        insert = (
            f'    <string name="quick_settings_refresh_rate_label">{label}</string>\n'
            f'    <string name="quick_settings_refresh_rate_adaptive">{adaptive}</string>\n'
            "</resources>"
        )
        txt = txt.replace("</resources>", insert, 1)
        write(rel, txt)
    else:
        print(f"    [SKIP] {rel} ja possui strings refresh_rate")

# 7. Registrar RefreshRateTile em QSFactoryImpl.java
qsf_rel = "frameworks/base/packages/SystemUI/src/com/android/systemui/qs/tileimpl/QSFactoryImpl.java"
qsf = read(qsf_rel)
if "RefreshRateTile" not in qsf:
    qsf = qsf.replace(
        "import com.android.systemui.qs.tiles.CaffeineTile;",
        "import com.android.systemui.qs.tiles.CaffeineTile;\nimport com.android.systemui.qs.tiles.RefreshRateTile;",
        1,
    )
    qsf = qsf.replace(
        "private final Provider<CaffeineTile> mCaffeineTileProvider;",
        "private final Provider<CaffeineTile> mCaffeineTileProvider;\n    private final Provider<RefreshRateTile> mRefreshRateTileProvider;",
        1,
    )
    qsf = qsf.replace(
        "Provider<CaffeineTile> caffeineTileProvider,",
        "Provider<CaffeineTile> caffeineTileProvider,\n            Provider<RefreshRateTile> refreshRateTileProvider,",
        1,
    )
    qsf = qsf.replace(
        "mCaffeineTileProvider = caffeineTileProvider;",
        "mCaffeineTileProvider = caffeineTileProvider;\n        mRefreshRateTileProvider = refreshRateTileProvider;",
        1,
    )
    qsf = qsf.replace(
        'case "caffeine":\n                return mCaffeineTileProvider.get();',
        'case "caffeine":\n                return mCaffeineTileProvider.get();\n            case "refresh_rate":\n                return mRefreshRateTileProvider.get();',
        1,
    )
    write(qsf_rel, qsf)
else:
    print("    [SKIP] QSFactoryImpl.java ja possui RefreshRateTile")

# 8. Adicionar refresh_rate aos tiles padrao e stock do SystemUI
qsc_rel = "frameworks/base/packages/SystemUI/res/values/config.xml"
qsc = read(qsc_rel)
if "refresh_rate" not in qsc:
    qsc = qsc.replace(",screenrecord\n", ",refresh_rate,screenrecord\n", 1)
    qsc = qsc.replace(",caffeine,", ",refresh_rate,caffeine,", 1)
    write(qsc_rel, qsc)
else:
    print("    [SKIP] SystemUI config.xml ja possui refresh_rate")

# 9. Credito de Maintainer (@pudim no Telegram) em Configuracoes -> Sobre o telefone -> Versao do Android
fwv_rel = "packages/apps/Settings/res/xml/firmware_version.xml"
fwv = read(fwv_rel)
if 'android:key="dot_maintainer"' not in fwv:
    target = '         settings:controller="com.android.settings.deviceinfo.firmwareversion.DotVersionPreferenceController"/>'
    maint_block = (
        target
        + '\n\n    <!-- Maintainer -->\n'
        + '    <Preference\n'
        + '        android:key="dot_maintainer"\n'
        + '        android:title="@string/dot_maintainer_title"\n'
        + '        android:summary="@string/dot_maintainer_summary"\n'
        + '        settings:enableCopying="true">\n'
        + '        <intent\n'
        + '            android:action="android.intent.action.VIEW"\n'
        + '            android:data="https://t.me/pudim" />\n'
        + '    </Preference>'
    )
    assert target in fwv, "DotVersionPreferenceController not found in firmware_version.xml"
    fwv = fwv.replace(target, maint_block, 1)
    write(fwv_rel, fwv)
else:
    print("    [SKIP] firmware_version.xml ja possui dot_maintainer")

s_en_rel = "packages/apps/Settings/res/values/dot_strings.xml"
s_en = read(s_en_rel)
if "dot_maintainer_title" not in s_en:
    s_en = s_en.replace(
        "</resources>",
        '    <string name="dot_maintainer_title">Maintainer</string>\n'
        '    <string name="dot_maintainer_summary" translatable="false">@pudim (Telegram)</string>\n'
        "</resources>",
        1,
    )
    write(s_en_rel, s_en)

s_pt_rel = "packages/apps/Settings/res/values-pt-rBR/dot_strings.xml"
s_pt = read(s_pt_rel)
if "dot_maintainer_title" not in s_pt:
    s_pt = s_pt.replace(
        "</resources>",
        '    <string name="dot_maintainer_title">Mantenedor</string>\n'
        "</resources>",
        1,
    )
    write(s_pt_rel, s_pt)

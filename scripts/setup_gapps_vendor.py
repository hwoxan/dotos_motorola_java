#!/usr/bin/env python3
import os
import shutil
import zipfile

WORK = "/mnt/backup-1tb/dotos_build"
SRC = os.path.join(WORK, "src")
VENDOR_GAPPS = os.path.join(SRC, "vendor", "gapps")
PREBUILT_ROOT = os.path.join(VENDOR_GAPPS, "prebuilt")

if os.path.exists(VENDOR_GAPPS):
    shutil.rmtree(VENDOR_GAPPS)
os.makedirs(PREBUILT_ROOT, exist_ok=True)

zip_path = os.path.join(WORK, "MindTheGapps-signed.zip")
copy_files = []  # tuples of (src_rel_in_prebuilt, target_out_var, rel_in_partition)
bp_blocks = []
packages = ["GoogleDialer", "MGCLite"]

PARTITION_MAP = {
    "system/product/": ("product", "$(TARGET_COPY_OUT_PRODUCT)", "product_specific: true,"),
    "system/system_ext/": ("system_ext", "$(TARGET_COPY_OUT_SYSTEM_EXT)", "system_ext_specific: true,"),
}

# Skip heavy/unused GApps bloat to save ~380MB RAM on 4GB device (keep Core: GMS, GSF, Play Store, SetupWizard, Sync)
SKIP_GAPPS_APKS = {
    "Velvet",
    "AndroidAutoStubPrebuilt",
    "GoogleTTS",
    "MarkupGoogle",
    "talkback",
}

with zipfile.ZipFile(zip_path, "r") as zf:
    for info in zf.infolist():
        if info.is_dir():
            continue
        matched = None
        for prefix, meta in PARTITION_MAP.items():
            if info.filename.startswith(prefix):
                matched = (prefix, meta)
                break
        if not matched:
            continue

        prefix, (part_name, out_var, bp_part_flag) = matched
        rel = info.filename[len(prefix):]
        # Skip files belonging to excluded GApps packages (including MarkupGoogle's .so)
        if any(f"/{skip}/" in f"/{rel}" for skip in SKIP_GAPPS_APKS):
            continue
        dst = os.path.join(PREBUILT_ROOT, part_name, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with zf.open(info) as src_f, open(dst, "wb") as dst_f:
            shutil.copyfileobj(src_f, dst_f)

        if rel.endswith(".apk"):
            parts = rel.split("/")
            privileged = (parts[0] == "priv-app")
            name = os.path.splitext(os.path.basename(rel))[0]
            packages.append(name)
            priv_line = "    privileged: true,\n" if privileged else ""
            overrides_block = ""
            if name == "SetupWizardPrebuilt":
                overrides_block = '    overrides: ["Provision"],\n'
            bp_blocks.append(f"""android_app_import {{
    name: "{name}",
    owner: "google",
    apk: "prebuilt/{part_name}/{rel}",
    presigned: true,
{priv_line}    {bp_part_flag}
{overrides_block}    dex_preopt: {{
        enabled: false,
    }},
}}""")
        else:
            copy_files.append((f"{part_name}/{rel}", out_var, rel))

# Add GoogleDialer.apk as product/priv-app with overrides to remove redundant AOSP apps
dialer_dir = os.path.join(VENDOR_GAPPS, "GoogleDialer")
os.makedirs(dialer_dir, exist_ok=True)
shutil.copy2(os.path.join(WORK, "GoogleDialer.apk"), os.path.join(dialer_dir, "GoogleDialer.apk"))

# Add MGCLite.apk (GCam Lite) as product/app overriding stock Camera2/DreamCamera2
cam_dir = os.path.join(VENDOR_GAPPS, "MGCLite")
os.makedirs(cam_dir, exist_ok=True)
shutil.copy2(os.path.join(WORK, "MGCLite.apk"), os.path.join(cam_dir, "MGCLite.apk"))

bp_blocks.insert(0, """android_app_import {
    name: "MGCLite",
    owner: "google",
    apk: "MGCLite/MGCLite.apk",
    presigned: true,
    product_specific: true,
    dex_preopt: {
        enabled: false,
    },
    overrides: [
        "Camera2",
        "Snap",
        "DreamCamera2",
    ],
}""")

bp_blocks.insert(0, """android_app_import {
    name: "GoogleDialer",
    owner: "google",
    apk: "GoogleDialer/GoogleDialer.apk",
    presigned: true,
    privileged: true,
    product_specific: true,
    dex_preopt: {
        enabled: false,
    },
    overrides: [
        "Dialer",
        "ExactCalculator",
        "Calculator",
        "Jelly",
        "Browser",
        "Browser2",
        "DeskClock",
        "Contacts",
        "Gallery2",
        "Messaging",
        "messaging",
        "Eleven",
        "Music",
    ],
}""")

with open(os.path.join(VENDOR_GAPPS, "Android.bp"), "w", encoding="utf-8", newline="\n") as f:
    f.write("\n\n".join(bp_blocks) + "\n")

# Generate gapps.mk
lines = ["# Auto-generated from MindTheGapps-signed.zip (product + system_ext) + GoogleDialer", "PRODUCT_PACKAGES += \\"]
for i, pkg in enumerate(packages):
    sep = " \\" if i < len(packages) - 1 else ""
    lines.append(f"    {pkg}{sep}")

lines.append("")
lines.append("PRODUCT_COPY_FILES += \\")
for i, (src_rel, out_var, rel) in enumerate(sorted(copy_files)):
    sep = " \\" if i < len(copy_files) - 1 else ""
    lines.append(f"    vendor/gapps/prebuilt/{src_rel}:{out_var}/{rel}{sep}")

with open(os.path.join(VENDOR_GAPPS, "gapps.mk"), "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")

# Hook into device/motorola/java/dot_java.mk
dot_mk = os.path.join(SRC, "device", "motorola", "java", "dot_java.mk")
txt = open(dot_mk, "r", encoding="utf-8").read()
hook = "$(call inherit-product, vendor/gapps/gapps.mk)"
if hook not in txt:
    txt += "\n# MindTheGapps + GoogleDialer (removes redundant AOSP apps)\n" + hook + "\n"
    open(dot_mk, "w", encoding="utf-8", newline="\n").write(txt)

# Set GoogleDialer as default dialer in framework overlay
cfg_xml = os.path.join(SRC, "device", "motorola", "java", "overlay", "frameworks", "base", "core", "res", "res", "values", "config.xml")
cfg_txt = open(cfg_xml, "r", encoding="utf-8").read()
if "config_defaultDialer" not in cfg_txt:
    tag = '    <string name="config_defaultDialer" translatable="false">com.google.android.dialer</string>\n'
    cfg_txt = cfg_txt.replace("</resources>", tag + "</resources>", 1)
    open(cfg_xml, "w", encoding="utf-8", newline="\n").write(cfg_txt)

print(f"OK: {len(packages)} APKs (product + system_ext, preprocessed) + {len(copy_files)} files")

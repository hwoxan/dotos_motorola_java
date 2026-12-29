#
# Copyright (C) 2026 Motorola Moto G20 (java) dotOS v5.2.1 Port
#
# SPDX-License-Identifier: Apache-2.0
#

# Proprietary vendor blobs
$(call inherit-product, vendor/motorola/java/java-vendor.mk)

# AOSP base + Virtual A/B
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/full_base_telephony.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/virtual_ab_ota.mk)

# dotOS v5.2.1 (dot11) common configuration — Vanilla (compativel com MindTheGapps)
WITH_GAPPS := false
TARGET_BOOT_ANIMATION_RES := 720
$(call inherit-product, vendor/dot/config/common.mk)

# Virtual A/B & Dynamic Partitions
AB_OTA_UPDATER := true
PRODUCT_USE_DYNAMIC_PARTITIONS := true

# Ferramentas de recovery (unzip/zipinfo obrigatorios para MindTheGapps.zip)
PRODUCT_PACKAGES += \
    ziptool.recovery

# Maintainer metadata
PRODUCT_SYSTEM_DEFAULT_PROPERTIES += \
    ro.dot.maintainer=@pudim

# Otimizacoes seguras de Dalvik/ART, 90Hz e memoria (lugar correto: produto, nao BoardConfig.mk)
PRODUCT_SYSTEM_DEFAULT_PROPERTIES += \
    ro.config.low_ram=false \
    dalvik.vm.dex2oat-filter=speed-profile \
    dalvik.vm.image-dex2oat-filter=speed-profile \
    dalvik.vm.dex2oat-threads=4 \
    dalvik.vm.boot-dex2oat-threads=6 \
    ro.surface_flinger.max_frame_buffer_acquired_buffers=3 \
    ro.surface_flinger.supports_background_blur=0 \
    persist.sys.sf.disable_blurs=1 \
    ro.lmk.kill_heaviest_task=true \
    ro.lmk.psi_partial_stall_ms=70 \
    ro.lmk.psi_complete_stall_ms=400 \
    ro.lmk.thrashing_limit=30 \
    ro.lmk.thrashing_limit_decay=10 \
    ro.setupwizard.network_required=false \
    persist.sys.usb.config=mtp,adb \
    ro.adb.secure=0

DEVICE_PATH := device/motorola/java

# Device configuration
$(call inherit-product, $(DEVICE_PATH)/device.mk)

# Shipping API level (stock launches with Android 11 / API 30)
PRODUCT_SHIPPING_API_LEVEL := 30

# Unisoc SDK boot-classpath jars (obrigatorios para IMS / com.android.phone)
PRODUCT_BOOT_JARS += \
    radio_interactor_common \
    com.unisoc.sdk.common \
    uniframework \
    unisoc_ims_common

# Device identifiers
PRODUCT_DEVICE := java
PRODUCT_NAME := dot_java
PRODUCT_BRAND := motorola
PRODUCT_MODEL := moto g(20)
PRODUCT_MANUFACTURER := motorola

PRODUCT_GMS_CLIENTID_BASE := android-motorola

PRODUCT_BUILD_PROP_OVERRIDES += \
    TARGET_DEVICE=java \
    PRODUCT_NAME=java \
    PRIVATE_BUILD_DESC="java_retail-user 11 RTAS31.68-66-3 66-3 release-keys"

BUILD_FINGERPRINT := "motorola/java_retail/java:11/RTAS31.68-66-3/66-3:user/release-keys"

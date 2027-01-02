#
# Copyright (C) 2021-2024 The LineageOS Project
#
# SPDX-License-Identifier: Apache-2.0
#

# A/B
TARGET_IS_VAB := true

# Snapdragon 870 platform configuration
$(call inherit-product, device/xiaomi/munch/kona.mk)

# AAPT
PRODUCT_AAPT_CONFIG := normal
PRODUCT_AAPT_PREF_CONFIG := xxhdpi

# Boot animation
TARGET_SCREEN_HEIGHT := 2400
TARGET_SCREEN_WIDTH := 1080

# Camera
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/camera/camera_cnf.txt:$(TARGET_COPY_OUT_VENDOR)/etc/camera/camera_cnf.txt

PRODUCT_PACKAGES += \
    libpiex_shim

# Init
$(call soong_config_set,xiaomi_kona,variant_lib,//$(LOCAL_PATH):libvariant_xiaomi_munch)

# Overlays
PRODUCT_PACKAGES += \
    FrameworkResOverlayDevice \
    LineageSettingsOverlayDevice \
    LineageSystemUIOverlayDevice \
    SettingsOverlayDevice \
    SystemUIOverlayDevice

# Shipping API level
PRODUCT_SHIPPING_API_LEVEL := 31

# Inherit from vendor blobs
$(call inherit-product, vendor/xiaomi/munch/munch-vendor.mk)

# Shared v33 AHandler ABI for DMS, SoftOMX and Dolby Vision.
PRODUCT_PACKAGES += libstagefright_foundation-v33.vendor

# Dolby Atmos
PRODUCT_PACKAGES += XiaomiDolby

# OMX reads the Kona variant independently of Codec2.
PRODUCT_PACKAGES += libkona_ac4_plugin

PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/media/media_codecs_kona.xml:$(TARGET_COPY_OUT_VENDOR)/etc/media_codecs_kona.xml

# Stock K40S panel brightness and SDR-to-HDR mapping (OS1.0.15.0.ULMCNXM)
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/configs/display_id_4630946736638489729.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/displayconfig/display_id_4630946736638489729.xml

# Dolby Vision
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/configs/dolby_vision.cfg:$(TARGET_COPY_OUT_VENDOR)/etc/dolby_vision.cfg \
    $(LOCAL_PATH)/media/media_codecs_dolby_vision.xml:$(TARGET_COPY_OUT_VENDOR)/etc/media_codecs_dolby_vision.xml

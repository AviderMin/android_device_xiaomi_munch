# Redmi K40S / POCO F4 (munch)

Standalone device configuration for AviumUI 17.2. The platform settings in
kona.mk and BoardConfig.mk are part of this checkout. No separate Xiaomi
SM8250 device or vendor tree is required.

| Checkout | Repository | Branch |
| --- | --- | --- |
| device/xiaomi/munch | AviderMin/android_device_xiaomi_munch | avium-17.2 |
| vendor/xiaomi/munch | AviderMin/proprietary_vendor_xiaomi_munch | avium-17.2 |
| hardware/xiaomi | LineageOS/android_hardware_xiaomi | lineage-24.0 |
| kernel/xiaomi/munch | AviderMin/android_kernel_xiaomi_munch | NijikaX-main |

Use the AviumUI avium-17.2 manifest. From the synced source root run
`source build/envsetup.sh` and `avium_build munch userdebug`.
The kernel checkout must provide arch/arm64/configs/munch_defconfig.

The merge retains the original history of LineageOS/android_device_xiaomi_munch
(lineage-23.2) and LineageOS/android_device_xiaomi_sm8250-common (lineage-24.0).
The matching vendor branch combines the stock munch files with TheMuppets
lineage-24.0 platform files. Keep the pinned sources listed in the extraction
lists when refreshing blobs.

Initial port. Build and device validation are pending.

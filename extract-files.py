#!/usr/bin/env -S PYTHONPATH=../../../tools/extract-utils python3
#
# SPDX-FileCopyrightText: 2024 The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

from extract_utils.main import (
    ExtractUtils,
    ExtractUtilsModule,
)
from extract_utils.fixups_blob import (
    blob_fixup,
    blob_fixups_user_type,
)
from extract_utils.fixups_lib import (
    lib_fixups,
    lib_fixups_user_type,
)

blob_fixups: blob_fixups_user_type = {
    # IMS video uses the legacy Surface constructor.
    'system_ext/lib64/lib-imsvideocodec.so': blob_fixup()
        .add_needed('libgui_shim.so'),
    # WFD needs the legacy Surface and createVirtualDisplay signatures.
    'system_ext/lib64/libwfdmmsrc_system.so': blob_fixup()
        .add_needed('libgui_shim.so'),
    # Legacy HIDL WorkBundle conversion uses the pre-template BufferPoolSender.
    'vendor/lib/c2.dolby.client.so': blob_fixup()
        .add_needed('libcodec2_shim.so'),
    'vendor/etc/vintf/manifest/c2_manifest_vendor.xml': blob_fixup()
        .regex_replace(r' *<instance>dolby</instance>\n', '')
        .regex_replace(
            r'(<instance>default</instance>)',
            r'\1\n            <instance>dolby</instance>',
        ),
    # The 32-bit Dolby decoder allocates an Android 13 GraphicBuffer by its old size.
    'vendor/lib/libdolbyvision.so': blob_fixup()
        .replace_needed('libstagefright_foundation.so', 'libstagefright_foundation-v33.so')
        .binary_regex_replace(rb'_Znwj\x00', b'dvnew\x00')
        .add_needed('libmunch_dv_alloc.so'),
    # Stock SoftOMX uses the old mapper signatures and v33 AHandler layout.
    'vendor/lib/libstagefright_softomx.so': blob_fixup()
        .patchelf_version('0_17_2')
        .replace_needed('libstagefright_foundation.so', 'libstagefright_foundation-v33.so')
        .add_needed('libui_shim.so'),
    (
        'vendor/lib/libstagefrightdolby.so',
        'vendor/lib/libstagefright_soft_ddpdec.so',
    ): blob_fixup().patchelf_version('0_17_2').replace_needed(
        'libstagefright_foundation.so', 'libstagefright_foundation-v33.so'
    ),
    # The stock DMS EventHandler requires the v33 AHandler layout.
    'vendor/lib64/libdlbdsservice.so': blob_fixup()
        .replace_needed('libstagefright_foundation.so', 'libstagefright_foundation-v33.so'),
    # Resolve GEF callbacks against the loaded stock HAL, not the Kona fallback.
    'vendor/lib/libqtigef.so': blob_fixup()
        .binary_regex_replace(
            rb'/vendor/lib/hw/audio\.primary\.%s\.so',
            b'audio.primary.munch.so'.ljust(len(b'/vendor/lib/hw/audio.primary.%s.so'), b'\x00'),
        ),
    # Dolby Vision uses the 32-bit v33 media ABI.
    (
        'vendor/lib/c2.dolby.egl.so',
        'vendor/lib/c2.dolby.hevc.enc.so',
    ): blob_fixup().replace_needed(
        'libstagefright_foundation.so', 'libstagefright_foundation-v33.so'
    ),
    # Report BT.2020 / ST2084 PQ limited-range color aspects matching the PQ dolby_vision.cfg.
    (
        'vendor/lib/c2.dolby.hevc.dec.so',
        'vendor/lib/c2.dolby.hevc.sec.dec.so',
    ): blob_fixup()
        .replace_needed('libstagefright_foundation.so', 'libstagefright_foundation-v33.so')
        .binary_regex_replace(
            b'\x0b\xf0\xea\xea\x03\x21\x14\x22\x10\x90\x01\x61\x01\x46\x01\xf9\x02\xaa\x01\x22\x0a\x60\xd4\xe9',
            b'\x0b\xf0\xea\xea\x06\x21\x14\x22\x10\x90\x01\x61\x01\x46\x01\xf9\x02\xaa\x05\x22\x0a\x60\xd4\xe9',
        )
        .binary_regex_replace(
            b'\x02\x00\x00\x00\x01\x00\x00\x00\x03\x00\x00\x00\x01\x00\x00\x00\x18\x00\x00\x00\x09\x18\x00\xd2\x02\x00\x00\x00\x01\x00\x00\x00',
            b'\x02\x00\x00\x00\x06\x00\x00\x00\x06\x00\x00\x00\x05\x00\x00\x00\x18\x00\x00\x00\x09\x18\x00\xd2\x02\x00\x00\x00\x06\x00\x00\x00',
        ),
    # Refresh the GPU target on active video frames when rotated 10-bit video falls back to GPU.
    'vendor/lib64/libsdmextension.so': blob_fixup()
        .binary_regex_replace(
            b'\x20\x00\x80\x52\x69\x01\x08\x37\x48\xfb\x07\x36\x09\x00\x00\x14',
            b'\x20\x00\x80\x52\x69\x01\x08\x37\x48\xfb\x17\x36\x09\x00\x00\x14',
        ),
    'system/framework/WfdCommon.jar': blob_fixup()
        .apktool_patch('blob-patches/WfdCommon.patch'),
    'system_ext/lib64/libwfdservice.so': blob_fixup()
        .replace_needed('android.media.audio.common.types-V4-cpp.so', 'android.media.audio.common.types-V6-cpp.so'),
    'vendor/etc/init/init.mi_thermald.rc': blob_fixup()
        .regex_replace('.*seclabel u:r:mi_thermald:s0\n', ''),
    'vendor/etc/seccomp_policy/atfwd@2.0.policy': blob_fixup()
        .add_line_if_missing('gettid: 1'),
    'vendor/lib64/libril-qc-hal-qmi.so': blob_fixup()
        .binary_regex_replace(b'ro.product.vendor.device', b'ro.vendor.radio.midevice'),
    'vendor/lib64/libwvhidl.so': blob_fixup()
        .add_needed('libcrypto_shim.so'),
    'vendor/lib64/mediadrm/libwvdrmengine.so': blob_fixup()
        .add_needed('libcrypto_shim.so'),
    'vendor/etc/init/init.batterysecret.rc': blob_fixup()
        .regex_replace('.*seclabel u:r:batterysecret:s0\n', ''),
    'vendor/etc/libnfc-nci.conf': blob_fixup()
        .add_line_if_missing('LEGACY_MIFARE_READER=1'),
    'vendor/lib/libaudioroute_ext.so': blob_fixup()
        .replace_needed('libaudioroute.so', 'libaudioroute-v34.so'),
    'vendor/lib/hw/audio.primary.munch.so': blob_fixup()
        .binary_regex_replace(
            b'/vendor/lib/liba2dpoffload.so',
            b'liba2dpoffload_munch.so\x00\x00\x00\x00\x00\x00',
        )
        .binary_regex_replace(
            rb'/vendor/lib/libssrec\.so',
            b'libssrec_munch.so'.ljust(len(b'/vendor/lib/libssrec.so'), b'\x00'),
        )
        .replace_needed('libaudioroute.so', 'libaudioroute-v34.so'),
    'vendor/lib64/camera/components/com.mi.node.watermark.so': blob_fixup()
        .add_needed('libpiex_shim.so'),
    'vendor/lib64/hw/camera.qcom.so': blob_fixup()
        .binary_regex_replace(
            b'\x73\x74\x5F\x6C\x69\x63\x65\x6E\x73\x65\x2E\x6C\x69\x63',
            b'\x63\x61\x6D\x65\x72\x61\x5F\x63\x6E\x66\x2E\x74\x78\x74',
        ),
    (
        'vendor/lib64/libMIAIHDRhvx_interface.so',
        'vendor/lib64/libarcsoft_hdrplus_hvx_stub.so',
    ): blob_fixup()
        .clear_symbol_version('remote_handle_close')
        .clear_symbol_version('remote_handle_invoke')
        .clear_symbol_version('remote_handle_open'),
    (
        'vendor/lib64/libarcsoft_super_night_raw.so',
    ) : blob_fixup()
        .clear_symbol_version('rpcmem_alloc')
        .clear_symbol_version('rpcmem_free')
        .clear_symbol_version('rpcmem_to_fd'),
    'vendor/lib64/vendor.qti.hardware.camera.postproc@1.0-service-impl.so': blob_fixup()
        .binary_regex_replace(b'\x9A\x0A\x00\x94', b'\x1F\x20\x03\xD5'),
}  # fmt: skip


def lib_fixup_vendor_suffix(lib: str, partition: str, *args, **kwargs):
    return f'{lib}_{partition}' if partition == 'vendor' else None


lib_fixups: lib_fixups_user_type = {
    **lib_fixups,
    'libstagefright_softomx': lambda lib, partition, *args: f'{lib}_munch' if partition == 'vendor' else None,
    'libaudiofoundation': lambda lib, partition: 'libaudiofoundation_system' if partition == 'system_ext' else None,
    (
        'com.qualcomm.qti.dpm.api@1.0',
        'libmmosal',
        'vendor.qti.hardware.wifidisplaysession@1.0',
        'vendor.qti.imsrtpservice@3.0',
    ): lib_fixup_vendor_suffix,
}

namespace_imports = [
    'device/xiaomi/munch',
    'hardware/qcom-caf/common/libqti-perfd-client',
    'hardware/qcom-caf/sm8250',
    'hardware/qcom-caf/wlan',
    'hardware/xiaomi',
    'vendor/qcom/opensource/commonsys-intf/display',
    'vendor/qcom/opensource/commonsys/display',
    'vendor/qcom/opensource/dataservices',
    'vendor/qcom/opensource/display',
]

module = ExtractUtilsModule(
    'munch',
    'xiaomi',
    blob_fixups=blob_fixups,
    lib_fixups=lib_fixups,
    namespace_imports=namespace_imports,
)

module.add_proprietary_file('proprietary-files-phone.txt')

if __name__ == '__main__':
    utils = ExtractUtils.device(module)
    utils.run()

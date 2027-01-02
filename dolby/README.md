# Dolby Atmos for munch

Controller source: [xiaomi-sm8450-marble/android_hardware_dolby](https://github.com/xiaomi-sm8450-marble/android_hardware_dolby/tree/115df015fcf68ec8bcd8ebaa8ab4e40957f46024/dolby).
The dolby/ subtree was split at that revision with git subtree split and merged without squashing.
The controller uses the DAP AudioEffect UUID on session 0. No upstream binary bundle is used.

Stock source: munch_images_OS1.0.15.0.ULMCNXM_14.0.zip.
DAX version: DAX3_3.6.0.12_r1. See the Dolby section of proprietary-files.txt for the pinned files.
The vendor init script creates /data/vendor/dolby. The stock VINTF fragment declares IDms/default.
The audio HAL loads 32-bit libhwdap via audio_effects.xml.
DMS handles audio effects. Do not enable the legacy DS2 path.

The device extraction rules redirect libdlbdsservice.so to the v33
Stagefright foundation library. A mismatched AHandler layout can keep
the DMS event thread busy even during silence. The 32-bit libqtigef.so
must resolve audio.primary.munch.so so DAP callbacks reach the active HAL.
Keep both patched blobs and the generated Vendor Android.bp together.

After flashing, check the service, then play media while switching profiles in Settings or the QS tile.
Verify speaker, wired/USB and Bluetooth playback, reboot persistence and absence of new SELinux denials.

```sh
adb shell getprop init.svc.dms-hal-2-0
adb shell lshal | grep vendor.dolby.hardware.dms
adb shell dumpsys media.audio_flinger | grep -iE '9d4921da|dolby|dap'
adb shell pm path org.lunaris.dolby
```

With root, verify that DMS maps /vendor/lib64/libstagefright_foundation-v33.so
and check that no thread sustains one CPU core at idle or after a profile switch.
Disable any temporary Dolby test module before this ROM check.

```sh
adb shell 'su -c "grep stagefright_foundation /proc/$(pidof vendor.dolby.hardware.dms@2.0-service)/maps"'
adb shell 'top -H -b -d 2 -n 6 -p $(pidof vendor.dolby.hardware.dms@2.0-service)'
```

## Dolby Digital audio tracks

The Kona OMX list exposes the stock munch AC-3, E-AC-3 and E-AC-3 JOC
decoders. The 32-bit vendor plugin is loaded through libstagefrighthw.so.
Keep the SoftOMX mapper shim and v33 foundation dependency together.
TrueHD is not advertised.

AC-4 uses a separate 32-bit software plugin, OMX.kona.ac4.decoder. It
accepts 48 kHz stereo channel-coded audio and returns interleaved PCM16.
It does not provide Dolby Atmos object rendering. The stock AC-4 component
requires a private ACodec initialization table that AOSP does not supply.
Keep its library out of the vendor plugin directory.

After boot, select audio/ac4 with two channels using MediaCodecList. Verify
the canonical component name and decode ExoPlayer's sample_ac4.mp4 through
EOS. Before container trimming, expect 19 frames of 1920 stereo samples,
145920 bytes total, with nonzero audio near the end. Repeat after a seek.
See media/ac4/NOTICE and upstream/LICENSE for redistribution requirements.

After boot, verify `adb shell getprop vendor.media.omx` returns 1 and
`adb shell lshal | grep android.hardware.media.omx` lists both IOmx and
IOmxStore. Check the three audio MIME types with MediaCodecList, then
decode real samples to PCM. Test JOC explicitly as well as the default
extractor path, which may report the track as audio/eac3. DAP registration
alone cannot verify audio track decoding or object rendering.

## Dolby Vision playback

The device tree ships a tuned `configs/dolby_vision.cfg` targeting the K40S
900-nit OLED calibration with 10-bit ST2084 PQ BT.2020 output in `P010_UBWC`
via Adreno `GL_EXT_YUV_target`. The ten HEVC Codec2 files come from marble
OS3.0.5.0.VMRCNXM. For a fresh munch extraction, overlay only those ten raw
paths from marble on a staging copy of the munch dump before extraction.
Keep the original munch C2 manifest. The display override requires an
internal HDR10 panel and a non-alias Dolby decoder advertising Profiles 5
and 8. Keep the QTI component on video/hevc. Its former Dolby alias shadowed
the actual decoder and exposed HEVC profile numbers.

The 32-bit Dolby library uses libmunch_dv_alloc for its legacy GraphicBuffer
allocation. Extraction also patches `c2.dolby.hevc.dec.so` and
`c2.dolby.hevc.sec.dec.so` to report `BT2020_ITU_PQ` color aspects matching
the PQ config, and patches `libsdmextension.so` (`NeedsFrameBufferRefresh`)
alongside `vendor.display.enable_hdr10_gpu_target=1` so rotated 10-bit video
layers fall back cleanly to a 10-bit `RGBA_1010102_UBWC` (`BT2020_PQ`) GPU
target without freezing while UI overlays stay on hardware SDE. Keep the
extraction fixups, `libmunch_dv_alloc`, `configs/dolby_vision.cfg`, and
pinned blobs in sync. Route HEVC base layers without RPU metadata to
video/hevc. Sending those frames as Dolby Vision can restart the proprietary
decoder service.

After reboot check the service, component store and display capabilities.

    adb shell getprop init.svc.dolbycodec2
    adb shell lshal | grep IComponentStore/dolby
    adb shell dumpsys display | grep -i hdr
    adb logcat -d -s DolbyVision

Play known Profile 5 and Profile 8 HEVC clips. Check the active decoder
with MediaCodec.getCanonicalName() and CCodec logs, then inspect colors,
highlights and HDR10/SDR fallback.
A reported HDR type alone cannot verify dynamic metadata processing.

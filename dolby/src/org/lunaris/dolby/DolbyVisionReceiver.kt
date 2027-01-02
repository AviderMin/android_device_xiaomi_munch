/*
 * SPDX-License-Identifier: Apache-2.0
 */
package org.lunaris.dolby

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.hardware.display.DisplayManager
import android.media.MediaCodecInfo.CodecProfileLevel
import android.media.MediaCodecList
import android.media.MediaFormat
import android.os.UserHandle
import android.util.Log
import android.view.Display
import android.view.Display.HdrCapabilities
import kotlin.concurrent.thread

/** The Qualcomm composer filters Dolby Vision from the built-in panel's HDR list. */
class DolbyVisionReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action != Intent.ACTION_BOOT_COMPLETED ||
            UserHandle.myUserId() != UserHandle.USER_SYSTEM) return

        val result = goAsync()
        thread(name = "DolbyVision") {
            try {
                val manager = context.getSystemService(DisplayManager::class.java) ?: return@thread
                val panel = manager.getDisplay(Display.DEFAULT_DISPLAY) ?: return@thread
                if (!panel.isInternal) return@thread
                val types = panel.mode.supportedHdrTypes
                if (HdrCapabilities.HDR_TYPE_HDR10 !in types ||
                    HdrCapabilities.HDR_TYPE_DOLBY_VISION in types) return@thread

                val mime = MediaFormat.MIMETYPE_VIDEO_DOLBY_VISION
                val available = MediaCodecList(MediaCodecList.REGULAR_CODECS).codecInfos.any {
                    if (it.isEncoder || it.isAlias || it.canonicalName != "c2.dolby.decoder.hevc" ||
                        mime !in it.supportedTypes) return@any false
                    val caps = it.getCapabilitiesForType(mime)
                    val profiles = caps.profileLevels.map { level -> level.profile }
                    caps.videoCapabilities != null &&
                        CodecProfileLevel.DolbyVisionProfileDvheStn in profiles &&
                        CodecProfileLevel.DolbyVisionProfileDvheSt in profiles
                }
                if (!available) {
                    Log.w(TAG, "Dolby HEVC decoder unavailable, keeping the panel HDR list")
                    return@thread
                }
                manager.overrideHdrTypes(panel.displayId, types + HdrCapabilities.HDR_TYPE_DOLBY_VISION)
                Log.i(TAG, "Enabled Dolby Vision on the internal HDR display")
            } catch (e: RuntimeException) {
                Log.w(TAG, "Unable to update display HDR capabilities", e)
            } finally {
                result.finish()
            }
        }
    }

    private companion object {
        const val TAG = "DolbyVision"
    }
}

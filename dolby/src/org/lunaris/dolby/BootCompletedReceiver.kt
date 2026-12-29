/*
 * Copyright (C) 2024-2025 Lunaris AOSP
 * SPDX-License-Identifier: Apache-2.0
 */

package org.lunaris.dolby

import android.content.BroadcastReceiver
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.provider.Settings
import android.util.Log
import org.lunaris.dolby.data.DolbyRepository
import org.lunaris.dolby.service.AppProfileMonitorService
import org.lunaris.dolby.service.DolbyNotificationListener

class BootCompletedReceiver : BroadcastReceiver() {

    override fun onReceive(context: Context, intent: Intent) {
        Log.d(TAG, "Received intent: ${intent.action}")
        when (intent.action) {
            Intent.ACTION_LOCKED_BOOT_COMPLETED,
            Intent.ACTION_BOOT_COMPLETED -> {
                try {
                    val prefs = context.getSharedPreferences("dolby_prefs", Context.MODE_PRIVATE)
                    val repository = DolbyRepository(context)
                    val enabled = prefs.getBoolean(DolbyConstants.PREF_ENABLE, repository.getDolbyEnabled())
                    val profile = prefs.getString(DolbyConstants.PREF_PROFILE, null)?.toIntOrNull()
                        ?: repository.getCurrentProfile()

                    if (enabled) {
                        repository.setCurrentProfile(profile)
                        restoreProfileSettings(repository, context, profile)
                    }
                    if (prefs.contains(DolbyConstants.PREF_ENABLE)) {
                        repository.setDolbyEnabled(enabled)
                    }

                    if (prefs.getBoolean("app_profile_monitoring_enabled", false)) {
                        AppProfileMonitorService.startMonitoring(context)
                    }

                    if (isNotificationListenerEnabled(context)) {
                        requestNotificationListenerRebind(context)
                    }

                    Log.d(TAG, "Dolby initialized: enabled=$enabled, profile=$profile")
                } catch (e: Exception) {
                    Log.e(TAG, "Failed to initialize Dolby", e)
                }
            }
        }
    }

    private fun restoreProfileSettings(repository: DolbyRepository, context: Context, profile: Int) {
        try {
            val prefs = context.getSharedPreferences("profile_$profile", Context.MODE_PRIVATE)

            // Preserve the device DAX defaults for every setting the user has not changed.
            val saved = prefs.all
            (saved[DolbyConstants.PREF_IEQ] as? String)?.toIntOrNull()?.let {
                repository.setIeqPreset(profile, it)
            }
            (saved[DolbyConstants.PREF_HP_VIRTUALIZER] as? Boolean)?.let {
                repository.setHeadphoneVirtualizerEnabled(profile, it)
            }
            (saved[DolbyConstants.PREF_SPK_VIRTUALIZER] as? Boolean)?.let {
                repository.setSpeakerVirtualizerEnabled(profile, it)
            }
            (saved[DolbyConstants.PREF_STEREO_WIDENING] as? Int)?.let {
                repository.setStereoWideningAmount(profile, it)
            }
            (saved[DolbyConstants.PREF_DIALOGUE] as? Boolean)?.let {
                repository.setDialogueEnhancerEnabled(profile, it)
            }
            (saved[DolbyConstants.PREF_DIALOGUE_AMOUNT] as? Int)?.let {
                repository.setDialogueEnhancerAmount(profile, it)
            }
            (saved[DolbyConstants.PREF_VOLUME] as? Boolean)?.let {
                repository.setVolumeLevelerEnabled(profile, it)
            }
            // setCurrentProfile already restored saved EQ gains, including bass and treble.
            Log.d(TAG, "Successfully restored all settings for profile $profile")
        } catch (e: Exception) {
            Log.e(TAG, "Failed to restore profile settings", e)
        }
    }

    private fun isNotificationListenerEnabled(context: Context): Boolean {
        val cn = ComponentName(context, DolbyNotificationListener::class.java)
        val flat = Settings.Secure.getString(context.contentResolver, "enabled_notification_listeners")
        return flat?.contains(cn.flattenToString()) == true
    }

    private fun requestNotificationListenerRebind(context: Context) {
        try {
            val cn = ComponentName(context, DolbyNotificationListener::class.java)
            DolbyNotificationListener::class.java.getMethod(
                "requestRebind",
                ComponentName::class.java
            ).invoke(null, cn)
            Log.d(TAG, "Requested notification listener rebind")
        } catch (e: Exception) {
            Log.e(TAG, "Failed to request notification listener rebind", e)
        }
    }

    companion object {
        private const val TAG = "Dolby-Boot"
    }
}

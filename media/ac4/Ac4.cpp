// SPDX-License-Identifier: GPL-3.0-or-later
#include <OMX_Core.h>
#include <OMX_Audio.h>
#include <OMX_AudioExt.h>
#include <OMX_IndexExt.h>
#include <media/hardware/OMXPluginBase.h>
#include <media/stagefright/omx/SimpleSoftOMXComponent.h>
#include <speex/speex_resampler.h>

#include <cstring>
extern "C" {
void* ac4_new();
void ac4_drop(void*);
int ac4_decode(void*, const uint8_t*, size_t, int16_t*, uint32_t*);
}
namespace android {
namespace {
constexpr char kName[] = "OMX.kona.ac4.decoder";
constexpr char kRole[] = "audio_decoder.ac4";
constexpr unsigned kPcmBytes = 2048 * 2 * sizeof(int16_t);
class Decoder final : public SimpleSoftOMXComponent {
  void* state = nullptr;
  SpeexResamplerState* resampler = nullptr;
  int16_t samples[4096]{};
  bool failed = false;

 public:
  Decoder(const OMX_CALLBACKTYPE* callbacks, OMX_PTR app,
          OMX_COMPONENTTYPE** component)
      : SimpleSoftOMXComponent(kName, callbacks, app, component) {
    for (unsigned i = 0; i < 2; ++i) {
      OMX_PARAM_PORTDEFINITIONTYPE p{};
      p.nSize = sizeof(p);
      p.nVersion.s.nVersionMajor = 1;
      p.nPortIndex = i;
      p.eDir = i ? OMX_DirOutput : OMX_DirInput;
      p.nBufferCountMin = p.nBufferCountActual = 4;
      p.nBufferSize = i ? kPcmBytes : 32768;
      p.bEnabled = OMX_TRUE;
      p.eDomain = OMX_PortDomainAudio;
      p.nBufferAlignment = 2;
      p.format.audio.cMIMEType =
          const_cast<char*>(i ? "audio/raw" : "audio/ac4");
      p.format.audio.eEncoding =
          i ? OMX_AUDIO_CodingPCM
            : static_cast<OMX_AUDIO_CODINGTYPE>(OMX_AUDIO_CodingAndroidAC4);
      addPort(p);
    }
  }
  ~Decoder() override { clear(); }
  void clear() {
    ac4_drop(state);
    state = nullptr;
    if (resampler) speex_resampler_destroy(resampler);
    resampler = nullptr;
  }
  void onReset() override {
    clear();
    failed = false;
  }
  void onPortFlushCompleted(OMX_U32 index) override {
    if (!index) onReset();
  }
  OMX_ERRORTYPE internalGetParameter(OMX_INDEXTYPE index,
                                     OMX_PTR data) override {
    if (int(index) == OMX_IndexParamAudioAndroidAc4) {
      auto p = static_cast<OMX_AUDIO_PARAM_ANDROID_AC4TYPE*>(data);
      if (!isValidOMXParam(p) || p->nPortIndex) return OMX_ErrorBadParameter;
      p->nChannels = 2;
      p->nSampleRate = 48000;
      return OMX_ErrorNone;
    }
    if (index == OMX_IndexParamAudioPcm) {
      auto p = static_cast<OMX_AUDIO_PARAM_PCMMODETYPE*>(data);
      if (!isValidOMXParam(p) || p->nPortIndex != 1)
        return OMX_ErrorBadParameter;
      p->nChannels = 2;
      p->nSamplingRate = 48000;
      p->nBitPerSample = 16;
      p->bInterleaved = OMX_TRUE;
      p->eEndian = OMX_EndianLittle;
      p->eNumData = OMX_NumericalDataSigned;
      p->ePCMMode = OMX_AUDIO_PCMModeLinear;
      p->eChannelMapping[0] = OMX_AUDIO_ChannelLF;
      p->eChannelMapping[1] = OMX_AUDIO_ChannelRF;
      return OMX_ErrorNone;
    }
    return SimpleSoftOMXComponent::internalGetParameter(index, data);
  }
  OMX_ERRORTYPE internalSetParameter(OMX_INDEXTYPE index,
                                     OMX_PTR data) override {
    if (int(index) == OMX_IndexParamAudioAndroidAc4) {
      auto p = static_cast<OMX_AUDIO_PARAM_ANDROID_AC4TYPE*>(data);
      return isValidOMXParam(p) && !p->nPortIndex && p->nChannels == 2 &&
                     p->nSampleRate == 48000
                 ? OMX_ErrorNone
                 : OMX_ErrorUnsupportedSetting;
    }
    if (index == OMX_IndexParamAudioPcm) {
      auto p = static_cast<OMX_AUDIO_PARAM_PCMMODETYPE*>(data);
      return isValidOMXParam(p) && p->nPortIndex == 1 && p->nChannels == 2 &&
                     p->nSamplingRate == 48000 && p->nBitPerSample == 16 &&
                     p->eNumData == OMX_NumericalDataSigned && p->bInterleaved &&
                     p->ePCMMode == OMX_AUDIO_PCMModeLinear
                 ? OMX_ErrorNone
                 : OMX_ErrorUnsupportedSetting;
    }
    if (index == OMX_IndexParamStandardComponentRole) {
      auto p = static_cast<OMX_PARAM_COMPONENTROLETYPE*>(data);
      return isValidOMXParam(p) && !memcmp(p->cRole, kRole, sizeof(kRole))
                 ? OMX_ErrorNone
                 : OMX_ErrorUnsupportedSetting;
    }
    return SimpleSoftOMXComponent::internalSetParameter(index, data);
  }
  int decode(const OMX_BUFFERHEADERTYPE& in, OMX_BUFFERHEADERTYPE& out) {
    if (!in.nFilledLen || (in.nFlags & OMX_BUFFERFLAG_CODECCONFIG)) return 0;
    if (in.nOffset > in.nAllocLen ||
        in.nFilledLen > in.nAllocLen - in.nOffset || in.nFilledLen > 32768 ||
        out.nAllocLen < kPcmBytes || !in.pBuffer || !out.pBuffer ||
        reinterpret_cast<uintptr_t>(out.pBuffer) % alignof(int16_t))
      return -1;
    if (!state) state = ac4_new();
    if (!state) return -1;
    uint32_t rate = 0;
    int n = ac4_decode(state, in.pBuffer + in.nOffset, in.nFilledLen, samples,
                       &rate);
    if (n <= 0) return n;
    if (rate == 48000) {
      if (resampler) return -1;
      memcpy(out.pBuffer, samples, 4 * n);
      return n;
    }
    if (!resampler)
      resampler = speex_resampler_init(2, rate, 48000, 5, nullptr);
    uint32_t used = n, produced = 2048;
    if (!resampler ||
        speex_resampler_process_interleaved_int(
            resampler, samples, &used, reinterpret_cast<int16_t*>(out.pBuffer),
            &produced) ||
        used != unsigned(n))
      return -1;
    return produced;
  }
  void onQueueFilled(OMX_U32) override {
    auto& inputs = getPortQueue(0);
    auto& outputs = getPortQueue(1);
    while (!failed && !inputs.empty() && !outputs.empty()) {
      auto i = *inputs.begin();
      auto o = *outputs.begin();
      auto in = i->mHeader;
      auto out = o->mHeader;
      int n = decode(*in, *out);
      auto eos = in->nFlags & OMX_BUFFERFLAG_EOS;
      auto time = in->nTimeStamp;
      inputs.erase(inputs.begin());
      i->mOwnedByUs = false;
      notifyEmptyBufferDone(in);
      if (n < 0) {
        failed = true;
        notify(OMX_EventError, OMX_ErrorStreamCorrupt, 0, nullptr);
        return;
      }
      if (!n && !eos) continue;
      out->nOffset = 0;
      out->nFilledLen = n * 4;
      out->nFlags = eos | OMX_BUFFERFLAG_ENDOFFRAME;
      out->nTimeStamp = time;
      outputs.erase(outputs.begin());
      o->mOwnedByUs = false;
      notifyFillBufferDone(out);
      if (eos) return;
    }
  }
};
struct Plugin final : OMXPluginBase {
  OMX_ERRORTYPE makeComponentInstance(const char* name,
                                      const OMX_CALLBACKTYPE* cb, OMX_PTR app,
                                      OMX_COMPONENTTYPE** c) override {
    if (strcmp(name, kName)) return OMX_ErrorInvalidComponentName;
    auto d = sp<Decoder>::make(cb, app, c);
    d->incStrong(this);
    return OMX_ErrorNone;
  }
  OMX_ERRORTYPE destroyComponentInstance(OMX_COMPONENTTYPE* c) override {
    auto d = static_cast<SoftOMXComponent*>(c->pComponentPrivate);
    d->prepareForDestruction();
    d->decStrong(this);
    return OMX_ErrorNone;
  }
  OMX_ERRORTYPE enumerateComponents(OMX_STRING name, size_t size,
                                    OMX_U32 index) override {
    if (index) return OMX_ErrorNoMore;
    if (size < sizeof(kName)) return OMX_ErrorBadParameter;
    memcpy(name, kName, sizeof(kName));
    return OMX_ErrorNone;
  }
  OMX_ERRORTYPE getRolesOfComponent(const char* name,
                                    Vector<String8>* roles) override {
    if (strcmp(name, kName)) return OMX_ErrorInvalidComponentName;
    roles->clear();
    roles->push(String8(kRole));
    return OMX_ErrorNone;
  }
};
}  // namespace
extern "C" __attribute__((visibility("default"))) OMXPluginBase*
createOMXPlugin() {
  return new Plugin;
}
extern "C" __attribute__((visibility("default"))) void destroyOMXPlugin(
    OMXPluginBase* p) {
  delete p;
}
}  // namespace android

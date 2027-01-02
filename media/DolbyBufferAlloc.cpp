// SPDX-License-Identifier: Apache-2.0

#include <cstddef>
#include <new>
#include <ui/GraphicBuffer.h>

// Only the pinned 32-bit libdolbyvision.so redirects its operator new here.
// PixelProcessingImpl::getGraphicBuffer reserves the old object size before
// calling the platform constructor. EGL also uses the platform destructor.
extern "C" void* dvnew(std::size_t size) {
    constexpr std::size_t kLegacyBufferSize = 160;
    if (size == kLegacyBufferSize && size < sizeof(android::GraphicBuffer)) {
        size = sizeof(android::GraphicBuffer);
    }
    return ::operator new(size);
}

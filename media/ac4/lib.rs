// SPDX-License-Identifier: GPL-3.0-or-later
//! Stereo AC-4 bridge for the Kona OMX component.
use baka_ac4_core::Ac4Decoder;
struct State {
    decoder: Ac4Decoder,
    pcm: Vec<Vec<f32>>,
}
#[unsafe(no_mangle)]
extern "C" fn ac4_new() -> *mut State {
    match Ac4Decoder::new() {
        Ok(decoder) => Box::into_raw(Box::new(State {
            decoder,
            pcm: Vec::new(),
        })),
        Err(_) => std::ptr::null_mut(),
    }
}
#[unsafe(no_mangle)]
unsafe extern "C" fn ac4_drop(state: *mut State) {
    if !state.is_null() {
        // SAFETY: Decoder::clear takes the sole pointer returned by ac4_new once.
        drop(unsafe { Box::from_raw(state) })
    }
}
#[unsafe(no_mangle)]
unsafe extern "C" fn ac4_decode(
    state: &mut State,
    data: *const u8,
    len: usize,
    out: &mut [i16; 4096],
    rate: &mut u32,
) -> i32 {
    // SAFETY: Decoder::decode checks the OMX range and retains the buffer until return.
    let packet = unsafe { std::slice::from_raw_parts(data, len) };
    let frame = match state.decoder.decode_frame_into(packet, &mut state.pcm) {
        Ok(Some(frame)) => frame,
        Ok(None) => return 0,
        Err(_) => return -1,
    };
    let n = frame.nb_samples as usize;
    if !(1..=2048).contains(&n)
        || !matches!(frame.sample_rate, 48000 | 51200)
        || state.pcm.len() != 2
        || state.pcm.iter().any(|p| p.len() != n)
    {
        return -1;
    }
    for (i, pair) in out[..n * 2].chunks_exact_mut(2).enumerate() {
        for (s, p) in pair.iter_mut().zip(&state.pcm) {
            if !p[i].is_finite() {
                return -1;
            }
            *s = (p[i] * 32768.).round() as i16;
        }
    }
    *rate = frame.sample_rate as u32;
    n as i32
}

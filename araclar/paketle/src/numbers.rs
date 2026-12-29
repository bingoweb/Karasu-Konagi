//! Numbers without the loss of one of them: each is told as its difference from the one before it in its own channel, the channels one after the other,
//! low bytes before high ones; then deflate. How wide a number is and how many stand together is tried out, not told. `src/kiyi/paket.ts` undoes it.
use flate2::{Compression, write::DeflateEncoder};
use serde::Deserialize;
use std::io::{Result, Write};

/// How the bytes were laid before they were deflated: bytes of a number and numbers that stand together; nought and nought: as they came.
pub type Way = (usize, usize);

const WAYS: [Way; 20] = [
    (0, 0),
    (1, 1),
    (1, 2),
    (1, 3),
    (1, 4),
    (1, 5),
    (1, 6),
    (1, 8),
    (2, 1),
    (2, 2),
    (2, 3),
    (2, 4),
    (2, 5),
    (2, 6),
    (2, 8),
    (4, 1),
    (4, 2),
    (4, 3),
    (4, 4),
    (4, 6),
];

fn deflate(raw: &[u8], level: u32) -> Result<Vec<u8>> {
    let mut out = DeflateEncoder::new(Vec::new(), Compression::new(level));
    out.write_all(raw)?;
    out.finish()
}

fn number(raw: &[u8], w: usize, i: usize) -> u32 {
    raw[i * w..(i + 1) * w]
        .iter()
        .rev()
        .fold(0, |v, &b| (v << 8) | u32::from(b))
}

/// The bytes laid that way; none where they do not go up in it.
pub fn lay(raw: &[u8], (w, c): Way) -> Option<Vec<u8>> {
    if w == 0 {
        return Some(raw.to_vec());
    }
    if !raw.len().is_multiple_of(w * c) {
        return None;
    }
    let (n, away) = (raw.len() / w, 32 - 8 * u32::try_from(w).ok()?);
    let mut out = vec![0; raw.len()];
    let mut j = 0;
    for k in 0..c {
        let mut last = 0;
        for i in (k..n).step_by(c) {
            let v = number(raw, w, i);
            let d = v.wrapping_sub(last);
            last = v;
            // small steps down are small numbers too: their sign goes to the lowest bit
            let z = if w == 1 {
                d
            } else {
                let s = (d << away).cast_signed() >> away;
                ((s << 1) ^ (s >> 31)).cast_unsigned()
            };
            for (b, byte) in z.to_le_bytes()[..w].iter().enumerate() {
                out[b * n + j] = *byte;
            }
            j += 1;
        }
    }
    Some(out)
}

/// What a table that may be told more coarsely is made of.
#[derive(Clone, Copy, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Kind {
    Half,
    Byte,
    Signed,
}

/// Rounds a table's numbers so that their lowest bits are nought: they pack better, and a light in the fog is not told to a thousandth.
pub fn coarser(raw: &mut [u8], kind: Kind, bits: u32) {
    let small = 1_u8 << bits;
    match kind {
        Kind::Half => halves(raw, bits),
        Kind::Byte => raw
            .iter_mut()
            .for_each(|v| *v = v.saturating_add(small / 2) & !(small - 1)),
        Kind::Signed => raw.iter_mut().for_each(|v| {
            *v = v
                .cast_signed()
                .saturating_add(small.cast_signed() / 2)
                .cast_unsigned()
                & !(small - 1);
        }),
    }
}

fn halves(raw: &mut [u8], bits: u32) {
    let step = 1_u16 << bits;
    for n in raw.as_chunks_mut::<2>().0 {
        let v = u16::from_le_bytes(*n);
        let (sign, size) = (v & 0x8000, v & 0x7fff);
        // what would be rounded up to infinity stays the greatest number there is
        *n = (sign | (size + step / 2).min(0x7bff) & !(step - 1)).to_le_bytes();
    }
}

/// The way that makes them smallest, and the packed bytes.
pub fn pack(raw: &[u8]) -> Result<(Way, Vec<u8>)> {
    let mut best: Option<(usize, Way)> = None;
    for way in WAYS {
        if let Some(laid) = lay(raw, way) {
            let size = deflate(&laid, 4)?.len();
            if best.is_none_or(|(b, _)| size < b) {
                best = Some((size, way));
            }
        }
    }
    let way = best.map_or((0, 0), |(_, way)| way);
    Ok((way, deflate(&lay(raw, way).unwrap_or_default(), 9)?))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn half_floats_are_rounded_and_never_grow_endless() {
        // 1.0, 1.0 and a hair, -0.5 and a bit more than half a step, the greatest one, nought
        let mut raw: Vec<u8> = [0x3c00_u16, 0x3c07, 0xb809, 0x7bff, 0]
            .into_iter()
            .flat_map(u16::to_le_bytes)
            .collect();
        coarser(&mut raw, Kind::Half, 4);
        let out: Vec<u16> = raw
            .as_chunks::<2>()
            .0
            .iter()
            .map(|n| u16::from_le_bytes(*n))
            .collect();
        assert_eq!(out, [0x3c00, 0x3c00, 0xb810, 0x7bf0, 0]);
    }

    #[test]
    fn bytes_are_rounded_with_and_without_a_sign_and_never_turn_over() {
        let mut raw = [0, 1, 2, 128, 254, 255];
        coarser(&mut raw, Kind::Byte, 2);
        assert_eq!(raw, [0, 0, 4, 128, 252, 252]);
        let mut raw = [0_i8, -1, -2, -3, 127, -128].map(i8::cast_unsigned);
        coarser(&mut raw, Kind::Signed, 2);
        assert_eq!(raw.map(u8::cast_signed), [0, 0, 0, -4, 124, -128]);
    }
    use std::io::Read;

    fn unlay(p: &[u8], (w, c): Way) -> Vec<u8> {
        if w == 0 {
            return p.to_vec();
        }
        let (n, away) = (p.len() / w, 32 - 8 * w);
        let mut out = vec![0; p.len()];
        let mut j = 0;
        for k in 0..c {
            let mut v = 0u32;
            for i in (k..n).step_by(c) {
                let z = (0..w).fold(0, |z, b| z | (u32::from(p[b * n + j]) << (8 * b)));
                v = v.wrapping_add(if w == 1 {
                    z
                } else {
                    (z >> 1) ^ (z & 1).wrapping_neg()
                }) << away
                    >> away;
                out[i * w..(i + 1) * w].copy_from_slice(&v.to_le_bytes()[..w]);
                j += 1;
            }
        }
        out
    }

    #[test]
    fn every_way_leads_back() {
        let mut seed = 7u32;
        let raw: Vec<u8> = (0..4800)
            .map(|_| {
                seed = seed.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
                seed.to_le_bytes()[3]
            })
            .collect();
        for way in WAYS
            .into_iter()
            .filter(|&(w, c)| w == 0 || raw.len().is_multiple_of(w * c))
        {
            assert_eq!(
                unlay(&lay(&raw, way).expect("it goes up"), way),
                raw,
                "{way:?}"
            );
        }
    }

    #[test]
    fn what_does_not_go_up_in_a_way_is_left_out() {
        assert!(lay(&[1, 2, 3], (2, 1)).is_none());
        let (way, packed) = pack(&[1, 2, 3]).expect("three bytes");
        let mut laid = Vec::new();
        flate2::read::DeflateDecoder::new(&packed[..])
            .read_to_end(&mut laid)
            .expect("deflated");
        assert_eq!(unlay(&laid, way), [1, 2, 3]);
    }

    #[test]
    fn a_slope_in_two_channels_is_found_and_nearly_vanishes() {
        let raw: Vec<u8> = (0..4000u16)
            .flat_map(|i| [i * 3, 60_000 - i * 7])
            .flat_map(u16::to_le_bytes)
            .collect();
        let (way, packed) = pack(&raw).expect("slopes");
        assert_eq!(way, (2, 2));
        assert!(packed.len() < raw.len() / 100);
    }

    #[test]
    fn the_page_undoes_the_same_bytes() {
        // these stand in test/kiyi/paket.test.ts as well
        assert_eq!(
            lay(&[10, 0, 255, 255, 7, 0, 0, 1], (2, 2)).expect("two by two"),
            [20, 5, 1, 2, 0, 0, 0, 2]
        );
    }
}

// SPDX-License-Identifier: GPL-3.0-or-later
// rustc --edition 2024 -O tools/world_mesh_build.rs
use std::cmp::Reverse;
use std::collections::BinaryHeap;
use std::fs::{File, remove_file};
use std::io::{self, BufReader, BufWriter, Read, Seek, Write};
use std::path::{Path, PathBuf};
use std::time::Instant;

const MAGIC: [u8; 8] = *b"BSBVH001";
const LEAF: usize = 12;
const SCALE: i32 = 512;
const LIMIT: i32 = 65536 * SCALE;
const MAX_TRIS: usize = (1 << 30) / 36;
const SEED: u64 = 0xcbf2_9ce4_8422_2325;
fn checksum(mut hash: u64, bytes: &[u8]) -> u64 {
    for &b in bytes {
        hash = (hash ^ u64::from(b)).wrapping_mul(0x100_0000_01b3);
    }
    hash
}

type Tri = [i32; 9];
const CHUNK: usize = 524288;

fn spread(mut x: u64) -> u64 {
    x = (x | x << 32) & 0x001f_0000_0000_ffff;
    x = (x | x << 16) & 0x001f_0000_ff00_00ff;
    x = (x | x << 8) & 0x100f_00f0_0f00_f00f;
    x = (x | x << 4) & 0x10c3_0c30_c30c_30c3;
    (x | x << 2) & 0x1249_2492_4924_9249
}

fn morton(t: &Tri) -> u64 {
    let mut k = 0;
    for i in 0..3 {
        let lo = t[i].min(t[i + 3]).min(t[i + 6]);
        let hi = t[i].max(t[i + 3]).max(t[i + 6]);
        let q = ((hi + lo) / 2 + LIMIT) as u64;
        k |= spread(q >> 6) << i;
        if hi - lo > 48 * SCALE {
            k |= 1 << 63;
        }
    }
    k
}

struct Scratch(PathBuf);
impl Drop for Scratch {
    fn drop(&mut self) {
        let _ = remove_file(&self.0);
    }
}

struct Run {
    input: BufReader<File>,
    left: usize,
    tri: Tri,
    _tmp: Scratch,
}
impl Run {
    fn read(&mut self) -> io::Result<Option<u64>> {
        if self.left == 0 {
            return Ok(None);
        }
        let mut bytes = [0; 36];
        self.input.read_exact(&mut bytes)?;
        for (x, b) in self.tri.iter_mut().zip(bytes.chunks_exact(4)) {
            *x = i32::from_le_bytes(b.try_into().unwrap());
        }
        self.left -= 1;
        Ok(Some(morton(&self.tri)))
    }
}

fn leaf(tris: &[Tri], dst: &mut Vec<u8>) -> bool {
    dst.clear();
    let mut lo = [LIMIT; 3];
    let mut hi = [-LIMIT; 3];
    for t in tris {
        for (i, &v) in t.iter().enumerate() {
            lo[i % 3] = lo[i % 3].min(v);
            hi[i % 3] = hi[i % 3].max(v);
        }
    }
    let wide = (0..3).any(|i| hi[i] - lo[i] > 65535);
    dst.push(wide as u8);
    if !wide {
        for x in lo {
            dst.extend_from_slice(&x.to_le_bytes());
        }
    }
    for t in tris {
        for (i, &x) in t.iter().enumerate() {
            if wide {
                dst.extend_from_slice(&x.to_le_bytes());
            } else {
                dst.extend_from_slice(&((x - lo[i % 3]) as u16).to_le_bytes());
            }
        }
    }
    wide
}

fn build(src: &Path, out: &Path, chunk: usize) -> io::Result<()> {
    let start = Instant::now();
    if out.try_exists()? {
        return Err(io::Error::other("output exists; choose a fresh path"));
    }
    let file = File::open(src)?;
    let len = file.metadata()?.len();
    if len == 0 || len % 36 != 0 || len / 36 > MAX_TRIS as u64 {
        return Err(io::Error::other(
            "expected raw XYZ float triples, maximum 1 GiB",
        ));
    }
    let mut input = BufReader::with_capacity(256 * 1024, file);
    let mut runs = Vec::new();
    let n = (len / 36) as usize;
    let mut block = Vec::with_capacity(chunk.min(n));
    let dir = out.parent().unwrap_or(Path::new("."));
    for base in (0..n).step_by(chunk) {
        block.clear();
        for index in base..n.min(base + chunk) {
            let mut raw = [0; 36];
            input.read_exact(&mut raw)?;
            let mut tri = [0; 9];
            for (v, b) in tri.iter_mut().zip(raw.chunks_exact(4)) {
                let x = f32::from_le_bytes(b.try_into().unwrap()) * SCALE as f32;
                if !x.is_finite() || x.abs() > LIMIT as f32 {
                    return Err(io::Error::other(format!(
                        "invalid coordinate in raw triangle {index}"
                    )));
                }
                *v = x.round() as i32;
            }
            block.push((morton(&tri), tri));
        }
        block.sort_unstable_by_key(|r| r.0);
        let path = dir.join(format!("bs-{}-{base}.run", std::process::id()));
        let mut tmp = BufWriter::with_capacity(256 * 1024, File::create_new(&path)?);
        let scratch = Scratch(path);
        for (_, t) in &block {
            let mut bytes = [0; 36];
            for (dest, v) in bytes.chunks_exact_mut(4).zip(t) {
                dest.copy_from_slice(&v.to_le_bytes());
            }
            tmp.write_all(&bytes)?;
        }
        tmp.flush()?;
        drop(tmp);
        runs.push(Run {
            input: BufReader::with_capacity(128 * 1024, File::open(&scratch.0)?),
            left: block.len(),
            tri: [0; 9],
            _tmp: scratch,
        });
        eprintln!(
            "sorted {}/{} at {:.1}s",
            base + block.len(),
            n,
            start.elapsed().as_secs_f32()
        );
    }
    if input.read(&mut [0])? != 0 {
        return Err(io::Error::other("source grew during build"));
    }
    drop(block);

    let mut heap = BinaryHeap::new();
    for (i, run) in runs.iter_mut().enumerate() {
        if let Some(key) = run.read()? {
            heap.push(Reverse((key, i)));
        }
    }
    let tmp = dir.join(format!("bs-{}.bvh.tmp", std::process::id()));
    let file = File::create_new(&tmp)?;
    let temp = Scratch(tmp);
    let mut sink = BufWriter::with_capacity(256 * 1024, file);
    sink.write_all(&[0; 24])?;
    let mut buf = Vec::with_capacity(LEAF);
    let mut bytes = Vec::with_capacity(LEAF * 36 + 1);
    let (mut hash, mut size, mut wide) = (SEED, 0u32, 0);
    for emitted in 1..=n {
        let Reverse((_, i)) = heap.pop().ok_or_else(|| io::Error::other("missing run"))?;
        let run = &mut runs[i];
        buf.push(run.tri);
        if let Some(key) = run.read()? {
            heap.push(Reverse((key, i)));
        }
        if buf.len() == LEAF || emitted == n {
            if leaf(&buf, &mut bytes) {
                wide += 1;
            }
            hash = checksum(hash, &bytes);
            size += bytes.len() as u32;
            sink.write_all(&bytes)?;
            buf.clear();
        }
    }
    sink.rewind()?;
    sink.write_all(&MAGIC)?;
    sink.write_all(&(n as u32).to_le_bytes())?;
    sink.write_all(&size.to_le_bytes())?;
    sink.write_all(&hash.to_le_bytes())?;
    sink.flush()?;
    sink.get_ref().sync_all()?;
    drop(sink);
    std::fs::hard_link(&temp.0, out)?;
    eprintln!(
        "{} triangles, {} wide leaves, {} bytes in {:.2}s",
        n,
        wide,
        size + 24,
        start.elapsed().as_secs_f32()
    );
    Ok(())
}

fn main() -> io::Result<()> {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    if args.len() != 2 {
        return Err(io::Error::other(
            "usage: world_mesh_build.exe INPUT.raw OUTPUT.bvh",
        ));
    }
    build(Path::new(&args[0]), Path::new(&args[1]), CHUNK)
}

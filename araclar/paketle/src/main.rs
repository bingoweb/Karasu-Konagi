//! Makes the raw data of a place small enough to be loaded: `paketle <recipe.json> <raw folder> <out folder> <varlik-listesi.json>`.
//!
//! Photographs and sheets of four numbers a point become AVIF (by ffmpeg), everything else keeps every number (`numbers.rs`). All of it is laid one after the other into parts,
//! in the order in which it is needed, and `dizin.json` says what lies where. The list of the project's heavy files is brought up to date with their sizes and sums.
mod numbers;

use rayon::prelude::*;
use serde::Deserialize;
use serde_json::{Map, Value, json};
use sha2::{Digest, Sha256};
use std::{
    cmp::Reverse,
    collections::BTreeMap,
    env,
    error::Error,
    fmt::Write as _,
    fs,
    io::Write,
    path::Path,
    process::{self, Command, Stdio},
    sync::{
        LazyLock,
        atomic::{AtomicUsize, Ordering},
    },
    thread,
};

type Res<T> = Result<T, Box<dyn Error + Send + Sync>>;
/// Its name and what is in it.
type File = (String, Vec<u8>);

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Recipe {
    /// Under which name the source document tells where all this comes from.
    source: String,
    /// A part is closed when it has so many bytes.
    part: usize,
    /// How names begin that are needed first, in their order.
    first: Vec<String>,
    /// How names begin that are asked for only later: they lie in parts of their own, behind all others.
    apart: Vec<String>,
    /// Files that nothing asks for, each by its whole name.
    without: Vec<String>,
    /// Tables that may be told more coarsely: what their numbers are, and how many of the lowest bits may go.
    coarse: BTreeMap<String, (numbers::Kind, u32)>,
    pictures: Vec<Picture>,
    sheets: BTreeMap<String, Sheets>,
}

/// Pictures whose names end so: how much may be lost (0 nothing … 63), and whether colour is kept at every point.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Picture {
    ends: String,
    loss: u8,
    full: bool,
}

/// Four bytes a point: so wide and high, so many sheets, so many of them side by side in one picture; the loss of the first three and of the fourth, which becomes a picture of its own.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Sheets {
    size: (usize, usize),
    #[serde(default = "one")]
    count: usize,
    #[serde(default = "one")]
    across: usize,
    loss: (u8, u8),
    full: bool,
}

fn one() -> usize {
    1
}

struct Packed {
    name: String,
    raw: usize,
    bytes: Vec<u8>,
    /// What stands in the index after the place: how it is to be undone.
    how: Vec<Value>,
}

const TOLD: [&str; 8] = [
    "-color_range",
    "pc",
    "-colorspace",
    "smpte170m",
    "-color_primaries",
    "bt709",
    "-color_trc",
    "iec61966-2-1",
];

static PICTURES: AtomicUsize = AtomicUsize::new(0);

/// A picture takes seconds: what has been packed before lies here, named by what went in and how.
const KEPT: &str = "var/paketle";

/// Which ffmpeg this is: another one makes other pictures.
static MAKER: LazyLock<String> = LazyLock::new(|| {
    let told = Command::new("ffmpeg")
        .arg("-version")
        .output()
        .map_or_default(|o| o.stdout);
    String::from_utf8_lossy(&told)
        .lines()
        .next()
        .unwrap_or_default()
        .into()
});

fn avif(form_of_input: &[&str], input: &[u8], loss: u8, form: &str) -> Res<Vec<u8>> {
    let filter = format!(
        "scale=out_color_matrix=bt601:out_range=pc:flags=accurate_rnd+full_chroma_int,format={form}"
    );
    let how: Vec<&str> = [
        form_of_input,
        &[
            "-i",
            "pipe:0",
            "-vf",
            &filter,
            "-frames:v",
            "1",
            "-map_metadata",
            "-1",
        ],
        &TOLD,
        &[
            "-c:v",
            "libaom-av1",
            "-still-picture",
            "1",
            "-cpu-used",
            "6",
            "-crf",
        ],
    ]
    .concat();
    let kept = Path::new(KEPT).join(format!(
        "{}.avif",
        sum(&[MAKER.as_bytes(), how.join(" ").as_bytes(), &[loss], input].concat())?
    ));
    if let Ok(bytes) = fs::read(&kept) {
        return Ok(bytes);
    }
    // ffmpeg writes the head of an AVIF last, so it needs a file and no pipe
    let made = Path::new(KEPT).join(format!(
        "{}-{}.avif",
        process::id(),
        PICTURES.fetch_add(1, Ordering::Relaxed)
    ));
    let mut child = Command::new("ffmpeg")
        .args(["-v", "error", "-y"])
        .args(how)
        .args([&loss.to_string(), "-threads", "2", "-f", "avif"])
        .arg(&made)
        .stdin(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()?;
    let pipe = child.stdin.take();
    let done = thread::scope(|s| {
        s.spawn(move || pipe.map(|mut pipe| pipe.write_all(input)));
        child.wait_with_output()
    })?;
    if !done.status.success() {
        let _ = fs::remove_file(&made);
        return Err(format!("ffmpeg: {}", String::from_utf8_lossy(&done.stderr)).into());
    }
    fs::rename(&made, &kept)?;
    Ok(fs::read(&kept)?)
}

fn sum(bytes: &[u8]) -> Res<String> {
    let mut sum = String::new();
    for b in Sha256::digest(bytes) {
        write!(sum, "{b:02x}")?;
    }
    Ok(sum)
}

struct Spread {
    size: String,
    three: Vec<u8>,
    fourth: Vec<u8>,
}

/// The sheets side by side and one above the other as one picture: its three colours, and its fourth channel.
fn spread(raw: &[u8], s: &Sheets) -> Res<Spread> {
    let (w, h) = s.size;
    if raw.len() != w * h * 4 * s.count {
        return Err(format!(
            "{} bytes are not {} sheets of {w} × {h}",
            raw.len(),
            s.count
        )
        .into());
    }
    let (wide, high) = (w * s.across, h * s.count.div_ceil(s.across));
    let (mut three, mut fourth) = (vec![0; wide * high * 3], vec![0; wide * high]);
    for (i, p) in raw.as_chunks::<4>().0.iter().enumerate() {
        let (sheet, x, y) = (i / (w * h), i % w, i / w % h);
        let to = (sheet / s.across * h + y) * wide + sheet % s.across * w + x;
        three[to * 3..to * 3 + 3].copy_from_slice(&p[..3]);
        fourth[to] = p[3];
    }
    Ok(Spread {
        size: format!("{wide}x{high}"),
        three,
        fourth,
    })
}

fn pack(root: &Path, name: &str, recipe: &Recipe) -> Res<Packed> {
    let path = root.join(name);
    let mut file = fs::read(&path)?;
    let raw = file.len();
    let kind = path
        .extension()
        .and_then(|e| e.to_str())
        .unwrap_or_default();
    let form = |full: bool| if full { "yuv444p" } else { "yuv420p" };
    let (bytes, how) = if let Some(s) = recipe.sheets.get(name) {
        let p = spread(&file, s)?;
        let fed = |form| ["-f", "rawvideo", "-pix_fmt", form, "-s", p.size.as_str()];
        let mut bytes = avif(&fed("rgb24"), &p.three, s.loss.0, form(s.full))?;
        let first = bytes.len();
        if p.fourth.iter().any(|&v| v != 255) {
            bytes.extend(avif(&fed("gray"), &p.fourth, s.loss.1, "gray")?);
        }
        (
            bytes,
            vec![
                json!("levha"),
                json!(first),
                json!(s.size.0),
                json!(s.size.1),
                json!(s.count),
                json!(s.across),
            ],
        )
    } else if let Some(p) = recipe.pictures.iter().find(|p| name.ends_with(&p.ends)) {
        (
            avif(
                &[
                    "-f",
                    if kind == "png" {
                        "png_pipe"
                    } else {
                        "jpeg_pipe"
                    },
                ],
                &file,
                p.loss,
                form(p.full),
            )?,
            vec![json!("resim")],
        )
    } else if kind == "m4a" {
        (file, vec![json!("ham")])
    } else if kind == "jpg" || kind == "png" {
        return Err("how much may it lose?".into());
    } else {
        if let Some(&(kind, bits)) = recipe.coarse.get(name) {
            numbers::coarser(&mut file, kind, bits);
        }
        let ((w, c), bytes) = numbers::pack(&file)?;
        (bytes, vec![json!("sayi"), json!(raw), json!(w), json!(c)])
    };
    Ok(Packed {
        name: name.into(),
        raw,
        bytes,
        how,
    })
}

fn names(root: &Path, under: &str, out: &mut Vec<String>) -> Res<()> {
    for entry in fs::read_dir(root.join(under))? {
        let entry = entry?;
        let name = format!(
            "{under}{}",
            entry.file_name().to_str().ok_or("a name that is no text")?
        );
        if entry.file_type()?.is_dir() {
            names(root, &format!("{name}/"), out)?;
        } else {
            out.push(name);
        }
    }
    Ok(())
}

/// Which of the later ones it belongs to, if to any.
fn later(name: &str, apart: &[String]) -> Option<usize> {
    apart.iter().position(|a| name.starts_with(a))
}

/// Every part begins with it: a server that looks at the first bytes would take a part for the picture that lies first in it.
const MARK: &[u8; 8] = b"KARASU1\n";

/// Lays them into parts; gives these with their names, and the index. A part is named by what is in it as well: an index never meets the part of another day.
fn parts(all: Vec<Packed>, size: usize, apart: &[String]) -> Res<(Vec<File>, Value)> {
    let (mut parts, mut files, mut of) = (vec![MARK.to_vec()], Map::new(), None);
    for p in all {
        let now = later(&p.name, apart);
        if parts.last().is_some_and(|l| {
            l.len() > MARK.len() && (l.len() + p.bytes.len() > size + MARK.len() || now != of)
        }) {
            parts.push(MARK.to_vec());
        }
        of = now;
        let k = parts.len() - 1;
        let place = [json!(k), json!(parts[k].len()), json!(p.bytes.len())];
        files.insert(
            p.name,
            Value::Array(place.into_iter().chain(p.how).collect()),
        );
        parts[k].extend(p.bytes);
    }
    let named = |(i, b): (usize, Vec<u8>)| -> Res<_> {
        Ok((format!("{i:02}-{}.paket", &sum(&b)?[..12]), b))
    };
    let parts = parts
        .into_iter()
        .enumerate()
        .map(named)
        .collect::<Res<Vec<_>>>()?;
    let told: Vec<_> = parts
        .iter()
        .map(|(name, b)| json!([name, b.len()]))
        .collect();
    Ok((parts, json!({ "parca": told, "dosya": files })))
}

/// Puts the files there so that the folder is whole at every moment: each comes in one move, the index last, and only then goes what it does not name.
fn lay_down(folder: &Path, files: &[File]) -> Res<()> {
    fs::create_dir_all(folder)?;
    for (name, bytes) in files {
        let new = folder.join(format!("{name}.new"));
        fs::write(&new, bytes)?;
        fs::rename(&new, folder.join(name))?;
    }
    for old in fs::read_dir(folder)? {
        let old = old?.path();
        let known = old
            .file_name()
            .is_some_and(|n| files.iter().any(|f| n == f.0.as_str()));
        if !known && old.extension().is_some_and(|e| e == "paket" || e == "new") {
            fs::remove_file(old)?;
        }
    }
    Ok(())
}

/// The list's rows for this folder are written anew, all others stay as they are.
fn relist(list: &str, folder: &str, source: &str, files: &[File]) -> Res<String> {
    let mut rows: Vec<Value> = serde_json::from_str(list)?;
    let inside = format!("{folder}/");
    rows.retain(|r| !r["path"].as_str().is_some_and(|p| p.starts_with(&inside)));
    for (name, bytes) in files {
        rows.push(json!({ "path": format!("{inside}{name}"), "bytes": bytes.len(), "sha256": sum(bytes)?, "source": source }));
    }
    rows.sort_by(|a, b| a["path"].as_str().cmp(&b["path"].as_str()));
    Ok(serde_json::to_string_pretty(&rows)? + "\n")
}

fn main() -> Res<()> {
    let [recipe, raw, out, list] = <[String; 4]>::try_from(env::args().skip(1).collect::<Vec<_>>())
        .map_err(|_| "paketle <recipe.json> <raw folder> <out folder> <varlik-listesi.json>")?;
    let recipe: Recipe = serde_json::from_str(&fs::read_to_string(recipe)?)?;
    let (raw, folder) = (Path::new(&raw), out.trim_end_matches('/'));
    let mut all = Vec::new();
    names(raw, "", &mut all)?;
    let known = recipe
        .sheets
        .keys()
        .chain(recipe.coarse.keys())
        .chain(&recipe.without);
    if let Some(lost) = known.into_iter().find(|k| !all.contains(k)) {
        return Err(format!("{lost} is in the recipe, but not there").into());
    }
    all.retain(|n| !recipe.without.contains(n));
    all.sort_by_cached_key(|n| {
        (
            later(n, &recipe.apart),
            recipe
                .first
                .iter()
                .position(|f| n.starts_with(f))
                .unwrap_or(usize::MAX),
            n.clone(),
        )
    });
    // the biggest first, or the last of them would run alone in the end
    let mut turns: Vec<_> = all.iter().enumerate().collect();
    turns.sort_by_cached_key(|(_, n)| Reverse(fs::metadata(raw.join(n)).map_or(0, |m| m.len())));
    let one = |(i, n): (usize, &String)| -> Res<_> {
        Ok((i, pack(raw, n, &recipe).map_err(|e| format!("{n}: {e}"))?))
    };
    fs::create_dir_all(KEPT)?;
    // each picture takes two more; the machine has other work too
    let mut packed = rayon::ThreadPoolBuilder::new()
        .num_threads(5)
        .build()?
        .install(|| {
            turns
                .into_iter()
                .par_bridge()
                .map(one)
                .collect::<Res<Vec<_>>>()
        })?;
    packed.sort_unstable_by_key(|p| p.0);
    let packed: Vec<_> = packed.into_iter().map(|p| p.1).collect();
    let mut kinds: BTreeMap<String, (usize, usize, usize)> = BTreeMap::new();
    for p in &packed {
        let k = kinds
            .entry(p.how[0].as_str().unwrap_or_default().into())
            .or_default();
        *k = (k.0 + 1, k.1 + p.raw, k.2 + p.bytes.len());
    }
    let (mut files, index) = parts(packed, recipe.part, &recipe.apart)?;
    files.push(("dizin.json".into(), serde_json::to_vec(&index)?));
    lay_down(Path::new(folder), &files)?;
    fs::write(
        &list,
        relist(&fs::read_to_string(&list)?, folder, &recipe.source, &files)?,
    )?;
    for (kind, (n, from, to)) in kinds {
        println!("{kind}: {n} files, {:.1} -> {:.1} MB", mega(from), mega(to));
    }
    println!(
        "{} parts, {:.1} MB",
        files.len() - 1,
        mega(files.iter().map(|f| f.1.len()).sum())
    );
    Ok(())
}

#[expect(clippy::cast_precision_loss, reason = "a size told to a person")]
fn mega(bytes: usize) -> f64 {
    bytes as f64 / 1e6
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sheets_lie_side_by_side_and_then_below() {
        let s = Sheets {
            size: (2, 1),
            count: 3,
            across: 2,
            loss: (0, 0),
            full: true,
        };
        let raw: Vec<u8> = (0..6).flat_map(|i| [i, i, i, 100 + i]).collect();
        let p = spread(&raw, &s).expect("three sheets");
        assert_eq!(p.size, "4x2");
        assert_eq!(p.fourth, [100, 101, 102, 103, 104, 105, 0, 0]);
        assert_eq!(p.three[12..18], [4, 4, 4, 5, 5, 5]);
        assert!(spread(&raw[1..], &s).is_err());
    }

    #[test]
    fn a_part_is_closed_before_it_grows_too_big_and_one_big_thing_has_its_own() {
        let p = |name: &str, n: usize| Packed {
            name: name.into(),
            raw: n,
            bytes: vec![1; n],
            how: vec![json!("ham")],
        };
        let all = || {
            vec![
                p("a", 6),
                p("b", 3),
                p("c", 5),
                p("d", 20),
                p("ses/e", 1),
                p("ses/f", 1),
            ]
        };
        let (laid, index) = parts(all(), 10, &["ses/".into()]).expect("parts");
        assert_eq!(
            laid.iter().map(|p| p.1.len()).collect::<Vec<_>>(),
            [17, 13, 28, 10]
        );
        assert!(laid.iter().all(|p| p.1.starts_with(MARK)));
        assert_eq!(index["dosya"]["b"], json!([0, 14, 3, "ham"]));
        assert_eq!(index["dosya"]["ses/f"], json!([3, 9, 1, "ham"]));
        assert_eq!(index["parca"][1], json!([laid[1].0, 13]));
        // what was meant to come later comes with the rest where nothing sets it apart
        assert_eq!(
            parts(all(), 25, &[])
                .expect("parts")
                .0
                .iter()
                .map(|p| p.1.len())
                .collect::<Vec<_>>(),
            [22, 30]
        );
    }

    #[test]
    fn a_part_with_other_bytes_has_another_name() {
        let name = |b: u8| {
            parts(
                vec![Packed {
                    name: "a".into(),
                    raw: 1,
                    bytes: vec![b],
                    how: vec![],
                }],
                10,
                &[],
            )
            .expect("a part")
            .0[0]
                .0
                .clone()
        };
        assert_eq!(name(97), "00-c075e6578d85.paket");
        assert_ne!(name(97), name(98));
    }

    #[test]
    fn the_folder_holds_what_the_index_names_and_nothing_older() {
        let folder = env::temp_dir().join(format!("paketle-{}", process::id()));
        let of = |names: &[&str]| {
            names
                .iter()
                .map(|n| ((*n).to_string(), n.as_bytes().to_vec()))
                .collect::<Vec<_>>()
        };
        lay_down(&folder, &of(&["00-a.paket", "01-b.paket", "dizin.json"])).expect("written");
        fs::write(folder.join("02-c.paket.new"), "half").expect("what a stopped run leaves");
        fs::write(folder.join("note.txt"), "mine").expect("a file of somebody else");
        lay_down(&folder, &of(&["00-a.paket", "01-d.paket", "dizin.json"])).expect("written again");
        let mut there: Vec<_> = fs::read_dir(&folder)
            .expect("there")
            .map(|e| {
                e.expect("a file")
                    .file_name()
                    .into_string()
                    .expect("a name")
            })
            .collect();
        there.sort();
        fs::remove_dir_all(&folder).expect("tidied");
        assert_eq!(
            there,
            ["00-a.paket", "01-d.paket", "dizin.json", "note.txt"]
        );
    }

    #[test]
    fn only_the_rows_of_its_own_folder_are_written_anew() {
        let list = r#"[{"path":"public/varlik/tv/a.mp4","bytes":1,"sha256":"x","source":"A"},{"path":"public/varlik/kiyi/00.paket","bytes":1,"sha256":"y","source":"B"}]"#;
        let new = relist(
            list,
            "public/varlik/kiyi",
            "B",
            &[("dizin.json".into(), b"abc".to_vec())],
        )
        .expect("a list");
        let new: Vec<Value> = serde_json::from_str(&new).expect("a list again");
        assert_eq!(new.len(), 2);
        assert_eq!(new[0]["path"], "public/varlik/kiyi/dizin.json");
        assert_eq!(
            new[0]["sha256"],
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        );
        assert_eq!(new[1]["path"], "public/varlik/tv/a.mp4");
    }
}

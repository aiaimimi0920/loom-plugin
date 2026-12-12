//! Standalone probe of the same model loader and Auto inference used by the
//! official capability. Never prints OCR text, image bytes, or model paths.
use std::path::PathBuf;
use std::time::Instant;
use std::{env, fs, io::Read};

use loom_ocr::{GoldenFixture, OcrDetectResult, OcrEngine, OcrInput, OcrModelSet, OcrQualityMode};
use serde_json::json;

const FIXTURE: &[u8] = include_bytes!("../../../resources/ocr/fixtures/test_1.png");
const GOLDEN: &[u8] = include_bytes!("../../../resources/ocr/fixtures/golden/test_1.json");
const MAX_BYTES: u64 = 128 * 1024 * 1024;
const USAGE: &str =
    "usage: measure_baseline [image-path] [model-dir] | --verify-bundle <model-dir>";

fn default_resource_path(relative: &str) -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../resources/ocr")
        .join(relative)
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut args = env::args_os().skip(1);
    let first = args.next();
    let verify = first.as_deref() == Some(std::ffi::OsStr::new("--verify-bundle"));
    let dir = args.next();
    if args.next().is_some() || (verify && dir.is_none()) {
        return Err(USAGE.into());
    }
    let model_dir = dir
        .map(PathBuf::from)
        .unwrap_or_else(|| default_resource_path(""));
    let mut buffer = Vec::new();
    let image = match first.filter(|_| !verify) {
        Some(path) => {
            fs::File::open(path)?
                .take(MAX_BYTES + 1)
                .read_to_end(&mut buffer)?;
            if buffer.len() as u64 > MAX_BYTES {
                return Err("oversized input".into());
            }
            buffer.as_slice()
        }
        None => FIXTURE,
    };
    // Measure decode separately but include it in both comparable request totals.
    let cold_start = Instant::now();
    let input = OcrInput::decode(image, None)?;
    let decode = cold_start.elapsed();
    let load_started = Instant::now();
    let models = OcrModelSet::from_dir(&model_dir)?;
    let mut engine = OcrEngine::new(models)?;
    engine.prepare()?;
    let model_load_ms = load_started.elapsed().as_millis();
    let inference = Instant::now();
    let cold = engine.detect_input(input, false, OcrQualityMode::Auto)?;
    let inference_ms = inference.elapsed().as_millis();
    let cold_ocr_ms = cold_start.elapsed().as_millis();

    let warm_started = Instant::now();
    let warm = engine.detect_image_bytes(image, false)?;
    let warm_ocr_ms = warm_started.elapsed().as_millis();

    if verify {
        let expected: GoldenFixture = serde_json::from_slice(GOLDEN)?;
        if !matches_golden(&cold, &expected) || !matches_golden(&warm, &expected) {
            return Err("standalone OCR fixture mismatch".into());
        }
    }
    println!(
        "{}",
        json!({
            "goldenVerified": verify,
            "modelLoadMs": model_load_ms, "decodeUs": decode.as_micros(),
            "firstInferenceMs": inference_ms,
            "coldOcrMs": cold_ocr_ms, "warmOcrMs": warm_ocr_ms,
            "imageBytes": image.len(), "width": cold.width, "height": cold.height,
            "coldBlocks": cold.text_blocks.len(), "warmBlocks": warm.text_blocks.len()
        })
    );
    Ok(())
}

fn matches_golden(value: &OcrDetectResult, expected: &GoldenFixture) -> bool {
    value.width == expected.source_width
        && value.height == expected.source_height
        && value.full_text == expected.expected_full_text
        && value
            .text_blocks
            .iter()
            .map(|b| &b.text)
            .eq(expected.expected_blocks.iter().map(|b| &b.text))
}

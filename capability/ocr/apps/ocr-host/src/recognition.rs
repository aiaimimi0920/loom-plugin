//! Both commands share image decoding, inference and attachment CAS. Only the
//! original copy command can produce a clipboard effect, never an input flag.
use super::*;
use crate::command_options::{parse_quality_mode, parse_region};
use crate::{code_exclusion, overlay};
use loom_ocr::OcrInput;

pub(super) fn recognize(
    request: &CommandEnvelope,
    engine: &mut Option<OcrEngine>,
) -> Result<Value, CommandFailure> {
    let quality_mode = parse_quality_mode(&request.input)?;
    let region = parse_region(&request.input)?;
    let input = OcrInput::decode(&read_staged_image(&request.staged_resources)?, region)
        .map_err(map_ocr_error)?;
    if engine.is_none() {
        *engine = Some(load_engine()?);
    }
    // Code coordinates always refer to the full image, even for an OCR region.
    let scan = code_scan::scan(input.source());
    let result = engine
        .as_mut()
        .expect("engine was initialized")
        .detect_input(input, false, quality_mode)
        .map_err(map_ocr_error)?;
    let code_scan = best_effort_code_scan(scan, result.width, result.height);
    Ok(recognition_effects(
        &request.command_id,
        &request.unit_attachments,
        result,
        code_scan,
    ))
}

pub(crate) fn recognition_effects(
    command: &str,
    previous: &[ExtensionUnitAttachment],
    result: loom_ocr::OcrDetectResult,
    code_scan: code_scan::CodeScanResult,
) -> Value {
    let result = code_exclusion::suppress_code_text(result, &code_scan);
    let attachment = overlay::build_attachment_payload(&result, true);
    let code_attachment = code_overlay::build_attachment_payload(&code_scan);
    let prior_revision = current_ocr_attachment(previous).map_or(0, |value| value.revision);
    let full_text = &attachment.full_text;
    let code_prior = current_code_attachment(previous);
    let code_count = code_attachment.results.len();
    let mut effects = vec![upsert_ocr_effect(prior_revision, &attachment)];
    if code_count > 0 {
        effects.push(upsert_effect(
            code_prior.map_or(0, |value| value.revision),
            CODES_ATTACHMENT_ID,
            CODES_TYPE_ID,
            CODES_RENDERER_ID,
            &code_attachment,
        ));
    } else if let Some(previous) = code_prior {
        effects.push(remove_effect(previous));
    }
    if !full_text.is_empty() && command == RECOGNIZE_COMMAND {
        effects.push(json!({ "type": "clipboard.writeText", "payload": { "text": full_text } }));
        let message = if code_count == 0 {
            "Copied full OCR text".to_owned()
        } else {
            format!("Copied full OCR text; marked {code_count} QR/barcodes")
        };
        effects.push(notice_effect(&message));
    } else if !full_text.is_empty() {
        effects.push(notice_effect("OCR ready for review; clipboard unchanged"));
    } else if code_count > 0 {
        effects.push(notice_effect(&format!(
            "No text detected; marked {code_count} QR/barcodes"
        )));
    } else {
        effects.push(notice_effect("OCR detected no text or QR/barcodes"));
    }
    json!({
        "output": {
            "blockCount": attachment.text_blocks.len(),
            "textBytes": full_text.len(),
            "codeCount": code_count,
        },
        "effects": effects,
    })
}

pub(crate) fn best_effort_code_scan(
    scan: Result<code_scan::CodeScanResult, String>,
    width: u32,
    height: u32,
) -> code_scan::CodeScanResult {
    match scan {
        Ok(scan) => scan,
        Err(error) => {
            eprintln!("OCR code scan degraded to no results: {error}");
            code_scan::CodeScanResult {
                width,
                height,
                results: Vec::new(),
            }
        }
    }
}

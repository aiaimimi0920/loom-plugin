//! Decode once for both the full-source code scan and optional subregion OCR.
use crate::{region, OcrError, OcrRegion, OcrResult};
use std::io::Cursor;

const MAX_ENCODED_IMAGE_BYTES: usize = 128 * 1024 * 1024;
const MAX_IMAGE_DIMENSION: u32 = 16_384;
const MAX_IMAGE_ALLOCATION_BYTES: u64 = 256 * 1024 * 1024;

/// Keep image and checked region together so consumers cannot swap either after validation.
pub struct OcrInput {
    image: image::DynamicImage,
    region: Option<OcrRegion>,
}

impl OcrInput {
    pub fn decode(bytes: &[u8], requested: Option<OcrRegion>) -> OcrResult<Self> {
        if bytes.is_empty() || bytes.len() > MAX_ENCODED_IMAGE_BYTES {
            return Err(OcrError::InvalidImage(
                "encoded image size is outside the supported range".to_owned(),
            ));
        }
        let mut limits = image::Limits::default();
        limits.max_image_width = Some(MAX_IMAGE_DIMENSION);
        limits.max_image_height = Some(MAX_IMAGE_DIMENSION);
        limits.max_alloc = Some(MAX_IMAGE_ALLOCATION_BYTES);
        let mut reader = image::ImageReader::new(Cursor::new(bytes))
            .with_guessed_format()
            .map_err(|error| OcrError::InvalidImage(error.to_string()))?;
        reader.limits(limits);
        let image = reader
            .decode()
            .map_err(|error| OcrError::InvalidImage(error.to_string()))?;
        let region = requested
            .map(|value| region::validate(value, image.width(), image.height()))
            .transpose()?;
        Ok(Self { image, region })
    }

    pub fn source(&self) -> &image::DynamicImage {
        &self.image
    }

    pub(crate) fn into_region(self) -> (image::RgbImage, Option<OcrRegion>) {
        let image = match self.region {
            Some(r) => self.image.crop_imm(r.left, r.top, r.width, r.height),
            None => self.image,
        };
        (image.into_rgb8(), self.region)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    const PNG: &[u8] = include_bytes!("../../../resources/ocr/fixtures/test_1.png");

    #[test]
    fn checked_input_keeps_full_source_until_ocr_consumes_the_crop() {
        let region = OcrRegion {
            left: 10,
            top: 20,
            width: 130,
            height: 45,
        };
        let input = OcrInput::decode(PNG, Some(region)).unwrap();
        assert_eq!(
            (input.source().width(), input.source().height()),
            (678, 108)
        );
        let expected = input.source().crop_imm(10, 20, 130, 45).to_rgb8();
        let (image, actual_region) = input.into_region();
        assert_eq!(actual_region, Some(region));
        assert_eq!(image, expected);
        assert!(OcrInput::decode(
            PNG,
            Some(OcrRegion {
                left: 650,
                ..region
            })
        )
        .is_err());
        assert!(OcrInput::decode(b"invalid", None).is_err());
    }
}

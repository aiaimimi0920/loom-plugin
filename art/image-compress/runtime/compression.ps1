function Read-CompressionSource {
    param([string]$Path)

    $bytes = [System.IO.FileInfo]::new($Path).Length
    if ($bytes -le 0 -or $bytes -gt 32MB) { throw "image must be between 1 byte and 32 MiB" }
    Initialize-ImageRuntime
    $stream = [System.IO.File]::OpenRead($Path)
    try {
        $image = [System.Drawing.Image]::FromStream($stream, $true, $false)
        try {
            if ([long]$image.Width * $image.Height -gt 16777216) {
                throw "image exceeds the 16 megapixel compression limit"
            }
            $format = $image.RawFormat.Guid
            $extension = switch ($format) {
                ([System.Drawing.Imaging.ImageFormat]::Png.Guid) { ".png" }
                ([System.Drawing.Imaging.ImageFormat]::Jpeg.Guid) { ".jpg" }
                ([System.Drawing.Imaging.ImageFormat]::Bmp.Guid) { ".bmp" }
                default { throw "image compression accepts PNG, JPEG, or BMP" }
            }
            # Re-encoding must not silently change JPEG display orientation or managed colours.
            if ($extension -eq ".jpg" -and ($image.PropertyIdList -contains 274 -or
                    $image.PropertyIdList -contains 34675)) {
                $skip = $true
            }
            else {
                $skip = $false
            }
            return @{ bytes = $bytes; extension = $extension; skip = $skip }
        }
        finally { $image.Dispose() }
    }
    finally { $stream.Dispose() }
}

function Test-CompressionAlpha {
    param([System.Drawing.Bitmap]$Bitmap)

    $rectangle = [System.Drawing.Rectangle]::new(0, 0, $Bitmap.Width, $Bitmap.Height)
    $locked = $Bitmap.LockBits($rectangle, [System.Drawing.Imaging.ImageLockMode]::ReadOnly,
        [System.Drawing.Imaging.PixelFormat]::Format32bppArgb)
    try {
        $row = [int[]]::new($Bitmap.Width)
        for ($y = 0; $y -lt $Bitmap.Height; $y++) {
            $address = [IntPtr]::Add($locked.Scan0, $y * $locked.Stride)
            [System.Runtime.InteropServices.Marshal]::Copy($address, $row, 0, $row.Length)
            foreach ($pixel in $row) {
                if (($pixel -shr 24) -ne -1) { return $true }
            }
        }
        return $false
    }
    finally { $Bitmap.UnlockBits($locked) }
}

function Save-CompressionJpeg {
    param([System.Drawing.Bitmap]$Bitmap, [string]$Path, [long]$Quality)

    $encoder = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() |
        Where-Object MimeType -EQ "image/jpeg"
    $parameters = [System.Drawing.Imaging.EncoderParameters]::new(1)
    try {
        $parameters.Param[0] = [System.Drawing.Imaging.EncoderParameter]::new(
            [System.Drawing.Imaging.Encoder]::Quality, $Quality)
        $Bitmap.Save($Path, $encoder, $parameters)
    }
    finally { $parameters.Dispose() }
}

function Compress-Image {
    param([string]$InputPath, [string]$WorkRoot, [long]$Quality, [bool]$Lossless)

    $source = Read-CompressionSource -Path $InputPath
    $method = "unchanged"
    $reason = $null
    $size = $source.bytes
    $outputPath = $InputPath
    if ($source.skip) {
        $reason = "source_metadata_preserved"
    }
    else {
        # A DrawImage round trip premultiplies translucent RGB and can change it
        # by a code value. Re-encode the decoder bitmap directly for lossless PNG.
        $bitmap = [System.Drawing.Bitmap]::new($InputPath)
        try {
            $jpeg = -not $Lossless -and -not (Test-CompressionAlpha -Bitmap $bitmap)
            $extension = if ($jpeg) { ".jpg" } else { ".png" }
            $candidate = Join-Path $WorkRoot (New-WorkRootFileName -Stem "image-compress-output" -Extension $extension)
            if ($jpeg) {
                Save-CompressionJpeg -Bitmap $bitmap -Path $candidate -Quality $Quality
            }
            else {
                Save-Png -Bitmap $bitmap -Path $candidate
            }
            $candidateBytes = [System.IO.FileInfo]::new($candidate).Length
            if ($candidateBytes -lt $source.bytes) {
                $outputPath = $candidate
                $size = $candidateBytes
                $method = if ($jpeg) { "jpeg" } else { "png" }
                if (-not $jpeg -and -not $Lossless) { $reason = "transparency_preserved" }
            }
            else {
                $reason = "not_smaller"
            }
        }
        finally { $bitmap.Dispose() }
    }
    if ($method -eq "unchanged") {
        if ($source.extension -eq ".bmp") {
            throw "no smaller web-compatible image was produced"
        }
        # Stage a byte-identical result in the current request's output root.
        $outputPath = Join-Path $WorkRoot (New-WorkRootFileName -Stem "image-compress-original" -Extension $source.extension)
        [System.IO.File]::Copy($InputPath, $outputPath, $false)
    }
    return New-ImagePathOutput -Path $outputPath -Extra @{
        quality_num = $Quality
        lossless = $method -ne "jpeg"
        compression = $method
        compressionReason = $reason
        originalBytes = $source.bytes
        outputBytes = $size
        bytesSaved = $source.bytes - $size
    }
}

$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "common.ps1")
. (Join-Path $PSScriptRoot "compression.ps1")

try {
    $request = [Console]::In.ReadToEnd() | ConvertFrom-Json
    $workRoot = Get-RequestWorkRoot -Request $request
    $allowedRoots = Get-RequestImageRoots -Request $request -WorkRoot $workRoot
    $inputPath = Resolve-ImagePath `
        -Value (Get-RequestInputValue -Request $request -Names @("input", "image", "source")) `
        -Label "compress" `
        -WorkRoot $workRoot `
        -AllowedRoots $allowedRoots
    if ([string]::IsNullOrWhiteSpace($inputPath)) {
        throw "input image is required"
    }

    $quality = Get-RequestParamValue -Request $request -Names @("quality_num", "quality") -DefaultValue 90
    $lossless = Get-RequestParamValue -Request $request -Names @("lossless") -DefaultValue $true
    if (($quality -isnot [int] -and $quality -isnot [long] -and $quality -isnot [double]) -or
        $quality -lt 60 -or $quality -gt 100 -or
        [Math]::Truncate($quality) -ne $quality -or $lossless -isnot [bool]) {
        throw "quality must be an integer from 60 to 100 and lossless must be a boolean"
    }
    Write-SuccessResponse -Output (Compress-Image -InputPath $inputPath -WorkRoot $workRoot `
        -Quality $quality -Lossless $lossless)
}
catch {
    Write-ErrorResponse -Code "image_compress_failed" -Message $_.Exception.Message
}

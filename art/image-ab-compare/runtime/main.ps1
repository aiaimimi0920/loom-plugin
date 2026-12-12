$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "common.ps1")

function Write-Composite {
    param([string]$A, [string]$B, [string]$Path)

    $aSize = Get-ImageDimensions -Path $A
    $bSize = Get-ImageDimensions -Path $B
    $width = [Math]::Max($aSize.Width, $bSize.Width)
    $height = [Math]::Max($aSize.Height, $bSize.Height)
    if ($width -gt 8192 -or $height -gt 8192 -or ([long]$width * $height) -gt 16777216) {
        throw "Composite dimensions exceed the image budget."
    }

    $first = $second = $output = $graphics = $null
    try {
        $first = Load-BitmapArgb -Path $A
        $second = Load-BitmapArgb -Path $B
        $output = [System.Drawing.Bitmap]::new(
            $width, $height, [System.Drawing.Imaging.PixelFormat]::Format32bppArgb
        )
        $graphics = [System.Drawing.Graphics]::FromImage($output)
        $graphics.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceCopy
        # Compare on a common top-left-aligned plane, keeping uncovered pixels transparent.
        $mid = [int][Math]::Ceiling($width / 2.0)
        $graphics.SetClip([System.Drawing.Rectangle]::new(0, 0, $mid, $height))
        $graphics.DrawImage($first, 0, 0, $first.Width, $first.Height)
        if ($mid -lt $width) {
            $graphics.SetClip([System.Drawing.Rectangle]::new($mid, 0, $width - $mid, $height))
            $graphics.DrawImage($second, 0, 0, $second.Width, $second.Height)
        }
        Save-Png -Bitmap $output -Path $Path
    }
    finally {
        foreach ($resource in @($graphics, $output, $second, $first)) {
            if ($null -ne $resource) { $resource.Dispose() }
        }
    }
}

try {
    $request = [Console]::In.ReadToEnd() | ConvertFrom-Json
    $inputA = Get-RequestInputValue -Request $request -Names @("input")
    $inputB = Get-RequestInputValue -Request $request -Names @("reference")
    if ($null -eq $inputA -or $null -eq $inputB) {
        Write-ErrorResponse -Code "image_compare_missing_input" -Message "Connect both Image A and Image B."
        return
    }
    $workRoot = Get-RequestWorkRoot -Request $request
    $a = Resolve-ImagePath -Value $inputA `
        -Label "compare-a" -WorkRoot $workRoot -AllowedRoots @($workRoot)
    $b = Resolve-ImagePath -Value $inputB `
        -Label "compare-b" -WorkRoot $workRoot -AllowedRoots @($workRoot)
    if ([string]::IsNullOrWhiteSpace($a) -or [string]::IsNullOrWhiteSpace($b)) {
        Write-ErrorResponse -Code "image_compare_invalid_input" -Message "Both inputs must be valid local image resources."
    } else {
        $output = Join-Path $workRoot ("compare-" + [Guid]::NewGuid().ToString("N") + ".png")
        Write-Composite -A $a -B $b -Path $output
        Write-SuccessResponse -Output @{ output = @{ output_path = $output } }
    }
}
catch {
    Write-ErrorResponse -Code "image_compare_invalid_input" -Message "Both inputs must be valid local image resources."
}

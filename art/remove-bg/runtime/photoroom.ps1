Add-Type -AssemblyName System.Net.Http

function New-PhotoroomClient {
    $handler = [System.Net.Http.HttpClientHandler]::new()
    $handler.AllowAutoRedirect = $false
    $handler.UseCookies = $false
    $handler.SslProtocols = [System.Security.Authentication.SslProtocols]::Tls12
    return [System.Net.Http.HttpClient]::new($handler)
}

function Read-CutoutInput {
    param([AllowNull()][object]$Value)

    # Cloud execution accepts only pixels provided by the host. A path or URL
    # must never make this Art read or upload an unrelated resource.
    for ($i = 0; $i -lt 6 -and $null -ne $Value -and $Value -isnot [string]; $i++) {
        if ($Value -is [array] -and $Value.Count -eq 1) {
            $Value = $Value[0]
        }
        else {
            $Value = Get-JsonPropertyFromNames -Object $Value -Names @("data", "value", "url", "content")
        }
    }
    if ($Value -isnot [string] -or $Value.Length -gt 44739280 -or
            $Value -cnotmatch '\Adata:image/(?<mime>png|jpeg|webp);base64,') {
        throw "Connect a PNG, JPEG, or WebP image up to 32 MiB; paths and external URLs are not accepted."
    }
    $format = $Matches["mime"]
    try { $bytes = [Convert]::FromBase64String($Value.Substring($Value.IndexOf(',') + 1)) }
    catch { throw "The input image is not valid Base64." }
    if ($bytes.Length -lt 12 -or $bytes.Length -gt 32MB) { throw "The input image size is invalid." }
    $header = [BitConverter]::ToString($bytes, 0, 12)
    $signature = switch ($format) {
        "png" { '^89-50-4E-47-0D-0A-1A-0A-' }
        "jpeg" { '^FF-D8-FF-' }
        "webp" { '^52-49-46-46-(?:[0-9A-F]{2}-){4}57-45-42-50$' }
    }
    if ($header -cnotmatch $signature) { throw "The input bytes do not match the declared image format." }
    return @{ Bytes = $bytes; Mime = "image/$format"; Name = "input.$format" }
}

function Get-PhotoroomFailure {
    param([int]$Status)

    switch ($Status) {
        { $_ -in 401, 403 } { return "Photoroom rejected the API key. Verify it in the Art settings." }
        402 { return "Photoroom requires available credits on the API account." }
        413 { return "Photoroom rejected the image as too large." }
        429 { return "Photoroom rate limit reached. Try again later." }
        default { return "Photoroom could not process the image (HTTP $Status)." }
    }
}

function Read-PhotoroomPng {
    param([System.Net.Http.HttpContent]$Content, [Threading.CancellationToken]$Cancellation)

    if ($Content.Headers.ContentType.MediaType -ne "image/png" -or
            $Content.Headers.ContentLength -gt 32MB) {
        throw "Photoroom did not return a PNG within the 32 MiB output limit."
    }
    $stream = $Content.ReadAsStreamAsync().GetAwaiter().GetResult()
    $buffer = [byte[]]::new(65536)
    $result = [IO.MemoryStream]::new()
    try {
        while (($read = $stream.ReadAsync($buffer, 0, $buffer.Length, $Cancellation).GetAwaiter().GetResult()) -gt 0) {
            if ($result.Length + $read -gt 32MB) { throw "The cutout exceeds the 32 MiB output limit." }
            $result.Write($buffer, 0, $read)
        }
        # Inspect IHDR dimensions before asking GDI+ to decode arbitrary pixels.
        if ($result.Length -lt 33 -or
                [BitConverter]::ToString($result.GetBuffer(), 0, 16) -cne "89-50-4E-47-0D-0A-1A-0A-00-00-00-0D-49-48-44-52") {
            throw "Photoroom returned an invalid PNG."
        }
        $header = $result.GetBuffer()
        $width = [Net.IPAddress]::NetworkToHostOrder([BitConverter]::ToInt32($header, 16))
        $height = [Net.IPAddress]::NetworkToHostOrder([BitConverter]::ToInt32($header, 20))
        if ($width -lt 1 -or $height -lt 1 -or [long]$width * $height -gt 36000000) {
            throw "The cutout exceeds the 36 megapixel output limit."
        }
        Initialize-ImageRuntime
        $result.Position = 0
        $image = [System.Drawing.Image]::FromStream($result, $false, $true)
        try {
            if (-not [System.Drawing.Image]::IsAlphaPixelFormat($image.PixelFormat) -and
                    -not ($image.Flags -band [int][System.Drawing.Imaging.ImageFlags]::HasAlpha)) {
                throw "Photoroom returned a PNG without an alpha channel."
            }
        }
        finally { $image.Dispose() }
        return @{ Bytes = $result.ToArray(); Width = $width; Height = $height }
    }
    finally {
        $result.Dispose()
        $stream.Dispose()
    }
}

function Invoke-PhotoroomCutout {
    param([System.Net.Http.HttpClient]$Client, [hashtable]$Image, [string]$ApiKey,
        [string]$OutputPath)

    $request = [System.Net.Http.HttpRequestMessage]::new([System.Net.Http.HttpMethod]::Post,
        "https://sdk.photoroom.com/v1/segment")
    $cancel = [Threading.CancellationTokenSource]::new([TimeSpan]::FromSeconds(45))
    try {
        $form = [System.Net.Http.MultipartFormDataContent]::new()
        $request.Content = $form
        $request.Headers.Add("x-api-key", $ApiKey)
        $request.Headers.Accept.ParseAdd("image/png")
        $file = [System.Net.Http.ByteArrayContent]::new($Image.Bytes)
        $file.Headers.ContentType = [System.Net.Http.Headers.MediaTypeHeaderValue]::new($Image.Mime)
        $form.Add($file, "image_file", $Image.Name)
        $form.Add([System.Net.Http.StringContent]::new("png"), "format")
        $form.Add([System.Net.Http.StringContent]::new("rgba"), "channels")
        try {
            $response = $Client.SendAsync($request, [System.Net.Http.HttpCompletionOption]::ResponseHeadersRead,
                $cancel.Token).GetAwaiter().GetResult()
        }
        catch { throw "Could not reach Photoroom or the request timed out." }
        try {
            if (-not $response.IsSuccessStatusCode) { throw (Get-PhotoroomFailure -Status $response.StatusCode) }
            $png = Read-PhotoroomPng -Content $response.Content -Cancellation $cancel.Token
        }
        finally { $response.Dispose() }
        $output = [IO.File]::Open($OutputPath, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write)
        try { $output.Write($png.Bytes, 0, $png.Bytes.Length) }
        finally { $output.Dispose() }
        return @{
            output_path = $OutputPath
            width = $png.Width
            height = $png.Height
            backgroundRemoved = $true
            provider = "photoroom"
        }
    }
    finally {
        $cancel.Dispose()
        $request.Dispose()
    }
}

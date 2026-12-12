param([string]$Runtime, [string]$Scratch)

$ErrorActionPreference = "Stop"
. (Join-Path $Runtime "common.ps1")
. (Join-Path $Runtime "photoroom.ps1")

$productionClient = New-PhotoroomClient
$productionClient.Dispose()

Add-Type -ReferencedAssemblies @("System.dll", "System.Core.dll", "System.Net.Http.dll") -TypeDefinition @'
using System;
using System.Linq;
using System.Net;
using System.Net.Http;
using System.Net.Http.Headers;
using System.Threading;
using System.Threading.Tasks;

public sealed class PhotoroomFixture : HttpMessageHandler {
    public int Status = 200;
    public int Calls;
    public string Mime = "image/png";
    public byte[] Input;
    public byte[] Output;

    protected override async Task<HttpResponseMessage> SendAsync(HttpRequestMessage req, CancellationToken token) {
        Calls++;
        if (req.Method != HttpMethod.Post || req.RequestUri.AbsoluteUri != "https://sdk.photoroom.com/v1/segment" ||
            req.Headers.GetValues("x-api-key").Single() != "fixture-only" ||
            req.Headers.Accept.Single().MediaType != "image/png")
            throw new InvalidOperationException("request route or authentication");
        var fields = ((MultipartFormDataContent) req.Content).ToDictionary(
            item => item.Headers.ContentDisposition.Name.Trim('"'));
        var image = fields["image_file"];
        if (fields.Count != 3 || image.Headers.ContentType.MediaType != "image/png" ||
            image.Headers.ContentDisposition.FileName.Trim('"') != "input.png" ||
            !(await image.ReadAsByteArrayAsync()).SequenceEqual(Input) ||
            await fields["format"].ReadAsStringAsync() != "png" ||
            await fields["channels"].ReadAsStringAsync() != "rgba")
            throw new InvalidOperationException("multipart contract");
        var response = new HttpResponseMessage((HttpStatusCode) Status);
        response.Content = new ByteArrayContent(Output);
        response.Content.Headers.ContentType = new MediaTypeHeaderValue(Mime);
        return response;
    }
}
'@

$fixture = [PhotoroomFixture]::new()
$fixture.Input = [IO.File]::ReadAllBytes((Join-Path $Scratch "foreground-source.png"))
$fixture.Output = [IO.File]::ReadAllBytes((Join-Path $Scratch "segmentation-result.png"))
$client = [System.Net.Http.HttpClient]::new($fixture)
$data = "data:image/png;base64,$([Convert]::ToBase64String($fixture.Input))"
$inputImage = Read-CutoutInput -Value @{content = @(@{type = "image"; data = $data})}
try {
    $files = 0
    foreach ($case in @(
        @{ status = 200; mime = "image/png"; error = "" },
        @{ status = 403; mime = "application/json"; error = "rejected the API key" },
        @{ status = 402; mime = "application/json"; error = "available credits" },
        @{ status = 429; mime = "application/json"; error = "rate limit" },
        @{ status = 307; mime = "image/png"; error = "HTTP 307" },
        @{ status = 200; mime = "text/html"; error = "did not return a PNG" }
    )) {
        $files++
        $fixture.Status = $case.status
        $fixture.Mime = $case.mime
        $destination = Join-Path $Scratch "cutout-$files.png"
        $caught = $null
        try {
            $output = Invoke-PhotoroomCutout -Client $client -Image $inputImage -ApiKey "fixture-only" `
                -OutputPath $destination
        }
        catch { $caught = $_.Exception.Message }
        if ($case.error) {
            if ($caught -notlike "*$($case.error)*" -or $caught -like "*fixture-only*" -or
                    (Test-Path -LiteralPath $destination)) { throw "unexpected failure: $caught" }
        }
        elseif ($caught -or $output.provider -ne "photoroom" -or -not $output.backgroundRemoved -or
                $output.width -ne 3 -or $output.height -ne 1) {
            throw "unexpected cutout result: $caught"
        }
    }
    if ($fixture.Calls -ne $files) { throw "expected exactly one API request per invocation" }
}
finally { $client.Dispose() }

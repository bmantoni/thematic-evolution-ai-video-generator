[CmdletBinding(DefaultParameterSetName='Check')]
param(
    [Parameter(Mandatory, ParameterSetName='Build')][switch]$Build,
    [Parameter(Mandatory, ParameterSetName='Check')][string]$Bundle,
    [Parameter(ParameterSetName='Check')][switch]$CreateManifest
)
$ErrorActionPreference = 'Stop'

function Build-Validator {
    Push-Location (Split-Path -Parent $PSScriptRoot)
    try {
        $build = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
        New-Item -ItemType Directory -Path $build | Out-Null
        New-Item -ItemType Directory -Path (Join-Path $build 'tools') | Out-Null
        $sources = @('render_inputs.py', 'render_settings.py', 'render_validation.py',
            'storyboard_resolution.py', 'storyboard_timing.py', 'chain_flux.py',
            'checkpoint_store.py', 'flux-fp16-image-to-image.json')
        Copy-Item -LiteralPath $sources -Destination $build
        Copy-Item -LiteralPath tools/private_inputs.py,tools/bundle_manifest.py,tools/scene_lifecycle.py -Destination (Join-Path $build 'tools')
        @'
FROM python:3.12-slim
WORKDIR /validator
RUN python -m pip install --no-cache-dir Pillow
COPY . .
ENTRYPOINT ["python","-B","tools/private_inputs.py"]
'@ | docker build -t private-uploader:local -q -f - $build
        if ($LASTEXITCODE -ne 0) { throw 'Validator build failed' }
    } finally {
        Pop-Location
    }
}

function Invoke-UploadCheck([string]$Bundle) {
    if ($Bundle -notmatch '^[A-Za-z]:\\[^,"]+$' -or $Bundle -match '(^|\\)\.\.?(\\|$)') {
        throw 'Choose an absolute local bundle folder'
    }
    function Assert-OrdinaryItem($Item) {
        if ($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw 'Links and junctions are unsupported'
        }
        if ($Item -is [IO.FileInfo]) {
            $links = @(& fsutil.exe hardlink list $Item.FullName 2>$null)
            if ($LASTEXITCODE -ne 0 -or $links.Count -ne 1) {
                throw 'Expected one verified file link'
            }
        }
    }
    function Test-BundleTree($Folder) {
        foreach ($item in Get-ChildItem -LiteralPath $Folder -Force) {
            Assert-OrdinaryItem $item
            if ($item.PSIsContainer) { Test-BundleTree $item.FullName }
        }
    }
    $root = Get-Item -LiteralPath $Bundle -Force
    if (!$root.PSIsContainer -or !$root.Parent) { throw 'Choose a bundle folder' }
    for ($dir = $root; $dir; $dir = $dir.Parent) { Assert-OrdinaryItem $dir }
    Test-BundleTree $root.FullName

    $options = @('run', '--rm', '--pull=never', '--network=none', '--read-only',
        '--tmpfs', '/tmp:rw,noexec,nosuid,nodev,size=96m',
        '--mount', "type=bind,source=$($root.FullName),target=/bundle,readonly")
    if ($CreateManifest) {
        $path = Join-Path $root.FullName 'manifest.json'
        if (Test-Path -LiteralPath $path) { throw 'Manifest already exists. Omit -CreateManifest to check it.' }
        $json = & docker @options --entrypoint python private-uploader:local -B tools/bundle_manifest.py /bundle
        if ($LASTEXITCODE -ne 0 -or !$json) { throw 'No manifest created.' }
        $bytes = [Text.Encoding]::UTF8.GetBytes($json)
        $stream = [IO.File]::Open($path, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write)
        try { $stream.Write($bytes, 0, $bytes.Length) } finally { $stream.Dispose() }
        Write-Output 'Created manifest.json.'
    }
    & docker @options private-uploader:local simulate-upload
    if ($LASTEXITCODE -ne 0) { throw 'Simulation failed. Check the manifest and payloads.' }
}

if ($Build) { Build-Validator } else { Invoke-UploadCheck $Bundle }

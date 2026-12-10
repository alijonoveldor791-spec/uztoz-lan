$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
py -m pip install -r requirements.txt pyinstaller
if ($LASTEXITCODE -ne 0) { throw 'Dependencies failed' }
foreach ($roleName in @('Teacher', 'Student')) {
    py -m PyInstaller --noconfirm --onefile --windowed --name "UstozLAN-$roleName" "$($roleName.ToLower()).py"
    if ($LASTEXITCODE -ne 0) { throw "Build failed: $roleName" }
}
$compiler = Get-Command ISCC.exe -ErrorAction SilentlyContinue
$compilerPath = if ($compiler) { $compiler.Source } else { $null }
if (-not $compiler) {
    $compilerPath = Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'
    if (Test-Path -LiteralPath $compilerPath) { $compiler = Get-Item -LiteralPath $compilerPath }
}
if (-not $compiler) {
    $compilerPath = Join-Path $env:LOCALAPPDATA 'Programs\Inno Setup 6\ISCC.exe'
    if (Test-Path -LiteralPath $compilerPath) { $compiler = Get-Item -LiteralPath $compilerPath }
}
if (-not $compiler) { throw 'Install Inno Setup 6, then run BUILD.ps1 again. EXE files are in dist.' }
foreach ($roleName in @('Teacher', 'Student')) {
    & $compilerPath "/DRole=$roleName" installer.iss
    if ($LASTEXITCODE -ne 0) { throw "Installer failed: $roleName" }
}

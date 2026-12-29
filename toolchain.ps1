if (Test-Path "$PSScriptRoot\.tools\cargo\bin\cargo.exe") {
    $env:CARGO_HOME="$PSScriptRoot\.tools\cargo"
    $env:RUSTUP_HOME="$PSScriptRoot\.tools\rustup"
    $env:Path="$env:CARGO_HOME\bin;$PSScriptRoot\.tools\mingw64\bin;$env:Path"
}

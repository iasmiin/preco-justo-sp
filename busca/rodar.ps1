# Pede a chave da API sem mostrá-la na tela e roda a avaliação.
# A chave fica só nesta execução: não é salva em arquivo nem no histórico do PowerShell.
$segura = Read-Host "Cole a chave da API da Anthropic e aperte Enter" -AsSecureString
$ponteiro = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($segura)
try {
    $env:ANTHROPIC_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringAuto($ponteiro)
    $env:PYTHONIOENCODING = "utf-8"
    Set-Location $PSScriptRoot
    python avaliar.py
}
finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ponteiro)
    Remove-Item Env:ANTHROPIC_API_KEY -ErrorAction SilentlyContinue
}

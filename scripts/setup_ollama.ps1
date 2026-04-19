# Sprint 1 — installs Ollama (if missing) and pulls the local models Jarvis needs.
# Usage: pwsh scripts/setup_ollama.ps1

$ErrorActionPreference = "Stop"

function Test-Ollama {
    $cmd = Get-Command ollama -ErrorAction SilentlyContinue
    return [bool]$cmd
}

function Install-Ollama {
    Write-Host "Ollama no encontrado. Instalando vía winget..." -ForegroundColor Yellow
    winget install --id=Ollama.Ollama -e --accept-source-agreements --accept-package-agreements
    if (-not (Test-Ollama)) {
        Write-Error "winget no terminó. Reabre PowerShell y vuelve a ejecutar este script."
        exit 1
    }
}

function Wait-OllamaServing {
    $deadline = (Get-Date).AddSeconds(30)
    while ((Get-Date) -lt $deadline) {
        try {
            Invoke-WebRequest -Uri "http://127.0.0.1:11434/api/tags" -UseBasicParsing -TimeoutSec 2 | Out-Null
            return
        } catch {
            Start-Sleep -Seconds 1
        }
    }
    Write-Error "Ollama no respondió en 30s. ¿Está corriendo el servicio?"
    exit 1
}

if (-not (Test-Ollama)) { Install-Ollama }

Write-Host "Verificando que Ollama responde en :11434..." -ForegroundColor Cyan
Wait-OllamaServing
Write-Host "Ollama listo." -ForegroundColor Green

$models = @("qwen2.5:3b-instruct", "nomic-embed-text")
foreach ($m in $models) {
    Write-Host "Pull $m..." -ForegroundColor Cyan
    ollama pull $m
}

Write-Host "Modelos disponibles:" -ForegroundColor Green
ollama list

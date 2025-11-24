# Diagnostic script for TransFlow
# Run this from the folder that contains docker-compose.yml (TransFlow\TransFlow)
# Usage: .\scripts\test_flow.ps1

Set-StrictMode -Version Latest

Write-Host "== TransFlow Diagnostic Script ==" -ForegroundColor Cyan

function Run-Section {
    param($title, $scriptBlock)
    Write-Host "\n--- $title ---" -ForegroundColor Yellow
    try {
        & $scriptBlock
    } catch {
        Write-Host "ERROR running section: $_" -ForegroundColor Red
    }
}

# 1) Docker Compose status
Run-Section "Docker Compose ps" { docker compose ps }

# 2) Containers (docker ps filter)
Run-Section "Containers (docker ps filter name=transflow)" { docker ps --filter "name=transflow" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" }

# 3) RabbitMQ logs
Run-Section "RabbitMQ logs (last 200 lines)" { docker compose logs --no-log-prefix --tail 200 rabbitmq }

# 4) App logs
Run-Section "App logs (last 300 lines)" { docker compose logs --no-log-prefix --tail 300 app }

# 5) RabbitMQ queues and connections
Run-Section "RabbitMQ: list_queues" { docker exec -it transflow_rabbitmq rabbitmqctl list_queues name messages_ready messages_unacknowledged 2>&1 }
Run-Section "RabbitMQ: list_connections" { docker exec -it transflow_rabbitmq rabbitmqctl list_connections 2>&1 }
Run-Section "RabbitMQ: list_exchanges" { docker exec -it transflow_rabbitmq rabbitmqctl list_exchanges 2>&1 }

# 6) Show consumer.py inside app container (first 200 lines)
Run-Section "consumer.py (inside app container)" { docker exec -it transflow_app sh -c "sed -n '1,200p' /app/src/consumer.py" 2>&1 }

# 7) Test POST /corridas (create temp file and use curl.exe)
Run-Section "POST /corridas (test)" {
    $tmp = "temp_corrida.json"
    $body = @{
        passageiro = @{ nome = "João"; telefone = "99999-1111" }
        motorista = @{ nome = "Carla"; nota = 4.8 }
        origem = "Centro"
        destino = "Inoã"
        valor_corrida = 35.50
        forma_pagamento = "DigitalCoin"
    }
    $body | ConvertTo-Json -Depth 5 | Out-File -FilePath $tmp -Encoding UTF8
    Write-Host "Posting JSON from file: $tmp"
    # Use curl.exe to avoid PowerShell's curl alias issues
    # Execute and capture output and exit code using --data-binary to safely send file contents
    $output = & curl.exe -s -S -X POST http://localhost:8000/corridas -H "Content-Type: application/json" --data-binary "@$tmp" 2>&1
    Write-Host $output
    Remove-Item $tmp -ErrorAction SilentlyContinue
}

# 8) Check latest documents in MongoDB (avoid PowerShell $ expansion using single quotes)
Run-Section "Mongo: last 5 corridas" { docker exec -it transflow_mongo mongosh --quiet --eval 'db.getSiblingDB("transflow").corridas.find().sort({"$natural":-1}).limit(5).pretty()' 2>&1 }

# 9) Redis: check sample key (carla lowercased)
Run-Section "Redis: saldo:carla" { docker exec -it transflow_redis redis-cli GET "saldo:carla" 2>&1 }

# 10) Final docker compose ps
Run-Section "Final: docker compose ps" { docker compose ps }

Write-Host "\n== Diagnostic finished ==" -ForegroundColor Cyan

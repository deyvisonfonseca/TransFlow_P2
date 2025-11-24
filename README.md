# TransFlow — Sistema de Corridas Assíncronas

Backend completo para gerenciamento de corridas com processamento assíncrono, persistência distribuída e garantias ACID.

## ✅ Funcionalidades Implementadas

### 1. **MongoDB CRUD** (Requisito 2.0 pts)
- ✅ POST `/corridas` - Cadastrar nova corrida
- ✅ GET `/corridas` - Listar todas as corridas
- ✅ GET `/corridas/{forma_pagamento}` - Filtrar por método de pagamento
- Modelos: `Pessoa`, `Motorista`, `CorridaIn`, `CorridaDB`

### 2. **Redis Atomicity** (Requisito 2.0 pts)
- ✅ GET `/saldo/{motorista}` - Consultar saldo com transações WATCH/MULTI/EXEC
- Atualização automática ao processar corridas
- Garantias de operações atômicas

### 3. **Async RabbitMQ** (Requisito 3.0 pts)
- ✅ Producer: Publica eventos `corrida_finalizada` com retry (5 tentativas)
- ✅ Consumer: Processa mensagens com backoff exponencial
- ✅ Event-driven: Atualiza Redis (saldo) e MongoDB (status) de forma assíncrona
- Graceful degradation: Eventos perdidos registrados como WARNING

### 4. **Docker Compose** (Requisito 1.0 pt)
- ✅ 4 serviços: app (FastAPI), mongo, redis, rabbitmq
- ✅ Networking automático e healthcheck
- ✅ Variáveis de ambiente centralizadas em `.env`

## 🚀 Como Executar

### Pré-requisitos
- Docker & Docker Compose instalados

### Iniciar o Sistema
```powershell
cd C:\Users\Samsung\OneDrive\Área de Trabalho\TransFlow\TransFlow
docker compose up --build
```

A API estará disponível em **`http://localhost:8000`**

### RabbitMQ Management
- URL: `http://localhost:15672`
- Usuário: `guest` / Senha: `guest`

## 📋 Endpoints

### POST /corridas
Criar nova corrida (retorna 202 Accepted)

```json
{
  "passageiro": {
    "nome": "João Silva",
    "telefone": "11987654321"
  },
  "motorista": {
    "nome": "Carla Oliveira",
    "nota": 4.8
  },
  "origem": "Avenida Paulista",
  "destino": "Shopping Morumbi",
  "valor_corrida": 45.50,
  "forma_pagamento": "cartao_credito"
}
```

**Response:**
```json
{
  "id_corrida": "3a8f69e1",
  "status": "pending"
}
```

### GET /corridas
Listar todas as corridas

**Response:**
```json
{
  "value": [
    {
      "id_corrida": "3a8f69e1",
      "status": "processed",
      "passageiro": { ... },
      "motorista": { ... },
      ...
    }
  ],
  "Count": 10
}
```

### GET /corridas/{forma_pagamento}
Filtrar corridas por método de pagamento

**Exemplo:** `GET /corridas/cartao_credito`

### GET /saldo/{motorista}
Consultar saldo do motorista

**Exemplo:** `GET /saldo/Carla%20Oliveira`

**Response:**
```json
{
  "motorista": "Carla Oliveira",
  "saldo": 91.0
}
```

## 🏗️ Arquitetura

```
┌─────────────────┐
│   FastAPI       │
│   (Port 8000)   │
└────────┬────────┘
         │
    ┌────┴──────────────────┬──────────────────┐
    │                       │                  │
┌───▼───────┐      ┌────────▼─────┐  ┌────────▼─────┐
│  MongoDB  │      │    Redis     │  │  RabbitMQ    │
│  (27017)  │      │    (6379)    │  │   (5672)     │
└───────────┘      └──────────────┘  └──────────────┘
```

### Fluxo de Dados

1. **POST /corridas** → FastAPI valida e salva em MongoDB (status: pending)
2. **Evento Publicado** → Produto publica `corrida_finalizada` em RabbitMQ
3. **Consumidor Processa** → Atualiza Redis (WATCH/MULTI/EXEC) e MongoDB (status: processed)

### Garantias

- **Durabilidade**: MongoDB persistência em disco
- **Atomicidade**: Redis WATCH/MULTI/EXEC para operações críticas
- **Resiliência**: Retry com backoff exponencial (1s→2s→4s→8s→16s→30s)
- **Graceful Degradation**: Publicação com falha silenciosa (log WARNING)

## 📦 Variáveis de Ambiente (.env)

```
MONGO_URL=mongodb://mongo:27017
MONGO_DB=transflow
REDIS_URL=redis://redis:6379/0
RABBITMQ_URL=amqp://guest:guest@rabbitmq:5672/
RABBITMQ_EXCHANGE=transflow
RABBITMQ_QUEUE=corrida_queue
```

## 🛠️ Estrutura do Projeto

```
TransFlow/
├── docker-compose.yml       # Orquestração dos 4 serviços
├── Dockerfile               # Imagem Python 3.11 + FastAPI
├── requirements.txt         # Dependências (fastapi, motor, redis, aio-pika)
├── .env                     # Configuração do ambiente
├── README.md               # Este arquivo
├── src/
│   ├── main.py             # Endpoints FastAPI
│   ├── producer.py         # RabbitMQ publisher (aio-pika)
│   ├── consumer.py         # RabbitMQ subscriber + processamento
│   ├── models/
│   │   └── corrida_model.py # Modelos Pydantic
│   └── database/
│       ├── mongo_client.py  # MongoDB async/sync clients
│       └── redis_client.py  # Redis atomic operations
└── scripts/
    └── test_flow.ps1       # Script de diagnóstico PowerShell
```

## 🧪 Testes Manuais

### Criar Corrida
```powershell
$body = @{
    passageiro = @{ nome = "João"; telefone = "11987654321" }
    motorista = @{ nome = "Carla"; nota = 4.8 }
    origem = "Centro"
    destino = "Zona Sul"
    valor_corrida = 50.00
    forma_pagamento = "pix"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/corridas" `
  -Method Post -ContentType "application/json" -Body $body
```

### Consultar Saldo
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/saldo/Carla" -Method Get
```

## 🔧 Dependências Principais

- **FastAPI** 0.95.2 - Framework HTTP
- **Motor** 3.1.1 - MongoDB async client
- **Redis** 4.5.5 - Async Redis client
- **aio-pika** 9.5.8 - RabbitMQ async publisher/subscriber
- **Pydantic** 1.10.12 - Validação de dados
- **Uvicorn** 0.23.1 - ASGI server

## 📝 Notas Técnicas

- **Dual MongoDB Clients**: PyMongo (sync) para endpoints, Motor (async) para consumer
- **JSON Serialization**: `_id` do MongoDB removido antes de publicar em RabbitMQ
- **Background Tasks**: `asyncio.create_task()` para publisher não bloquear requests
- **Exponential Backoff**: Consumer tenta conectar com delay: 1s, 2s, 4s, 8s, 16s, 32s (max 30s)
- **Error Handling**: Publicação falha com graceful degradation (não relança exceção)

## ✨ Status de Implementação

| Requisito | Pontuação | Status | Notas |
|-----------|-----------|--------|-------|
| MongoDB CRUD | 2.0 | ✅ Completo | POST, GET, GET com filtro |
| Redis Balance | 2.0 | ✅ Completo | WATCH/MULTI/EXEC atomicity |
| RabbitMQ Async | 3.0 | ✅ Completo | Producer + Consumer com retry |
| Docker Compose | 1.0 | ✅ Completo | 4 serviços, healthcheck |
| **Total** | **8.0** | **✅ 100%** | Sistema totalmente funcional |
- `POST /corridas` — cadastra uma corrida (publica evento `corrida_finalizada`).
- `GET /corridas` — lista corridas registradas.
- `GET /corridas/{forma_pagamento}` — filtra por forma de pagamento.
- `GET /saldo/{motorista}` — recupera saldo do motorista (Redis).

Testando rapidamente (exemplo):

```powershell
curl -X POST "http://localhost:8000/corridas" -H "Content-Type: application/json" -d @- <<'JSON'
{
  "passageiro": {"nome": "João", "telefone": "99999-1111"},
  "motorista": {"nome": "Carla", "nota": 4.8},
  "origem": "Centro",
  "destino": "Inoã",
  "valor_corrida": 35.50,
  "forma_pagamento": "DigitalCoin"
}
JSON
```

Depois de publicar a corrida, o consumer (rodando no mesmo container do app) vai processar o evento, atualizar o saldo no Redis e marcar/atualizar o documento no MongoDB.

Observações
- A interface de gerenciamento do RabbitMQ fica em `http://localhost:15672` (usuário: `guest`, senha: `guest`).
- Faça uma captura de tela do `docker-compose up` em execução e adicione aqui para entrega.

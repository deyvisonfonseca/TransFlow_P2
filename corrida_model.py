from pydantic import BaseModel, Field
from typing import Dict, Any


class Pessoa(BaseModel):
    nome: str
    telefone: str | None = None


class Motorista(BaseModel):
    nome: str
    nota: float | None = None


class CorridaIn(BaseModel):
    passageiro: Pessoa
    motorista: Motorista
    origem: str
    destino: str
    valor_corrida: float
    forma_pagamento: str


class CorridaDB(CorridaIn):
    id_corrida: str
    status: str = Field(default="pending")

"""Validação dos dados no servidor (Pydantic)."""
import re
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, field_validator

CODIGO_RE = re.compile(r"^[A-Z]{1,3}-\d{1,3}-[A-Z]-\d{1,3}$")


class LoginIn(BaseModel):
    matricula: str = Field(min_length=1, max_length=20)
    senha: str = Field(min_length=1, max_length=100)


class TokenOut(BaseModel):
    access_token: str
    perfil: str
    nome: str


class OcorrenciaIn(BaseModel):
    codigo_local: str = Field(max_length=20)
    tipo: Literal["faltando", "danificado", "lugar_errado"]
    observacao: str | None = Field(default=None, max_length=200)
    tempo_registro_seg: int | None = Field(default=None, ge=0, le=3600)

    @field_validator("codigo_local")
    @classmethod
    def valida_codigo(cls, v: str) -> str:
        v = v.strip().upper()
        if not CODIGO_RE.match(v):
            raise ValueError("Código de local inválido")
        return v

    @field_validator("observacao")
    @classmethod
    def sem_html(cls, v: str | None) -> str | None:
        if v and ("<" in v or ">" in v):
            raise ValueError("A observação não pode ter HTML")
        return v


class OcorrenciaOut(BaseModel):
    id_ocorrencia: int
    codigo_local: str
    tipo: str
    observacao: str | None
    status: str
    criada_em: datetime
    picker: str


class RelatorioOut(BaseModel):
    total: int
    tempo_medio_registro_seg: float | None
    tempo_medio_resolucao_min: float | None
    por_local: list[dict]
    por_tipo: dict[str, int]

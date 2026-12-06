"""Modelos (camada de dados): Usuario, Local e Ocorrencia."""
from datetime import datetime, timezone
from sqlalchemy import String, Integer, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base


def agora():
    return datetime.now(timezone.utc)


class Usuario(Base):
    __tablename__ = "usuario"
    id_usuario: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(100))
    matricula: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    senha_hash: Mapped[str] = mapped_column(String(100))  # só o hash bcrypt
    perfil: Mapped[str] = mapped_column(String(20))  # picker | supervisor | gerente
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)


class Local(Base):
    __tablename__ = "local"
    id_local: Mapped[int] = mapped_column(Integer, primary_key=True)
    codigo: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    corredor: Mapped[str] = mapped_column(String(10), default="")
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)


class Ocorrencia(Base):
    __tablename__ = "ocorrencia"
    id_ocorrencia: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_local: Mapped[int] = mapped_column(ForeignKey("local.id_local"))
    id_usuario_registro: Mapped[int] = mapped_column(ForeignKey("usuario.id_usuario"))
    tipo: Mapped[str] = mapped_column(String(20))  # faltando | danificado | lugar_errado
    observacao: Mapped[str | None] = mapped_column(String(200), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="aberta")
    criada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=agora)
    tempo_registro_seg: Mapped[int | None] = mapped_column(Integer, nullable=True)
    id_usuario_resolucao: Mapped[int | None] = mapped_column(ForeignKey("usuario.id_usuario"), nullable=True)
    resolvida_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    local: Mapped[Local] = relationship()
    picker: Mapped[Usuario] = relationship(foreign_keys=[id_usuario_registro])

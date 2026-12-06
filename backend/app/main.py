"""API do PickReport (camada de aplicação / regras de negócio)."""
from collections import Counter
from datetime import datetime, timezone
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session
from .database import Base, engine, get_db
from .models import Usuario, Local, Ocorrencia
from .schemas import LoginIn, TokenOut, OcorrenciaIn, OcorrenciaOut, RelatorioOut
from .security import confere_senha, criar_token, usuario_atual, exige_perfil

app = FastAPI(title="PickReport API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
Base.metadata.create_all(bind=engine)


@app.middleware("http")
async def cabecalhos_seguranca(request, call_next):
    resp = await call_next(request)
    resp.headers["Content-Security-Policy"] = "default-src 'self'"
    resp.headers["X-Content-Type-Options"] = "nosniff"
    return resp


def para_saida(o: Ocorrencia) -> OcorrenciaOut:
    return OcorrenciaOut(id_ocorrencia=o.id_ocorrencia, codigo_local=o.local.codigo, tipo=o.tipo,
                         observacao=o.observacao, status=o.status, criada_em=o.criada_em, picker=o.picker.nome)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/auth/login", response_model=TokenOut)
def login(dados: LoginIn, db: Session = Depends(get_db)):
    u = db.scalar(select(Usuario).where(Usuario.matricula == dados.matricula))
    if not u or not u.ativo or not confere_senha(dados.senha, u.senha_hash):
        raise HTTPException(401, "Matrícula ou senha incorretas")  # não diz qual campo errou
    return TokenOut(access_token=criar_token(u), perfil=u.perfil, nome=u.nome)


@app.post("/ocorrencias", response_model=OcorrenciaOut, status_code=201)
def registrar(dados: OcorrenciaIn, db: Session = Depends(get_db), u: Usuario = Depends(usuario_atual)):
    local = db.scalar(select(Local).where(Local.codigo == dados.codigo_local, Local.ativo.is_(True)))
    if not local:
        raise HTTPException(404, "Local não encontrado. Leia o QR code de novo.")
    o = Ocorrencia(id_local=local.id_local, id_usuario_registro=u.id_usuario, tipo=dados.tipo,
                   observacao=dados.observacao, tempo_registro_seg=dados.tempo_registro_seg)
    db.add(o)
    db.commit()
    db.refresh(o)
    return para_saida(o)


@app.get("/ocorrencias", response_model=list[OcorrenciaOut])
def listar_abertas(db: Session = Depends(get_db), u: Usuario = Depends(exige_perfil("supervisor", "gerente"))):
    q = select(Ocorrencia).where(Ocorrencia.status == "aberta").order_by(Ocorrencia.criada_em, Ocorrencia.id_ocorrencia)
    return [para_saida(o) for o in db.scalars(q)]


@app.patch("/ocorrencias/{id_}/resolver", response_model=OcorrenciaOut)
def resolver(id_: int, db: Session = Depends(get_db), u: Usuario = Depends(exige_perfil("supervisor", "gerente"))):
    o = db.get(Ocorrencia, id_)
    if not o:
        raise HTTPException(404, "Ocorrência não encontrada")
    if o.status == "resolvida":
        raise HTTPException(409, "Ocorrência já resolvida")
    o.status = "resolvida"
    o.id_usuario_resolucao = u.id_usuario
    o.resolvida_em = datetime.now(timezone.utc)
    db.commit()
    db.refresh(o)
    return para_saida(o)


@app.get("/relatorios/semanal", response_model=RelatorioOut)
def relatorio(db: Session = Depends(get_db), u: Usuario = Depends(exige_perfil("supervisor", "gerente"))):
    ocs = list(db.scalars(select(Ocorrencia)))
    tempos = [o.tempo_registro_seg for o in ocs if o.tempo_registro_seg is not None]
    resol = [(o.resolvida_em.replace(tzinfo=None) - o.criada_em.replace(tzinfo=None)).total_seconds() / 60
             for o in ocs if o.resolvida_em]
    por_local = Counter(o.local.codigo for o in ocs).most_common(10)
    return RelatorioOut(
        total=len(ocs),
        tempo_medio_registro_seg=round(sum(tempos) / len(tempos), 1) if tempos else None,
        tempo_medio_resolucao_min=round(sum(resol) / len(resol), 1) if resol else None,
        por_local=[{"codigo": c, "total": n} for c, n in por_local],  # sem nomes de pickers
        por_tipo=dict(Counter(o.tipo for o in ocs)),
    )

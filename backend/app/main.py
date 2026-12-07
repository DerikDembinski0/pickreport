"""API do PickReport (camada de aplicação / regras de negócio)."""
import logging
import os
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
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


log = logging.getLogger("pickreport")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
INICIO = time.time()
METRICAS = {"requisicoes": 0, "erros_5xx": 0}

if os.getenv("SEED_DEMO") == "1":  # cria usuários e locais fictícios no primeiro deploy
    from .seed import popular
    popular()


@app.middleware("http")
async def cabecalhos_seguranca(request: Request, call_next):
    t0 = time.perf_counter()
    resp = await call_next(request)
    ms = (time.perf_counter() - t0) * 1000
    METRICAS["requisicoes"] += 1
    if resp.status_code >= 500:
        METRICAS["erros_5xx"] += 1
    # log de cada requisição (monitoramento): método, rota, status e tempo — sem dados pessoais
    log.info("%s %s %s %.0fms", request.method, request.url.path, resp.status_code, ms)
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "font-src 'self'; connect-src 'self'; frame-ancestors 'none'")
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Referrer-Policy"] = "no-referrer"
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
    desde = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=7)
    ocs = [o for o in db.scalars(select(Ocorrencia)) if o.criada_em.replace(tzinfo=None) >= desde]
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


@app.get("/status")
def status():
    """Monitoramento pós-lançamento: tempo no ar, total de requisições e erros 5xx."""
    return {"status": "ok", "versao": app.version, "no_ar_min": round((time.time() - INICIO) / 60, 1), **METRICAS}


# Em produção a própria API entrega o app Angular (um só endereço, sem CORS).
FRONT = Path(os.getenv("FRONTEND_DIR", Path(__file__).resolve().parents[2] / "frontend" / "dist" / "frontend" / "browser"))
if FRONT.is_dir():

    @app.get("/{caminho:path}", include_in_schema=False)
    def spa(caminho: str):
        arq = (FRONT / caminho).resolve()
        if caminho and arq.is_file() and FRONT in arq.parents:
            return FileResponse(arq)
        return FileResponse(FRONT / "index.html")

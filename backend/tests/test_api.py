from conftest import token
from app.database import SessionLocal
from app.models import Usuario


def test_login_ok_e_perfil(client):
    r = client.post("/auth/login", json={"matricula": "P001", "senha": "senha123"})
    assert r.status_code == 200 and r.json()["perfil"] == "picker"


def test_login_senha_errada_nao_diz_qual_campo(client):
    r = client.post("/auth/login", json={"matricula": "P001", "senha": "errada"})
    assert r.status_code == 401 and r.json()["detail"] == "Matrícula ou senha incorretas"


def test_senha_guardada_so_como_hash_bcrypt():
    db = SessionLocal()
    u = db.query(Usuario).first()
    assert u.senha_hash.startswith("$2b$") and "senha123" not in u.senha_hash


def test_picker_registra_ocorrencia(client):
    r = client.post("/ocorrencias", headers=token(client, "P001"),
                    json={"codigo_local": "bk-20-a-01", "tipo": "lugar_errado", "tempo_registro_seg": 10})
    assert r.status_code == 201
    assert r.json()["status"] == "aberta" and r.json()["codigo_local"] == "BK-20-A-01"


def test_local_inexistente_retorna_404(client):
    r = client.post("/ocorrencias", headers=token(client, "P001"), json={"codigo_local": "ZZ-99-Z-99", "tipo": "faltando"})
    assert r.status_code == 404


def test_tipo_invalido_retorna_422(client):
    r = client.post("/ocorrencias", headers=token(client, "P001"), json={"codigo_local": "BK-20-A-01", "tipo": "outro"})
    assert r.status_code == 422


def test_sql_injection_rejeitada(client):
    r = client.post("/ocorrencias", headers=token(client, "P001"),
                    json={"codigo_local": "BK-20-A-01' OR '1'='1", "tipo": "faltando"})
    assert r.status_code == 422


def test_xss_na_observacao_rejeitado(client):
    r = client.post("/ocorrencias", headers=token(client, "P001"),
                    json={"codigo_local": "BK-20-A-01", "tipo": "faltando", "observacao": "<script>alert(1)</script>"})
    assert r.status_code == 422


def test_sem_token_retorna_401(client):
    assert client.get("/ocorrencias").status_code == 401


def test_picker_nao_ve_lista_nem_resolve(client):
    h = token(client, "P001")
    assert client.get("/ocorrencias", headers=h).status_code == 403
    assert client.patch("/ocorrencias/1/resolver", headers=h).status_code == 403


def test_supervisor_lista_em_ordem_e_resolve(client):
    hp, hs = token(client, "P001"), token(client, "S001")
    for cod in ["BK-20-A-01", "BK-18-C-03"]:
        client.post("/ocorrencias", headers=hp, json={"codigo_local": cod, "tipo": "faltando"})
    lista = client.get("/ocorrencias", headers=hs).json()
    assert [o["codigo_local"] for o in lista] == ["BK-20-A-01", "BK-18-C-03"]
    r = client.patch(f"/ocorrencias/{lista[0]['id_ocorrencia']}/resolver", headers=hs)
    assert r.status_code == 200 and r.json()["status"] == "resolvida"
    assert len(client.get("/ocorrencias", headers=hs).json()) == 1


def test_relatorio_sem_nomes_de_pickers(client):
    hp, hg = token(client, "P001"), token(client, "G001")
    client.post("/ocorrencias", headers=hp, json={"codigo_local": "BK-20-A-01", "tipo": "faltando", "tempo_registro_seg": 12})
    rel = client.get("/relatorios/semanal", headers=hg).json()
    assert rel["total"] == 1 and rel["tempo_medio_registro_seg"] == 12
    assert "Picker Teste" not in str(rel)


def test_status_de_monitoramento(client):
    r = client.get("/status")
    assert r.status_code == 200
    dados = r.json()
    assert dados["status"] == "ok" and dados["requisicoes"] >= 0 and "erros_5xx" in dados

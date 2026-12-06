"""Dados fictícios para demonstração (python -m app.seed)."""
from .database import Base, engine, SessionLocal
from .models import Usuario, Local
from .security import gerar_hash


def popular():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    if not db.query(Usuario).first():
        db.add_all([
            Usuario(nome="Picker Teste", matricula="P001", senha_hash=gerar_hash("senha123"), perfil="picker"),
            Usuario(nome="Supervisor Teste", matricula="S001", senha_hash=gerar_hash("senha123"), perfil="supervisor"),
            Usuario(nome="Gerente Teste", matricula="G001", senha_hash=gerar_hash("senha123"), perfil="gerente"),
        ])
        db.add_all([Local(codigo=c, corredor=c.split("-")[0]) for c in
                    ["BK-20-A-01", "BK-20-A-02", "BK-18-C-03", "AC-05-B-02", "DD-02-A-01"]])
        db.commit()
    db.close()


if __name__ == "__main__":
    popular()
    print("Dados de demonstração criados.")

# PickReport

MVP para registrar problemas no picking (produto faltando, danificado ou no lugar errado) em um centro de distribuição.
Projeto de Software – Cruzeiro do Sul Virtual – Derik Woiciechovski Dembinski.

## Arquitetura
- **frontend/** – Angular 18 (PWA responsiva): login, registro de ocorrência e lista do supervisor.
- **backend/** – Python 3.12 + FastAPI + SQLAlchemy: API REST com regras de negócio, JWT e bcrypt.
- **Banco** – PostgreSQL em produção (variável `DATABASE_URL`), SQLite local/testes.
- **CI** – GitHub Actions roda os testes (`pytest`) a cada push e pull request.

## Como rodar
```bash
cd backend
pip install -r requirements.txt
python -m app.seed          # cria usuários e locais fictícios
uvicorn app.main:app --reload --port 8000

cd ../frontend
npm install
npx ng serve                # http://localhost:4200
```
Usuários de demonstração (dados fictícios): `P001` (picker), `S001` (supervisor), `G001` (gerente) – senha `senha123`.

## Testes
```bash
cd backend && pytest -v
```
Cobrem: login e perfis, senha só como hash bcrypt, registro de ocorrência, local inexistente, tipo inválido,
tentativa de SQL injection, tentativa de XSS, acesso sem token, controle de acesso por perfil, lista ordenada,
resolução e relatório sem nomes de pickers.

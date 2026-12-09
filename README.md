# LS Management

Plataforma web para gestão de rebanho bovino leiteiro: cadastro de vacas e touros, reprodução e genealogia, sanidade e vacinação, movimentação entre estábulos, alimentação, produção de leite e pesagens. A autenticação usa JWT.

## Tecnologias

| Camada | Stack |
| --- | --- |
| Backend | Django 6, Django REST Framework, SimpleJWT, django-cors-headers, Google GenAI (Gemini) |
| Banco | PostgreSQL (via `.env`) ou SQLite (padrão, sem configuração) |
| Frontend | Vue 3, Vite, Vue Router, Axios, Chart.js |

## Como executar

### Backend

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # e preencha (banco, DJANGO_SECRET_KEY, API_KEY)
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Sem `DB_ENGINE` no `.env`, o Django usa `backend/db.sqlite3`.

### Frontend

```powershell
cd frontend
npm ci
npm run dev
```

O frontend chama `http://127.0.0.1:8000` por padrão; para mudar, defina `VITE_API_URL` em `frontend/.env` (veja `frontend/.env.example`).

### Testes

```powershell
cd backend
python manage.py test
```

Os testes ficam em [backend/apps/api/tests.py](backend/apps/api/tests.py) e cobrem autenticação, papéis, rotas usadas pelo frontend, CRUD de animais e filtros.

## Configuração (`backend/.env`)

| Variável | Padrão | Descrição |
| --- | --- | --- |
| `DB_ENGINE`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | SQLite | conexão com o banco |
| `DJANGO_SECRET_KEY` | chave de desenvolvimento | **obrigatória** quando `DJANGO_DEBUG=False` |
| `DJANGO_DEBUG` | `True` | use `False` em servidor |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | separados por vírgula |
| `CORS_ALLOWED_ORIGINS` | `localhost:5173`, `127.0.0.1:5173`, `localhost:8080` | origens do frontend |
| `CORS_ALLOW_ALL_ORIGINS` | `False` | libera qualquer origem (evite) |
| `API_KEY` | — | chave do Gemini (validação genealógica) |

## Autenticação e papéis

- Login em `POST /api/token/` (ou `/authentication/token/`), que devolve `access`, `refresh` e o `papel` do usuário.
- Toda a API exige `Authorization: Bearer <token>`.
- Papéis são grupos do Django: **Administrador** e **Operador** (criados por migration). O cadastro de usuários (`/users/`) é restrito ao Administrador.

## API

Documentação completa das rotas em [docs/api.md](docs/api.md).

## Estrutura do projeto

```
LS_Management/
├── docs/                     documentação da API e pendências
├── frontend/                 app Vue (ver frontend/README.md)
└── backend/
    ├── manage.py
    ├── requirements.txt
    ├── .env.example          modelo de configuração
    ├── core/                 settings, urls, wsgi/asgi e permissões (papéis)
    ├── apps/
    │   ├── api/              camada REST única: serializers, viewsets, rotas e testes
    │   ├── accounts/         authentication: login JWT, usuários e papéis
    │   ├── herd/             breeds, quadrants, cattle (Cow, Bull, CattleClass)
    │   ├── reproduction/     inseminações, partos e ocorrências de parto
    │   ├── health/           vaccines, vaccination_groups, vaccination_plans, vaccinations, animal_health
    │   ├── nutrition/        foods, feedings, feeding_plans
    │   ├── movements/        movement_types, animal_movements
    │   ├── production/       weight_history, milk_production_history
    │   └── importacao/       importação/exportação de planilhas XLSX (vacas e ordenhas)
    └── integrations/
        └── gemini_api/       validação genealógica por IA (consanguinidade)
```

### Como o backend está organizado

- **Modelos ficam nos apps de domínio** (`apps/<modulo>/<app>/models.py`, mais `admin.py` e `migrations/`).
- **A API fica toda em `apps/api`**: um `ModelViewSet` por modelo, registrado no router de [apps/api/urls.py](backend/apps/api/urls.py). Não crie `views.py`/`urls.py` dentro dos apps de domínio.
- O rótulo de cada app nas migrations e tabelas é só o nome final (ex.: `cattle`), então agrupar em módulos não mexe no banco.
- Imports usam o caminho completo: `from apps.herd.cattle.models import Cow`.
- Rotas: [core/urls.py](backend/core/urls.py) inclui `apps.api.urls`, `apps.accounts.urls`, `apps.importacao.urls` e a rota de IA.

### Criando um recurso novo

1. Crie o app no módulo da área com `name = 'apps.<modulo>.<app>'` no `apps.py` e registre em `INSTALLED_APPS`.
2. Escreva o modelo e rode `python manage.py makemigrations`.
3. Adicione serializer em `apps/api/serializers.py`, viewset em `apps/api/views.py` e registre no router em `apps/api/urls.py`.
4. Inclua a rota na lista de `RotasTests` em `apps/api/tests.py`.

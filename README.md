# 👗 Looksy API — Documentação Oficial

API RESTful do projeto **Looksy**, responsável por autenticação, gerenciamento de usuários, roupas, looks, métricas e endpoints preparados para geração e análise via IA.

Desenvolvida com **Flask**, **PostgreSQL (AWS)** e autenticação **JWT**.

---

# 🔐 **Autenticação (JWT)**

A maioria das rotas requer autenticação.

Após o login, o servidor retorna um **token JWT**, que deve ser enviado no header:

```
Authorization: Bearer SEU_TOKEN_AQUI
```

---

# 📌 **Endpoints da API**

---

# 🔑 **Autenticação**

| Método | Rota | Descrição | Token |
| --- | --- | --- | --- |
| POST | `/api/usuarios/` | Criar novo usuário | ❌ |
| POST | `/api/usuarios/login` | Login + token JWT | ❌ |

---

# 👤 **Usuários**

| Método | Rota | Descrição | Token |
| --- | --- | --- | --- |
| PUT | `/api/usuarios/<id>` | Atualizar nome, email, idade, sexo, biotipo, imagem | ✅ |
| PUT | `/api/usuarios/<id>/senha` | Trocar senha com verificação | ✅ |
| DELETE | `/api/usuarios/<id>` | Remover conta | ✅ |
| GET | `/api/usuarios/email/<email>` | Buscar usuário pelo e-mail (somente o próprio) | ✅ |
| PUT | `/api/usuarios/<id>/imagem` | Atualizar imagem de perfil | ✅ |

---

# 👗 **Roupas**

| Método | Rota | Descrição | Token |
| --- | --- | --- | --- |
| GET | `/api/roupas/` | Listar roupas do usuário | ✅ |
| GET | `/api/roupas/tem` | Verifica se o usuário possui roupas | ✅ |
| POST | `/api/roupas/` | Cadastrar roupa manualmente | ✅ |
| POST | `/api/roupas/marcar-recusadas` | Marcar roupas como "recusadas" via texto | ✅ |
| DELETE | `/api/roupas/<id>` | Deletar roupa | ✅ |
| PUT/PATCH | `/api/roupas/<id>` | Atualizar qualquer campo permitido da roupa | ✅ |

---

# 🧥 **Looks**

| Método | Rota | Descrição | Token |
| --- | --- | --- | --- |
| GET | `/api/looks/` | Listar todos os looks | ✅ |
| GET | `/api/looks/recentes` | Listar looks mais recentes | ✅ |
| POST | `/api/looks/` | Criar look (manual ou IA) | ✅ |
| DELETE | `/api/looks/<id>` | Remover look | ✅ |
| PUT/PATCH | `/api/looks/<id>` | Atualizar título, descrição ou data_uso | ✅ |

### 🗓️ Calendário de uso

Os looks retornam o campo `data_uso`. A filtragem por dia/semana é responsabilidade do **front-end**.

---

# 🤖 **Endpoints de IA (não utilizados atualmente)**

A API possui endpoints projetados para:

- **Geração de looks por IA** (`/api/sugestao/look`)
- **Análise visual de roupas** (`/api/sugestao/analise-visual`)

❗ **Importante:**

**Essas rotas estão disponíveis no código, mas atualmente *não são utilizadas* devido à arquitetura final definida na AWS.**

Na arquitetura atual:

- O app web/mobile comunica-se diretamente com a OpenAI.
- A API não participa do fluxo de IA.
- Porém, **idealmente**, toda análise e geração deveria passar pela API, que já possui toda a lógica implementada.

### Endpoints (para referência)

| Método | Rota | Status atual | Token |
| --- | --- | --- | --- |
| POST | `/api/sugestao/look` | ❌ não utilizado | ✅ |
| POST | `/api/sugestao/analise-visual` | ❌ não utilizado | ✅ |

---

# 📊 **Dashboard / Métricas**

| Método | Rota | Descrição | Token |
| --- | --- | --- | --- |
| GET | `/api/dashboard/resumo` | Retorna métricas de uso do usuário | ✅ |

**Exemplo de retorno:**

```json
{
  "looks_com_ia": 5,
  "looks_manualmente": 7,
  "pecas_usadas_ia": 4,
  "looks_ultimos_7_dias": 3,
  "total_pecas": 12,
  "roupas_muito_recusadas": 2,
  "nomes_roupas_muito_recusadas": ["Camisa Azul", "Blazer Preto"]
}

```

---

# ⚙️ **Configuração**

Todas as configs ficam em `config.py`.

Exemplo:

```python
SECRET_KEY = 'sua_chave_secreta_aqui'

DB_CONFIG = {
    'host': 'host',
    'database': 'database',
    'user': 'user',
    'password': 'password',
    'port': 0000
}

```

Gerar secret JWT:

👉 [https://jwtsecret.com/generate](https://jwtsecret.com/generate)

---

# 🧱 **Banco de Dados**

Modelo já preparado com:

- Usuários (nome, email, senha hash, idade, sexo, biotipo, imagem)
- Roupas
- Looks (manual ou IA, descrição, data_uso)
- Usos de roupas
- Métricas para dashboard

---

# 🧪 **Testes (Postman / Insomnia / Thunder Client)**

Sempre incluir o token JWT:

```
Authorization: Bearer SEU_TOKEN

```

Todos os endpoints acima aceitam JSON e seguem os modelos descritos.
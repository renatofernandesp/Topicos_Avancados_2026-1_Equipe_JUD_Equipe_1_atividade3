# ⚖️ OAB RAG Evaluator (Atividade 3)

Aplicação web para **avaliação empírica do impacto de RAG (Retrieval-Augmented Generation)** e de **resolução temporal** (uso de legislação vigente) na resolução de questões do **Exame da OAB**, organizado pela FGV.

Cada questão é resolvida em duas condições — **Sem RAG** e **Com RAG** — e corrigida automaticamente por um modelo **Juiz (LLM-as-a-Judge)**. Os resultados são consolidados em um dashboard interativo e em relatórios em PDF.

> **Equipe JUD** — Programa de Pós-Graduação em Ciência da Computação (PROCC) / Universidade Federal de Sergipe (UFS).

---

## 📌 Visão Geral do Estudo

| Item | Valor |
|------|-------|
| Questões avaliadas | **808** (738 múltipla escolha + 70 discursivas) |
| Edições de exame (1ª fase) | 8 edições (2010-01 a 2012-08) |
| Discursivas (2ª fase) | Exames 39 e 40, 7 áreas do Direito |
| Integrantes / Modelos | 7 candidatos, cada um com um LLM distinto |
| Base de conhecimento RAG | 43 legislações vetorizadas · 10.589 chunks · 27 áreas |
| Aproveitamento Múltipla Escolha | **66,94% → 69,24%** (Sem → Com RAG) |
| Aproveitamento Discursivas | **91,07% → 95,29%** (Sem → Com RAG) |

### Divisão por candidato e modelo

| Candidato | Modelo (LLM) | Discursivas | Múltipla Escolha |
|-----------|--------------|:-----------:|:----------------:|
| Poliana | Llama 4 Maverick 17B | 10 | 106 |
| Thomas  | GPT-5.4 Nano | 10 | 106 |
| Renato  | GPT-4o Mini | 10 | 106 |
| Eduardo | GPT-5 Nano | 10 | 106 |
| Helena  | GPT 5.4 PRO | 10 | 106 |
| Rafael  | GPT-5.4 | 10 | 106 |
| Wilson  | GPT-4.1 Nano | 10 | 102 |

---

## 🏗️ Arquitetura

Aplicação modular (Separation of Concerns), com persistência **100% local** (SQLite + ChromaDB) e inferência via APIs de LLM.

```
Atividade_3/
├── app.py                 # Aplicação web Flask (dashboard + API REST)
├── main.py                # Interface de linha de comando (CLI alternativa)
├── config.py              # Carrega .env e instancia o cliente do modelo Juiz
├── database.py            # SQLite: schema, importação dos Parquets, dump SQL
├── rag_engine.py          # Extração PDF (pypdf), chunking, embeddings e busca vetorial
├── pipeline.py            # Inferência Sem/Com RAG + LLM-as-a-Judge (CoT em JSON)
├── analytics.py           # Estatísticas, correlação de Spearman e gráficos (matplotlib)
├── report_builder.py      # Relatórios PDF individuais e consolidado (fpdf2)
├── templates/             # index.html, login.html (interface web)
├── static/                # css/ e js/ do frontend
├── documentos/            # Corpus de legislações (PDF/TXT) para o RAG
├── chroma_db/             # Vector store ChromaDB (gerado na indexação)
├── Dataset/               # oab_exams.parquet (738) e oab-bench.parquet (70)
├── docs/                  # Relatórios, manual, diagrama e apresentação gerados
├── requirements.txt       # Dependências Python
└── .env                   # Credenciais (fora do versionamento)
```

> O diagrama completo de arquitetura está em `docs/Arquitetura_OAB_RAG.png`.

### Stack técnica
- **Backend:** Flask · SQLite · threading (execução assíncrona do pipeline)
- **RAG:** ChromaDB (persistente) · SentenceTransformers `all-MiniLM-L6-v2` (embeddings locais, 384d) · chunking 800/overlap 150 · `top_k=3`
- **LLMs (multi-provedor):** Azure OpenAI, OpenAI-compatible, Groq, Google Gemini, Anthropic
- **Análise/Relatórios:** matplotlib · SciPy (Spearman) · fpdf2

---

## 🛠️ Instalação

### 1. Pré-requisitos
- **Python 3.12+**
- Conexão à internet (chamadas às APIs de LLM e download único do modelo de embeddings)

### 2. Dependências
```bash
pip install -r requirements.txt
```

### 3. Credenciais (`.env`)
Crie/edite o arquivo `.env` na pasta do projeto (já protegido pelo `.gitignore`):
```env
AZURE_OPENAI_KEY="<sua-chave>"
AZURE_OPENAI_ENDPOINT="https://<seu-endpoint>/"
AZURE_OPENAI_CHAT_DEPLOYMENT="gpt-4o-mini"   # modelo Juiz padrão
AZURE_OPENAI_API_VERSION="2025-01-01-preview"
# Opcionais (defaults: admin / senha definida no app):
# ADMIN_USERNAME="admin"
# ADMIN_PASSWORD="<senha>"
```
> As credenciais de cada LLM dos candidatos são configuradas pela própria interface (aba **Modelos**) e ficam salvas no SQLite.

---

## 🚀 Execução

### Opção A — Aplicação Web (recomendada)
```bash
python app.py
```
Acesse **http://localhost:5000**, faça login e utilize o painel:

| Área | Função |
|------|--------|
| **Dashboard** | Indicadores globais, painel de candidatos e gráficos por matéria |
| **Questões** | Explorador de questões, respostas, notas e justificativas |
| **Vetorização** | Base de conhecimento RAG (legislações e status de embeddings) |
| **Modelos** | Cadastro e validação (UP/DOWN) das APIs de LLM |
| **Ações de Controle** | Inicializar Banco · Indexar RAG · Rodar Pipeline · Exportar SQL · Excluir · Relatórios PDF |

Fluxo típico: **Inicializar Banco** → **Indexar RAG (Chroma)** → **Rodar Pipeline RAG** (por candidato ou geral) → relatórios.

> Para produção, é possível servir via `gunicorn` (incluído no `requirements.txt`).

### Opção B — Linha de Comando (CLI)
```bash
python main.py --setup        # cria o banco e importa as questões
python main.py --ingest       # indexa as legislações no ChromaDB
python main.py --run-eval     # inferência (Sem/Com RAG) + Juiz
python main.py --stats        # estatísticas e gráfico comparativo
python main.py --export-dump  # dump SQL de backup
python main.py --all          # executa todas as etapas em sequência
python main.py --run-eval --limit 2   # teste rápido com N questões
```

---

## 🔬 Metodologia (resumo)

- **Condições controladas:** o enunciado e a instrução-base são idênticos; a única diferença entre Sem RAG e Com RAG é a injeção dos `top_k=3` fragmentos legais recuperados por similaridade semântica. Temperatura fixada em `0.0` (fallback `1.0` para modelos que não a suportam).
- **Juiz (LLM-as-a-Judge):** modelo estável (`gpt-4o-mini`) em modo JSON determinístico. Múltipla escolha recebe nota 1,0/0,0 contra o gabarito; discursivas são pontuadas por subpergunta até o teto do espelho. Cada nota acompanha justificativa (Chain-of-Thought) e análise de impacto do RAG.
- **Correlação de Spearman (ρ):** mede a relação monótona entre o peso/dificuldade da questão e a taxa de acerto proporcional, contrastando as condições Sem RAG e Com RAG.

Detalhamento completo em `docs/Relatorio_Metodologia_Dataset.pdf`.

---

## 📚 Documentação Gerada (`docs/`)

| Arquivo | Conteúdo |
|---------|----------|
| `Relatorio_Apresentacao_Atividade3.pdf` | Resultados e análise empírica (LLMs, RAG, CoT, estatística) |
| `Relatorio_Metodologia_Dataset.pdf` | Proveniência do dataset, prompts, critérios do Juiz, limitações e trabalhos futuros |
| `Manual_da_Ferramenta_OAB_RAG.pdf` | Manual de cada funcionalidade da aplicação |
| `Arquitetura_OAB_RAG.png` / `.pdf` | Diagrama de arquitetura |
| `Apresentacao_OAB_RAG.pptx` | Slides com prints reais da aplicação |
| `comparativo_rag.png` | Gráfico comparativo de desempenho |

---

## 📁 Entregáveis
- Código-fonte da aplicação web e da CLI
- `oab_database_backup.sql` — dump completo do banco com respostas e notas
- Relatórios e apresentação em `docs/`

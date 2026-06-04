# ⚖️ OAB RAG Evaluator — Tópicos Avançados 2026.1 (Equipe JUD)

Avaliação empírica do impacto de **RAG (Retrieval-Augmented Generation)** e de **resolução temporal** (uso de legislação vigente) na resolução de questões do **Exame da OAB** (FGV).

Cada questão é resolvida em duas condições — **Sem RAG** e **Com RAG** — e corrigida automaticamente por um modelo **Juiz (LLM-as-a-Judge)**. Os resultados são consolidados em um dashboard web e em relatórios.

> **Equipe JUD** — Programa de Pós-Graduação em Ciência da Computação (PROCC) / Universidade Federal de Sergipe (UFS) · Atividade 3.

> 📂 **A aplicação está na pasta [`Atividade_3/`](Atividade_3/).** Veja o guia técnico completo em **[`Atividade_3/README.md`](Atividade_3/README.md)**.

---

## 📌 Visão Geral do Estudo

| Item | Valor |
|------|-------|
| Questões avaliadas | **808** (738 múltipla escolha + 70 discursivas) |
| Edições de exame (1ª fase) | 8 edições (2010-01 a 2012-08) |
| Discursivas (2ª fase) | Exames 39 e 40, 7 áreas do Direito |
| Integrantes / Modelos | 7 candidatos, cada um com um LLM distinto |
| Base de conhecimento RAG | 43 legislações · 10.589 chunks · 27 áreas |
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

## 🚀 Início Rápido

```bash
cd Atividade_3
pip install -r requirements.txt

# Configure as credenciais em Atividade_3/.env (veja o README detalhado)

python app.py          # aplicação web em http://localhost:5000
```

Fluxo no painel web: **Inicializar Banco → Indexar RAG (Chroma) → Rodar Pipeline RAG → Relatórios**.
Também há uma CLI alternativa: `python main.py --all`.

---

## 🏗️ Arquitetura (resumo)

- **Backend:** Flask · SQLite · execução assíncrona do pipeline
- **RAG:** ChromaDB · embeddings locais `all-MiniLM-L6-v2` · chunking 800/overlap 150 · `top_k=3`
- **LLMs (multi-provedor):** Azure OpenAI, OpenAI-compatible, Groq, Gemini, Anthropic
- **Avaliação/Relatórios:** matplotlib · SciPy (Spearman) · fpdf2

Diagrama completo: [`Atividade_3/docs/Arquitetura_OAB_RAG.png`](Atividade_3/docs/Arquitetura_OAB_RAG.png).

---

## 📚 Documentação (`Atividade_3/docs/`)

| Arquivo | Conteúdo |
|---------|----------|
| `Relatorio_Apresentacao_Atividade3.pdf` | Resultados e análise empírica |
| `Relatorio_Metodologia_Dataset.pdf` | Dataset, prompts, critérios do Juiz, limitações e trabalhos futuros |
| `Manual_da_Ferramenta_OAB_RAG.pdf` | Manual de cada funcionalidade |
| `Arquitetura_OAB_RAG.png` / `.pdf` | Diagrama de arquitetura |
| `Apresentacao_OAB_RAG.pptx` | Slides com prints reais da aplicação |

---

## 🔐 Segurança

As credenciais de API **não** estão no repositório: o `.env`, o banco local e o vetor `chroma_db/` são ignorados pelo Git, e o dump SQL versionado tem as credenciais **redigidas**. Configure suas próprias chaves localmente em `Atividade_3/.env`.

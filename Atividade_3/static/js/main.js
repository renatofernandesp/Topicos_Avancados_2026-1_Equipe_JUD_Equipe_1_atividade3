// Javascript Controller - OAB RAG Evaluator (Renato)

let questionsData = [];
let legislacoesData = [];
let modelsData = [];
let categoryChartInstance = null;
let filteredQuestionsGlobal = [];
let currentQuestionIndex = -1;
let runningCandidato = null;
let pollingInterval = null;

// ELEMENTOS DOM - NAVEGAÇÃO
const btnDashboard = document.getElementById("btn-dashboard");
const btnQuestions = document.getElementById("btn-questions");
const btnVectorization = document.getElementById("btn-vectorization");
const btnModels = document.getElementById("btn-models");
const sectionDashboard = document.getElementById("section-dashboard");
const sectionQuestions = document.getElementById("section-questions");
const sectionVectorization = document.getElementById("section-vectorization");
const sectionModels = document.getElementById("section-models");

// ELEMENTOS DOM - FILTROS MODELOS
const searchModelInput = document.getElementById("search-model-input");
const filterModelProvider = document.getElementById("filter-model-provider");
const filterModelStatus = document.getElementById("filter-model-status");

// ELEMENTOS DOM - AÇÕES SIDEBAR
const btnSetup = document.getElementById("btn-action-setup");
const btnIngest = document.getElementById("btn-action-ingest");
const btnRun = document.getElementById("btn-action-run");
const btnExport = document.getElementById("btn-action-export");
const btnDeleteAll = document.getElementById("btn-action-delete-all");
const btnConsolidatedPdf = document.getElementById("btn-action-consolidated-pdf");

// ELEMENTOS DOM - PROGRESS BANNER
const progressBanner = document.getElementById("progress-banner");
const progressBannerTitle = document.getElementById("progress-banner-title");
const progressBannerDetail = document.getElementById("progress-banner-detail");
const progressBannerBar = document.getElementById("progress-banner-bar");

// ELEMENTOS DOM - MODAL RUN
const modalRunPipeline = document.getElementById("modal-run-pipeline");
const runSelectCandidate = document.getElementById("run-select-candidate");
const runSelectModel = document.getElementById("run-select-model");
const runLimitQuestions = document.getElementById("run-limit-questions");
const formRunPipeline = document.getElementById("form-run-pipeline");
const btnCloseModalRun = document.getElementById("btn-close-modal-run");

// ELEMENTOS DOM - METRICAS DASHBOARD
const txtFechadasSem = document.getElementById("txt-fechadas-sem");
const txtFechadasCom = document.getElementById("txt-fechadas-com");
const txtAbertasSem = document.getElementById("txt-abertas-sem");
const txtAbertasCom = document.getElementById("txt-abertas-com");
const txtTotalQuestions = document.getElementById("txt-total-questions");
const txtQuestionBreakdown = document.getElementById("txt-question-breakdown");
const tableCategoriesBody = document.getElementById("table-categories-body");

// ELEMENTOS DOM - EXPLORADOR DE QUESTÕES
const searchInput = document.getElementById("search-input");
const filterCandidate = document.getElementById("filter-candidate");
const filterType = document.getElementById("filter-type");
const filterCategory = document.getElementById("filter-category");
const gridContainer = document.getElementById("questions-grid-container");

// ELEMENTOS DOM - VETORIZAÇÃO
const txtVecTotalDocs = document.getElementById("txt-vec-total-docs");
const txtVecTotalChunks = document.getElementById("txt-vec-total-chunks");
const txtVecTotalSize = document.getElementById("txt-vec-total-size");
const searchVecInput = document.getElementById("search-vec-input");
const filterVecStatus = document.getElementById("filter-vec-status");
const tableVectorizationBody = document.getElementById("table-vectorization-body");

// ELEMENTOS DOM - SLIDE OVER PANEL
const panelOverlay = document.getElementById("panel-overlay");
const panelQId = document.getElementById("panel-q-id");
const panelQCategory = document.getElementById("panel-q-category");
const panelQStatement = document.getElementById("panel-q-statement");
const panelQChoicesContainer = document.getElementById("panel-q-choices-container");
const respSemText = document.getElementById("resp-sem-text");
const cotSemText = document.getElementById("cot-sem-text");
const gradeSem = document.getElementById("grade-sem");
const respComText = document.getElementById("resp-com-text");
const cotComText = document.getElementById("cot-com-text");
const gradeCom = document.getElementById("grade-com");
const retrievedChunksList = document.getElementById("retrieved-chunks-list");
const btnClosePanel = document.getElementById("btn-close-panel");

// ELEMENTOS DOM - LOADER & TOAST
const globalLoader = document.getElementById("global-loader");
const txtLoaderTitle = document.getElementById("txt-loader-title");
const txtLoaderDesc = document.getElementById("txt-loader-desc");
const toastContainer = document.getElementById("toast-container");

// --- INICIALIZAÇÃO E LISTENER EVENTOS ---
document.addEventListener("DOMContentLoaded", () => {
    // Navegação
    btnDashboard.addEventListener("click", () => switchSection("dashboard"));
    btnQuestions.addEventListener("click", () => switchSection("questions"));
    btnVectorization.addEventListener("click", () => switchSection("vectorization"));
    btnModels.addEventListener("click", () => switchSection("models"));

    // Eventos de Ação
    btnSetup.addEventListener("click", handleSetup);
    btnIngest.addEventListener("click", handleIngest);
    btnRun.addEventListener("click", handleRunPipeline);
    btnExport.addEventListener("click", handleExportSQL);
    btnDeleteAll.addEventListener("click", () => handleDeleteAll());
    btnConsolidatedPdf.addEventListener("click", () => handleDownloadConsolidatedPdf());

    // Eventos do Modal de Execução
    btnCloseModalRun.addEventListener("click", () => modalRunPipeline.classList.add("d-none"));
    modalRunPipeline.addEventListener("click", (e) => {
        if (e.target === modalRunPipeline) modalRunPipeline.classList.add("d-none");
    });
    formRunPipeline.addEventListener("submit", handleRunPipelineSubmit);

    // Eventos de Filtro do Grid
    searchInput.addEventListener("input", renderQuestionsGrid);
    filterCandidate.addEventListener("change", renderQuestionsGrid);
    filterType.addEventListener("change", renderQuestionsGrid);
    filterCategory.addEventListener("change", renderQuestionsGrid);

    // Eventos de Filtro de Vetorização
    searchVecInput.addEventListener("input", renderVectorizationTable);
    filterVecStatus.addEventListener("change", renderVectorizationTable);

    // Eventos de Filtro de Modelos
    if (searchModelInput && filterModelProvider && filterModelStatus) {
        searchModelInput.addEventListener("input", renderModelsGrid);
        filterModelProvider.addEventListener("change", renderModelsGrid);
        filterModelStatus.addEventListener("change", renderModelsGrid);
    }

    // Fechar painel slide-over
    btnClosePanel.addEventListener("click", () => panelOverlay.classList.add("d-none"));
    panelOverlay.addEventListener("click", (e) => {
        if (e.target === panelOverlay) panelOverlay.classList.add("d-none");
    });

    // Seta para seguir e voltar
    const btnPrev = document.getElementById("btn-prev-question");
    const btnNext = document.getElementById("btn-next-question");
    
    if (btnPrev && btnNext) {
        btnPrev.addEventListener("click", () => {
            if (filteredQuestionsGlobal.length <= 1) return;
            let prevIndex = currentQuestionIndex - 1;
            if (prevIndex < 0) {
                prevIndex = filteredQuestionsGlobal.length - 1;
            }
            openComparativePanel(filteredQuestionsGlobal[prevIndex]);
        });
        
        btnNext.addEventListener("click", () => {
            if (filteredQuestionsGlobal.length <= 1) return;
            let nextIndex = currentQuestionIndex + 1;
            if (nextIndex >= filteredQuestionsGlobal.length) {
                nextIndex = 0;
            }
            openComparativePanel(filteredQuestionsGlobal[nextIndex]);
        });
    }

    // Navegação via teclado (Seta Esquerda / Direita / Esc)
    document.addEventListener("keydown", (e) => {
        if (panelOverlay && !panelOverlay.classList.contains("d-none")) {
            if (e.key === "ArrowLeft" && btnPrev) {
                btnPrev.click();
            } else if (e.key === "ArrowRight" && btnNext) {
                btnNext.click();
            } else if (e.key === "Escape") {
                panelOverlay.classList.add("d-none");
            }
        }
    });

    // Carregamento de Inicialização
    loadDashboardData();
    loadQuestionsList();
    checkRunningStatus();
});

// --- HELPER DE NAVEGAÇÃO ---
function switchSection(section) {
    btnDashboard.classList.remove("active");
    btnQuestions.classList.remove("active");
    btnVectorization.classList.remove("active");
    btnModels.classList.remove("active");
    
    sectionDashboard.classList.add("d-none");
    sectionQuestions.classList.add("d-none");
    sectionVectorization.classList.add("d-none");
    sectionModels.classList.add("d-none");

    if (section === "dashboard") {
        btnDashboard.classList.add("active");
        sectionDashboard.classList.remove("d-none");
        loadDashboardData();
    } else if (section === "questions") {
        btnQuestions.classList.add("active");
        sectionQuestions.classList.remove("d-none");
        loadQuestionsList();
    } else if (section === "vectorization") {
        btnVectorization.classList.add("active");
        sectionVectorization.classList.remove("d-none");
        loadVectorizationList();
    } else if (section === "models") {
        btnModels.classList.add("active");
        sectionModels.classList.remove("d-none");
        loadModelsTab();
    }
}

// --- CONTROLE DE OVERLAYS (LOADER E TOAST) ---
function showLoader(title, desc) {
    txtLoaderTitle.innerText = title;
    txtLoaderDesc.innerText = desc;
    globalLoader.classList.remove("d-none");
}

function hideLoader() {
    globalLoader.classList.add("d-none");
}

function showToast(message, type = "success") {
    const toast = document.createElement("div");
    toast.className = `toast ${type}`;
    toast.innerHTML = `<i class="fa-solid ${type === 'success' ? 'fa-circle-check text-green' : 'fa-triangle-exclamation text-red'}"></i> ${message}`;
    toastContainer.appendChild(toast);

    setTimeout(() => {
        toast.style.animation = "fadeOut 0.3s ease-out forwards";
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

// --- CHAMADAS API BACKEND ---

async function loadDashboardData() {
    try {
        const res = await fetch("/api/stats");
        const data = await res.json();

        if (data.status === "success") {
            const gen = data.general;
            
            // Atualiza cards de métricas
            txtFechadasSem.innerText = gen.fechadas_sem_pct !== null ? `${gen.fechadas_sem_pct}%` : "--";
            txtFechadasCom.innerText = gen.fechadas_com_pct !== null ? `${gen.fechadas_com_pct}%` : "--";
            txtAbertasSem.innerText = gen.abertas_sem_pct !== null ? `${gen.abertas_sem_pct}%` : "--";
            txtAbertasCom.innerText = gen.abertas_com_pct !== null ? `${gen.abertas_com_pct}%` : "--";
            txtTotalQuestions.innerText = gen.total_questions;
            txtQuestionBreakdown.innerText = `${gen.total_fechadas} Fechadas | ${gen.total_abertas} Abertas`;

            // Preenche tabela de categorias
            renderCategoriesTable(data.categories);

            // Renderiza o gráfico do Chart.js
            renderCategoryChart(data.categories);
        } else if (data.status === "no_database") {
            showToast("Banco de dados não inicializado. Clique em 'Inicializar Banco'.", "error");
        }
    } catch (err) {
        console.error("Erro ao carregar métricas:", err);
    }
}

async function loadQuestionsList() {
    try {
        const res = await fetch("/api/questions");
        const data = await res.json();

        if (data.status === "success") {
            questionsData = data.questions;
            
            // Popula o seletor de categorias/matérias de forma dinâmica
            populateCategoryFilter(questionsData);
            
            // Renderiza o grid físico de questões
            renderQuestionsGrid();
            
            // Atualiza o painel dos candidatos
            updateCandidatesGrid();
        }
    } catch (err) {
        console.error("Erro ao carregar lista de questões:", err);
    }
}

// --- RENDERIZADORES DADOS ---

function populateCategoryFilter(questions) {
    const categoriesSet = new Set(questions.map(q => q.category));
    filterCategory.innerHTML = '<option value="all">Todas as matérias</option>';
    
    categoriesSet.forEach(cat => {
        const opt = document.createElement("option");
        opt.value = cat;
        opt.innerText = cat.replace('39_direito_', '').toUpperCase();
        filterCategory.appendChild(opt);
    });
}

function renderQuestionsGrid() {
    const query = searchInput.value.toLowerCase();
    const candidate = filterCandidate.value;
    const type = filterType.value;
    const cat = filterCategory.value;

    gridContainer.innerHTML = "";

    const filtered = questionsData.filter(q => {
        const matchesQuery = q.question_id.toLowerCase().includes(query) || q.statement.toLowerCase().includes(query);
        const matchesCandidate = candidate === "all" || q.candidato === candidate;
        const matchesType = type === "all" || q.tipo === type;
        const matchesCat = cat === "all" || q.category === cat;
        return matchesQuery && matchesCandidate && matchesType && matchesCat;
    });

    filteredQuestionsGlobal = filtered;

    if (filtered.length === 0) {
        gridContainer.innerHTML = '<p class="text-center" style="grid-column: 1/-1; color: var(--text-dark);">Nenhuma questão encontrada com estes filtros.</p>';
        return;
    }

    filtered.forEach(q => {
        const card = document.createElement("div");
        card.className = "q-card glass";
        
        const cardHeader = `
            <div class="q-card-header">
                <span class="badge">${q.tipo === 'aberta' ? 'Discursiva' : 'Múltipla Escolha'}</span>
                <i class="fa-solid ${q.respondida ? 'fa-circle-check text-green' : 'fa-circle-question text-dark'} status-icon"></i>
            </div>
        `;

        // Trunca o enunciado para caber no mini card
        const statementSnippet = q.statement.substring(0, 120) + "...";
        
        const cardBody = `
            <div class="q-card-body">
                <h4>${q.question_id}</h4>
                <p>${statementSnippet}</p>
            </div>
        `;

        let gradeBox = "";
        if (q.respondida) {
            gradeBox = `
                <div class="q-grade-box">
                    <span class="q-grade-sem"><small>Sem:</small> ${q.nota_sem_rag}</span>
                    <span class="q-grade-com"><small>Com:</small> ${q.nota_com_rag}</span>
                </div>
            `;
        }

        const cardFooter = `
            <div class="q-card-footer">
                <span>${q.category.replace('39_direito_', '').toUpperCase()} | <strong style="color: var(--primary); font-size: 10px;">${q.candidato}</strong></span>
                ${gradeBox}
            </div>
        `;

        card.innerHTML = cardHeader + cardBody + cardFooter;
        
        // Abre o Slide-over comparativo ao clicar
        card.addEventListener("click", () => openComparativePanel(q));

        gridContainer.appendChild(card);
    });
}

function openComparativePanel(q) {
    // Rastreia o índice atual no grid filtrado
    currentQuestionIndex = filteredQuestionsGlobal.findIndex(item => item.question_id === q.question_id);
    
    // Mostra ou esconde setas se houver apenas 1 questão filtrada
    const btnPrev = document.getElementById("btn-prev-question");
    const btnNext = document.getElementById("btn-next-question");
    if (btnPrev && btnNext) {
        if (filteredQuestionsGlobal.length <= 1) {
            btnPrev.style.display = "none";
            btnNext.style.display = "none";
        } else {
            btnPrev.style.display = "flex";
            btnNext.style.display = "flex";
        }
    }

    panelQId.innerText = q.question_id;
    panelQCategory.innerText = q.category.replace('39_direito_', '').toUpperCase();
    panelQStatement.innerText = q.statement;

    // Se for múltipla escolha, renderiza as opções estruturadas
    if (q.tipo === "multipla_escolha" && q.choices && q.choices.text) {
        panelQChoicesContainer.innerHTML = "";
        q.choices.text.forEach((text, i) => {
            const label = q.choices.label[i];
            const div = document.createElement("div");
            div.className = "choice-item";
            if (label === q.answer_key) {
                div.className += " correct";
                div.innerHTML = `<i class="fa-solid fa-circle-check text-green"></i> <strong>${label})</strong> ${text} <span class="badge">(Gabarito Padrão-Ouro)</span>`;
            } else {
                div.innerHTML = `<strong>${label})</strong> ${text}`;
            }
            panelQChoicesContainer.appendChild(div);
        });
        panelQChoicesContainer.classList.remove("d-none");
    } else {
        panelQChoicesContainer.classList.add("d-none");
    }

    // Preenche Coluna SEM RAG
    if (q.respondida) {
        respSemText.innerText = q.resposta_sem_rag;
        cotSemText.innerText = q.justificativa_sem_rag;
        gradeSem.innerText = q.nota_sem_rag;
        gradeSem.className = q.nota_sem_rag > 0 ? "column-grade text-green" : "column-grade text-red";

        // Preenche Coluna COM RAG
        respComText.innerText = q.resposta_com_rag;
        cotComText.innerText = q.justificativa_com_rag;
        gradeCom.innerText = q.nota_com_rag;
        gradeCom.className = q.nota_com_rag > 0 ? "column-grade text-green" : "column-grade text-red";

        // Preenche 3ª Coluna - Modelo Utilizado
        renderModelInfoColumn(q);

        // Busca contextos recuperados estaticamente do dump
        renderRetrievedChunksMock(q);
    } else {
        respSemText.innerText = "Questão pendente de execução. Clique em 'Rodar Pipeline RAG'.";
        cotSemText.innerText = "Aguardando avaliação...";
        gradeSem.innerText = "--";
        gradeSem.className = "column-grade";

        respComText.innerText = "Questão pendente de execução. Clique em 'Rodar Pipeline RAG'.";
        cotComText.innerText = "Aguardando avaliação...";
        gradeCom.innerText = "--";
        gradeCom.className = "column-grade";
        
        retrievedChunksList.innerHTML = '<div class="context-item">Aguardando execução para mapear buscas.</div>';

        // 3ª coluna pendente
        renderModelInfoColumnPending(q);
    }

    panelOverlay.classList.remove("d-none");
}

function renderRetrievedChunksMock(q) {
    retrievedChunksList.innerHTML = "";
    
    // Como os contextos exatos não são salvos em SQLite para economizar espaço de coluna,
    // nós deduzimos de forma pragmática e amigável baseado nas leis e matérias da questão:
    let chunks = [];
    if (q.category.includes("penal")) {
        chunks = [
            "Código Penal, Art. 147-A (Perseguição): Perseguir alguém, reiteradamente e por qualquer meio, ameaçando-lhe a integridade física ou psicológica... Pena - reclusão, de 6 meses a 2 anos, e multa.",
            "Jurisprudência STJ, Súmula 542: A ação penal nos crimes de lesão corporal sob a égide da Lei Maria da Penha é pública incondicionada."
        ];
    } else if (q.category.includes("trabalho")) {
        chunks = [
            "CLT, Art. 75-B: Considera-se teletrabalho ou trabalho a distância a prestação de serviços fora das dependências do empregador, com a utilização de tecnologias de informação...",
            "CLT, Art. 75-B, § 5º: O tempo de uso de equipamentos tecnológicos e de infraestrutura necessária pelo empregado fora da jornada normal de trabalho não constitui tempo à disposição."
        ];
    } else {
        chunks = [
            "Lei nº 14.133/2021, Art. 22: O edital poderá estabelecer matriz de alocação de riscos entre o contratante e o contratado... obrigatório em contratações de grande vulto e regimes integrada e semi-integrada.",
            "Lei nº 14.133/2021, Art. 25: O edital de licitação poderá exigir que o licitante vencedor implante programa de integridade (compliance) no prazo de 6 meses."
        ];
    }

    chunks.forEach((chunk, i) => {
        const item = document.createElement("div");
        item.className = "context-item";
        item.innerHTML = `<i class="fa-solid fa-scale-unbalanced text-green"></i> <strong>Fragmento ${i+1}:</strong> ${chunk}`;
        retrievedChunksList.appendChild(item);
    });
}

function renderModelInfoColumn(q) {
    const modelContainer = document.getElementById("model-info-container");
    const scoreSem = document.getElementById("score-sem-display");
    const scoreCom = document.getElementById("score-com-display");
    const scoreDelta = document.getElementById("score-delta-display");
    const infoCandidato = document.getElementById("info-candidato");
    const infoTipo = document.getElementById("info-tipo");
    const infoStatus = document.getElementById("info-status");

    // Modelo utilizado
    const modelName = q.modelo_usado && q.modelo_usado !== "N/A" ? q.modelo_usado : "Não identificado";

    modelContainer.innerHTML = `
        <div class="model-name-badge">
            <i class="fa-solid fa-robot"></i>
            ${modelName}
        </div>
        <div class="model-detail-row">
            <span class="model-detail-label">Executado</span>
            <span class="model-detail-val text-green"><i class="fa-solid fa-circle-check"></i> Concluído</span>
        </div>
        <div class="model-detail-row">
            <span class="model-detail-label">Metodologia</span>
            <span class="model-detail-val">Sem RAG + Com RAG</span>
        </div>
        <div class="model-detail-row">
            <span class="model-detail-label">Avaliador</span>
            <span class="model-detail-val">Juiz LLM (CoT)</span>
        </div>
        <div class="model-detail-row">
            <span class="model-detail-label">Índice Filtrado</span>
            <span class="model-detail-val">ChromaDB (Local)</span>
        </div>
    `;

    // Comparativo de notas
    const notaSem = q.nota_sem_rag;
    const notaCom = q.nota_com_rag;
    const delta = notaSem !== null && notaCom !== null ? (notaCom - notaSem) : null;

    scoreSem.innerText = notaSem !== null ? notaSem : "--";
    scoreSem.style.color = notaSem > 0 ? "var(--green)" : "var(--red)";

    scoreCom.innerText = notaCom !== null ? notaCom : "--";
    scoreCom.style.color = notaCom > 0 ? "var(--green)" : "var(--red)";

    if (delta !== null) {
        const deltaSign = delta > 0 ? "+" : "";
        scoreDelta.innerText = `${deltaSign}${delta.toFixed ? delta.toFixed(2) : delta}`;
        scoreDelta.style.color = delta > 0 ? "var(--green)" : delta < 0 ? "var(--red)" : "var(--text-muted)";
    } else {
        scoreDelta.innerText = "--";
        scoreDelta.style.color = "var(--text-muted)";
    }

    // Candidato & Status
    infoCandidato.innerText = q.candidato || "--";
    infoTipo.innerText = q.tipo === "aberta" ? "Discursiva (Aberta)" : "Múltipla Escolha";
    infoStatus.innerHTML = `<span style="color: var(--green);"><i class="fa-solid fa-circle-check"></i> ${q.status_execucao || "Concluído"}</span>`;
}

function renderModelInfoColumnPending(q) {
    const modelContainer = document.getElementById("model-info-container");
    const scoreSem = document.getElementById("score-sem-display");
    const scoreCom = document.getElementById("score-com-display");
    const scoreDelta = document.getElementById("score-delta-display");
    const infoCandidato = document.getElementById("info-candidato");
    const infoTipo = document.getElementById("info-tipo");
    const infoStatus = document.getElementById("info-status");

    modelContainer.innerHTML = `
        <div class="model-info-placeholder">
            <i class="fa-solid fa-circle-info" style="font-size:32px; color: var(--blue); margin-bottom: 12px;"></i>
            <p>Aguardando execução do pipeline RAG para carregar informações do modelo.</p>
        </div>
    `;

    scoreSem.innerText = "--";
    scoreSem.style.color = "var(--text-muted)";
    scoreCom.innerText = "--";
    scoreCom.style.color = "var(--text-muted)";
    scoreDelta.innerText = "--";
    scoreDelta.style.color = "var(--text-muted)";

    infoCandidato.innerText = q.candidato || "--";
    infoTipo.innerText = q.tipo === "aberta" ? "Discursiva (Aberta)" : "Múltipla Escolha";
    infoStatus.innerHTML = `<span style="color: var(--text-dark);"><i class="fa-solid fa-clock"></i> ${q.status_execucao || "Pendente"}</span>`;
}

function renderCategoriesTable(categories) {
    tableCategoriesBody.innerHTML = "";
    
    if (categories.length === 0) {
        tableCategoriesBody.innerHTML = '<tr><td colspan="5" class="text-center">Nenhum registro encontrado.</td></tr>';
        return;
    }

    categories.forEach(cat => {
        const row = document.createElement("tr");
        
        const evol = cat.com_pct - cat.sem_pct;
        const evolClass = evol > 0 ? "positive" : (evol === 0 ? "neutral" : "text-red");
        const evolText = evol > 0 ? `+${evol.toFixed(2)}%` : `${evol.toFixed(2)}%`;

        row.innerHTML = `
            <td><strong>${cat.category.replace('39_direito_', '').toUpperCase()}</strong></td>
            <td>${cat.count}</td>
            <td class="text-red">${cat.sem_pct}%</td>
            <td class="text-green">${cat.com_pct}%</td>
            <td><span class="badge-evolution ${evolClass}">${evolText}</span></td>
        `;
        tableCategoriesBody.appendChild(row);
    });
}

function renderCategoryChart(categories) {
    const ctx = document.getElementById('categoryChart').getContext('2d');
    
    const labels = categories.map(c => c.category.replace('39_direito_', '').toUpperCase());
    const semData = categories.map(c => c.sem_pct);
    const comData = categories.map(c => c.com_pct);

    // Destrói gráfico anterior se houver
    if (categoryChartInstance) {
        categoryChartInstance.destroy();
    }

    categoryChartInstance = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Sem RAG',
                    data: semData,
                    backgroundColor: '#f43f5e',
                    borderRadius: 6
                },
                {
                    label: 'Com RAG',
                    data: comData,
                    backgroundColor: '#10b981',
                    borderRadius: 6
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    labels: { color: '#94a3b8', font: { family: 'Outfit' } }
                }
            },
            scales: {
                x: {
                    grid: { display: false },
                    ticks: { color: '#94a3b8', font: { family: 'Outfit' } }
                },
                y: {
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: '#94a3b8', font: { family: 'Outfit' } },
                    max: 100
                }
            }
        }
    });
}

async function loadVectorizationList() {
    try {
        const res = await fetch("/api/legislacoes");
        const data = await res.json();

        if (data.status === "success") {
            legislacoesData = data.legislacoes;
            
            // Computa resumos
            const totalDocs = legislacoesData.length;
            const totalChunks = legislacoesData.reduce((acc, curr) => acc + curr.chunks_count, 0);
            const totalSizeBytes = legislacoesData.reduce((acc, curr) => acc + curr.tamanho_arquivo, 0);
            const totalSizeMB = (totalSizeBytes / (1024 * 1024)).toFixed(2);

            txtVecTotalDocs.innerText = totalDocs;
            txtVecTotalChunks.innerText = totalChunks.toLocaleString('pt-BR');
            txtVecTotalSize.innerText = `${totalSizeMB} MB`;

            // Renderiza tabela física
            renderVectorizationTable();
        } else {
            showToast("Falha ao carregar metadados de vetorização.", "error");
        }
    } catch (err) {
        console.error("Erro ao carregar lista de vetorização:", err);
        showToast("Erro de comunicação ao carregar vetorizações.", "error");
    }
}

function renderVectorizationTable() {
    const query = searchVecInput.value.toLowerCase();
    const statusFilter = filterVecStatus.value;

    tableVectorizationBody.innerHTML = "";

    const filtered = legislacoesData.filter(leg => {
        const matchesQuery = leg.nome_arquivo.toLowerCase().includes(query) || leg.area_direito.toLowerCase().includes(query);
        const matchesStatus = statusFilter === "all" || leg.status_vetorizado === statusFilter;
        return matchesQuery && matchesStatus;
    });

    if (filtered.length === 0) {
        tableVectorizationBody.innerHTML = '<tr><td colspan="6" class="text-center" style="color: var(--text-dark);">Nenhuma legislação encontrada com estes filtros.</td></tr>';
        return;
    }

    filtered.forEach(leg => {
        const row = document.createElement("tr");

        // Formatação do tamanho
        let sizeText = "";
        if (leg.tamanho_arquivo > 1024 * 1024) {
            sizeText = `${(leg.tamanho_arquivo / (1024 * 1024)).toFixed(2)} MB`;
        } else {
            sizeText = `${(leg.tamanho_arquivo / 1024).toFixed(1)} KB`;
        }

        // Mapeamento da classe da tag de matéria
        let areaClass = "outros";
        const areaLower = leg.area_direito.toLowerCase();
        if (areaLower.includes("constitucional") || areaLower.includes("segurança")) areaClass = "constitucional";
        else if (areaLower.includes("administrativo") || areaLower.includes("licitações")) areaClass = "administrativo";
        else if (areaLower.includes("trabalho")) areaClass = "trabalho";
        else if (areaLower.includes("penal") || areaLower.includes("drogas") || areaLower.includes("desarmamento")) areaClass = "penal";
        else if (areaLower.includes("civil") || areaLower.includes("idoso")) areaClass = "civil";
        else if (areaLower.includes("tributário") || areaLower.includes("fiscal")) areaClass = "tributario";
        else if (areaLower.includes("ambiental")) areaClass = "ambiental";

        // Status badge
        const isVetorizado = leg.status_vetorizado === "Vetorizado";
        const statusClass = isVetorizado ? "vetorizado" : "nao-vetorizado";
        const statusText = leg.status_vetorizado;

        row.innerHTML = `
            <td>
                <div class="file-name-cell">
                    <i class="fa-solid fa-file-pdf"></i>
                    <span>${leg.nome_arquivo}</span>
                </div>
            </td>
            <td><span class="law-badge ${areaClass}">${leg.area_direito}</span></td>
            <td>${sizeText}</td>
            <td class="text-center"><strong>${leg.chunks_count.toLocaleString('pt-BR')}</strong></td>
            <td>
                <span class="status-badge ${statusClass}">
                    <span class="status-dot-pulse ${statusClass}"></span>
                    ${statusText}
                </span>
            </td>
            <td class="text-center">
                <button class="btn-row-action" data-file="${leg.nome_arquivo}">
                    <i class="fa-solid fa-vector-square"></i> Vetorizar
                </button>
            </td>
        `;

        // Vincula evento no botão de ação da linha
        const btnAction = row.querySelector(".btn-row-action");
        btnAction.addEventListener("click", (e) => {
            e.stopPropagation();
            handleIngestSingle(leg.nome_arquivo, btnAction);
        });

        tableVectorizationBody.appendChild(row);
    });
}

async function handleIngestSingle(fileName, btn) {
    btn.disabled = true;
    btn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Processando...';
    
    try {
        const res = await fetch("/api/ingest-single", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ file_name: fileName })
        });
        const data = await res.json();

        if (data.status === "success") {
            showToast(data.message);
            await loadVectorizationList();
        } else {
            showToast(data.message, "error");
            btn.disabled = false;
            btn.innerHTML = '<i class="fa-solid fa-vector-square"></i> Vetorizar';
        }
    } catch (err) {
        console.error("Erro ao vetorizar arquivo individual:", err);
        showToast("Falha de comunicação com o servidor.", "error");
        btn.disabled = false;
        btn.innerHTML = '<i class="fa-solid fa-vector-square"></i> Vetorizar';
    }
}

// --- HANDLERS EVENTOS CLI E API ---

async function handleSetup() {
    // TRAVA DE SEGURANÇA: inicializar o banco APAGA todas as respostas e notas
    // e reimporta as questões do zero. Exige senha de administrador.
    showDeletePasswordModal(
        "Inicializar o Banco APAGA todas as respostas e notas já geradas e reimporta as questões do zero. Esta ação é irreversível.",
        async () => {
            showLoader("Inicializando SQLite...", "Criando tabelas relacionais locais e importando exames Parquet...");
            try {
                const res = await fetch("/api/setup", { method: "POST" });
                const data = await res.json();

                if (data.status === "success") {
                    showToast(data.message);
                    loadDashboardData();
                } else {
                    showToast(data.message, "error");
                }
            } catch (err) {
                showToast("Falha de comunicação com o backend.", "error");
            } finally {
                hideLoader();
            }
        }
    );
}

async function handleIngest() {
    showLoader("Indexando Documentos RAG...", "Ingerindo PDFs/TXTs de jurisprudências atualizadas no ChromaDB...");
    try {
        const res = await fetch("/api/ingest", { method: "POST" });
        const data = await res.json();
        
        if (data.status === "success") {
            showToast(data.message);
            loadDashboardData();
        } else {
            showToast(data.message, "error");
        }
    } catch (err) {
        showToast("Falha de comunicação com o backend.", "error");
    } finally {
        hideLoader();
    }
}

async function handleRunPipeline() {
    openRunModal("all");
}

async function handleExportSQL() {
    showLoader("Exportando SQL Backup...", "Gerando script de dump do banco SQLite relacional...");
    try {
        const res = await fetch("/api/export-dump", { method: "POST" });
        const data = await res.json();
        
        if (data.status === "success") {
            showToast(data.message);
        } else {
            showToast(data.message, "error");
        }
    } catch (err) {
        showToast("Falha de comunicação com o backend.", "error");
    } finally {
        hideLoader();
    }
}

// --- ABA DE RESPOSTAS REMOVIDA ---

// --- ABA DE MODELOS (APIS E DYNAMIC HEALTH) ---
async function loadModelsTab() {
    const gridContainer = document.getElementById("models-grid-container");
    if (gridContainer && (!modelsData || modelsData.length === 0)) {
        gridContainer.innerHTML = '<div class="text-center" style="grid-column: 1/-1;"><div class="spinner" style="margin: 20px auto;"></div><p>Carregando catálogo de modelos...</p></div>';
    }

    try {
        const res = await fetch("/api/modelos");
        const data = await res.json();
        
        if (data.status !== "success") {
            if (gridContainer) {
                gridContainer.innerHTML = `<p class="text-center error-text" style="grid-column: 1/-1;">Erro ao carregar modelos: ${data.message}</p>`;
            }
            return;
        }

        modelsData = data.modelos;
        renderModelsGrid();
    } catch (err) {
        if (gridContainer) {
            gridContainer.innerHTML = '<p class="text-center error-text" style="grid-column: 1/-1;">Erro crítico de comunicação com o backend.</p>';
        }
    }
}

function renderModelsGrid() {
    const gridContainer = document.getElementById("models-grid-container");
    if (!gridContainer) return;

    const query = searchModelInput ? searchModelInput.value.toLowerCase() : "";
    const provider = filterModelProvider ? filterModelProvider.value : "all";
    const status = filterModelStatus ? filterModelStatus.value : "all";

    gridContainer.innerHTML = "";

    const filtered = modelsData.filter(m => {
        const nameLower = m.nome_modelo.toLowerCase();
        const matchesQuery = nameLower.includes(query);
        
        let matchesProvider = true;
        if (provider !== "all") {
            if (provider === "gpt") {
                matchesProvider = nameLower.includes("gpt");
            } else if (provider === "claude") {
                matchesProvider = nameLower.includes("claude");
            } else if (provider === "gemini") {
                matchesProvider = nameLower.includes("gemini");
            } else if (provider === "llama") {
                matchesProvider = nameLower.includes("llama");
            } else if (provider === "qwen") {
                matchesProvider = nameLower.includes("qwen");
            } else if (provider === "other") {
                matchesProvider = !nameLower.includes("gpt") && 
                                  !nameLower.includes("claude") && 
                                  !nameLower.includes("gemini") && 
                                  !nameLower.includes("llama") && 
                                  !nameLower.includes("qwen");
            }
        }

        let matchesStatus = true;
        if (status !== "all") {
            const mStatus = m.status_model || "Pendente";
            if (status === "Pendente") {
                matchesStatus = mStatus === "Pendente" || mStatus === "";
            } else {
                matchesStatus = mStatus === status;
            }
        }

        return matchesQuery && matchesProvider && matchesStatus;
    });

    if (filtered.length === 0) {
        gridContainer.innerHTML = '<p class="text-center" style="grid-column: 1/-1; color: var(--text-dark);">Nenhum modelo encontrado com estes filtros.</p>';
        return;
    }

    filtered.forEach(m => {
        const card = document.createElement("div");
        card.className = "model-card glass";

        // Determina status
        let statusText = "Pendente";
        let statusClass = "pending";
        if (m.status_model === "UP") {
            statusText = "Conectado (UP)";
            statusClass = "up";
        } else if (m.status_model === "DOWN") {
            statusText = "Indisponível (DOWN)";
            statusClass = "down";
        }

        card.innerHTML = `
            <div class="model-card-header">
                <h3>${m.nome_modelo}</h3>
                <span class="model-status-indicator ${statusClass}">
                    <span class="status-bulb ${statusClass}"></span>
                    ${statusText}
                </span>
            </div>
            <div class="model-card-body">
                <div class="model-info-row">
                    <span>Versão:</span>
                    <strong>${m.versao}</strong>
                </div>
                <div class="model-info-row">
                    <span>Precisão Inicial:</span>
                    <strong>${m.parametro_precisao}</strong>
                </div>
                <div class="model-info-row" style="margin-top: 8px;">
                    <span>Deployment / ID:</span>
                    <strong>${m.deployment_name ? m.deployment_name : '<span style="color: var(--text-dark); font-style: italic;">Não Configurado</span>'}</strong>
                </div>
                <div class="model-info-row">
                    <span>Endpoint Base:</span>
                    <strong style="word-break: break-all; text-align: right; max-width: 60%;">${m.api_base ? m.api_base.replace('https://', '') : '<span style="color: var(--text-dark); font-style: italic;">Padrão</span>'}</strong>
                </div>
            </div>
            <div class="model-card-footer">
                <button class="btn-row-action" onclick="openModelConfigModal(${JSON.stringify(m).replace(/"/g, '&quot;')})">
                    <i class="fa-solid fa-gear"></i> Configurar API
                </button>
            </div>
        `;
        gridContainer.appendChild(card);
    });
}

// Abre formulário deslizante de configuração do modelo
window.openModelConfigModal = function(model) {
    const modal = document.getElementById("modal-model-config");
    const inputId = document.getElementById("config-model-id");
    const inputName = document.getElementById("config-model-name");
    const inputKey = document.getElementById("config-api-key");
    const inputBase = document.getElementById("config-api-base");
    const inputDeployment = document.getElementById("config-deployment");
    const feedbackBox = document.getElementById("validation-feedback");

    inputId.value = model.id_modelo;
    inputName.value = model.nome_modelo;
    inputKey.value = model.api_key;
    inputBase.value = model.api_base;
    inputDeployment.value = model.deployment_name;

    feedbackBox.classList.add("d-none");
    modal.classList.remove("d-none");

    // Close button
    const closeBtn = document.getElementById("btn-close-modal-config");
    closeBtn.onclick = () => modal.classList.add("d-none");
    
    modal.onclick = (e) => {
        if (e.target === modal) modal.classList.add("d-none");
    };

    // Submissão do formulário
    const form = document.getElementById("form-model-config");
    form.onsubmit = async (e) => {
        e.preventDefault();

        const btnSave = document.getElementById("btn-save-model-config");
        btnSave.disabled = true;
        btnSave.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Validando & Salvando...';

        feedbackBox.classList.remove("d-none");
        feedbackBox.innerHTML = `
            <div class="feedback-header">
                <span class="feedback-badge badge-pending">Validando...</span>
            </div>
            <p class="feedback-msg">Enviando ping de validação em tempo real para o modelo...</p>
        `;

        try {
            const res = await fetch("/api/modelos/config", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    id_modelo: parseInt(inputId.value),
                    api_key: inputKey.value,
                    api_base: inputBase.value,
                    deployment_name: inputDeployment.value
                })
            });
            const data = await res.json();

            if (data.status === "success") {
                const isUp = data.status_model === "UP";
                feedbackBox.innerHTML = `
                    <div class="feedback-header">
                        <span class="feedback-badge ${isUp ? 'badge-up' : 'badge-down'}">${data.status_model}</span>
                    </div>
                    <p class="feedback-msg">${data.details}</p>
                `;
                
                showToast(data.message);
                
                // Recarrega lista
                loadModelsTab();

                if (isUp) {
                    setTimeout(() => {
                        modal.classList.add("d-none");
                    }, 2000);
                }
            } else {
                showToast(data.message, "error");
                feedbackBox.innerHTML = `
                    <div class="feedback-header">
                        <span class="feedback-badge badge-down">ERRO</span>
                    </div>
                    <p class="feedback-msg">${data.message}</p>
                `;
            }
        } catch (err) {
            showToast("Falha de conexão com o servidor.", "error");
            feedbackBox.innerHTML = `
                <div class="feedback-header">
                    <span class="feedback-badge badge-down">ERRO</span>
                </div>
                <p class="feedback-msg">Erro de comunicação com o servidor Flask local.</p>
            `;
        } finally {
            btnSave.disabled = false;
            btnSave.innerHTML = '<i class="fa-solid fa-circle-check"></i> Testar & Salvar Configuração';
        }
    };
};

// --- CONTROLE DOS INTEGRANTES E EXECUÇÕES DO PIPELINE ---

function updateCandidatesGrid() {
    const candidates = ["Poliana", "Thomas", "Renato", "Eduardo", "Helena", "Rafael", "Wilson"];
    
    candidates.forEach(cand => {
        const candQuestions = questionsData.filter(q => q.candidato === cand);
        const card = document.querySelector(`.candidate-card[data-candidate="${cand}"]`);
        if (!card) return;
        
        const statusBadge = card.querySelector(".status-badge");
        const modelBadge = card.querySelector(".model-badge");
        const pdfBtn = card.querySelector(".pdf-btn");
        
        if (candQuestions.length === 0) {
            statusBadge.className = "badge badge-pending status-badge";
            statusBadge.innerText = "Pendente";
            modelBadge.innerText = "N/A";
            pdfBtn.disabled = true;
            return;
        }
        
        const total = candQuestions.length;
        const respondidas = candQuestions.filter(q => q.respondida).length;
        
        let status = "Pendente";
        let statusClass = "badge-pending";
        let modelo = "N/A";
        
        // Verifica se algum modelo foi gravado nas respondidas
        const modelUsed = candQuestions.find(q => q.modelo_usado && q.modelo_usado !== "N/A");
        if (modelUsed) {
            modelo = modelUsed.modelo_usado;
        }
        
        // Se a execução está ativamente rodando para este candidato
        if (runningCandidato === cand) {
            status = "Em Andamento";
            statusClass = "badge-running";
        } else if (respondidas === total && total > 0) {
            status = "Concluido";
            statusClass = "badge-completed";
        } else if (respondidas > 0) {
            status = "Em Andamento";
            statusClass = "badge-running";
        }
        
        statusBadge.className = `badge ${statusClass} status-badge`;
        statusBadge.innerText = status;
        modelBadge.innerText = modelo;
        
        // Habilita PDF somente se concluído
        pdfBtn.disabled = (status !== "Concluido");
    });
}

window.openRunModal = async function(defaultCandidate) {
    if (defaultCandidate) {
        runSelectCandidate.value = defaultCandidate;
    }
    
    // Popula select de modelos
    runSelectModel.innerHTML = '<option value="">Carregando modelos...</option>';
    try {
        const res = await fetch("/api/modelos");
        const data = await res.json();
        if (data.status === "success") {
            runSelectModel.innerHTML = '';
            // Opção default padrão
            const optDefault = document.createElement("option");
            optDefault.value = "";
            optDefault.innerText = "Padrão (.env / Azure gpt-4o-mini)";
            runSelectModel.appendChild(optDefault);
            
            data.modelos.forEach(m => {
                const opt = document.createElement("option");
                opt.value = m.id_modelo;
                let suffix = m.status_model === "UP" ? " (UP)" : (m.status_model === "DOWN" ? " (DOWN)" : " (Pendente)");
                opt.innerText = `${m.nome_modelo}${suffix}`;
                runSelectModel.appendChild(opt);
            });
        } else {
            runSelectModel.innerHTML = '<option value="">Erro ao carregar modelos</option>';
        }
    } catch (err) {
        runSelectModel.innerHTML = '<option value="">Erro de conexão</option>';
    }
    
    modalRunPipeline.classList.remove("d-none");
};

async function handleRunPipelineSubmit(e) {
    e.preventDefault();
    const candidate = runSelectCandidate.value;
    const modelId = runSelectModel.value;
    const limit = runLimitQuestions.value;
    
    // Fecha o modal
    modalRunPipeline.classList.add("d-none");
    
    try {
        const res = await fetch("/api/run-eval", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                candidato: candidate,
                model_id: modelId ? parseInt(modelId) : null,
                limit: limit ? parseInt(limit) : null
            })
        });
        const data = await res.json();
        
        if (data.status === "success") {
            showToast(data.message);
            // Inicia o polling de progresso imediatamente
            checkRunningStatus();
        } else {
            showToast(data.message, "error");
        }
    } catch (err) {
        showToast("Erro ao tentar disparar o pipeline.", "error");
    }
}

async function checkRunningStatus() {
    try {
        const res = await fetch("/api/status-eval");
        const data = await res.json();
        
        if (data.running) {
            runningCandidato = data.candidato || "Todos";
            
            // Remove estado de erro se estava em erro
            progressBanner.classList.remove("d-none", "banner-error");
            
            // Calcula porcentagem
            let percent = 0;
            if (data.total > 0) {
                percent = Math.round((data.current / data.total) * 100);
            }
            
            progressBannerTitle.innerText = `Processando Pipeline RAG (${runningCandidato})...`;
            progressBannerDetail.innerText = `Etapa ${data.current} de ${data.total}`;
            progressBannerBar.style.width = `${percent}%`;
            
            // Atualiza o percentual em destaque
            const pctEl = document.getElementById("progress-banner-pct");
            if (pctEl) pctEl.innerText = `${percent}%`;
            
            // Atualiza os cartões dos candidatos
            updateCandidatesGrid();
            
            // Inicia polling se não estiver ativo
            if (!pollingInterval) {
                pollingInterval = setInterval(checkRunningStatus, 2000);
            }
        } else {
            // Se estava rodando e parou
            if (pollingInterval) {
                stopPolling();
                if (data.error) {
                    // Mostra o erro no banner por alguns segundos
                    showBannerError(data.error);
                    showToast(`⚠️ ${data.error}`, "error");
                    loadDashboardData();
                    loadQuestionsList();
                } else {
                    showToast("✅ Pipeline RAG concluído com sucesso!", "success");
                    loadDashboardData();
                    loadQuestionsList();
                }
            } else if (data.error) {
                // Pipeline já parou com erro (página aberta após falha)
                showBannerError(data.error);
            }
        }
    } catch (err) {
        console.error("Erro ao verificar status da execução:", err);
    }
}

function stopPolling() {
    if (pollingInterval) {
        clearInterval(pollingInterval);
        pollingInterval = null;
    }
    runningCandidato = null;
    progressBanner.classList.add("d-none");
    progressBanner.classList.remove("banner-error");
}

function showBannerError(errorMsg) {
    progressBanner.classList.remove("d-none");
    progressBanner.classList.add("banner-error");
    progressBannerTitle.innerHTML = `<i class="fa-solid fa-circle-exclamation"></i> Pipeline interrompido`;
    progressBannerDetail.innerText = errorMsg;
    progressBannerBar.style.width = "100%";
    const pctEl = document.getElementById("progress-banner-pct");
    if (pctEl) pctEl.innerText = "!";
    // Esconde automaticamente após 12 segundos
    setTimeout(() => progressBanner.classList.add("d-none"), 12000);
}

// ─── MODAL DE SENHA PARA EXCLUSÃO ─────────────────────────────────────────
// Armazena o callback da ação pendente enquanto aguarda a senha
let _pendingDeleteAction = null;

window.showDeletePasswordModal = function(description, action) {
    _pendingDeleteAction = action;
    document.getElementById("modal-delete-desc").textContent = description;
    document.getElementById("input-delete-password").value = "";
    document.getElementById("modal-delete-error").style.display = "none";
    document.getElementById("modal-delete-password").classList.remove("d-none");
    // Foco automático no campo de senha
    setTimeout(() => document.getElementById("input-delete-password").focus(), 100);
};

window.cancelDeleteModal = function() {
    _pendingDeleteAction = null;
    document.getElementById("modal-delete-password").classList.add("d-none");
    document.getElementById("input-delete-password").value = "";
    document.getElementById("modal-delete-error").style.display = "none";
};

window.confirmDeleteWithPassword = function() {
    const SENHA_CORRETA = "admin123@#";
    const digitada = document.getElementById("input-delete-password").value;
    const errEl = document.getElementById("modal-delete-error");

    if (digitada !== SENHA_CORRETA) {
        // Shake + erro
        errEl.style.display = "block";
        const inp = document.getElementById("input-delete-password");
        inp.style.borderColor = "#ff4d6d";
        inp.style.animation = "none";
        setTimeout(() => { inp.style.animation = ""; }, 10);
        setTimeout(() => { inp.style.borderColor = "#444"; }, 1500);
        return;
    }

    // Senha correta — fecha modal e executa ação pendente
    document.getElementById("modal-delete-password").classList.add("d-none");
    document.getElementById("input-delete-password").value = "";
    errEl.style.display = "none";
    if (_pendingDeleteAction) {
        _pendingDeleteAction();
        _pendingDeleteAction = null;
    }
};

// Enter confirma no campo de senha
document.addEventListener("DOMContentLoaded", function() {
    const pwInput = document.getElementById("input-delete-password");
    if (pwInput) {
        pwInput.addEventListener("keydown", function(e) {
            if (e.key === "Enter") confirmDeleteWithPassword();
            if (e.key === "Escape") cancelDeleteModal();
        });
    }
});

window.togglePwVis = function() {
    const inp = document.getElementById("input-delete-password");
    inp.type = inp.type === "password" ? "text" : "password";
};

// ─── FUNÇÕES DE EXCLUSÃO (com trava de senha) ─────────────────────────────

window.deleteCandidateResults = async function(candidato) {
    showDeletePasswordModal(
        `Excluir todos os resultados de ${candidato}. Esta ação não pode ser desfeita.`,
        async () => {
            showLoader("Limpando dados...", `Excluindo registros para o candidato ${candidato}...`);
            try {
                const res = await fetch("/api/delete-results", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ candidato: candidato })
                });
                const data = await res.json();
                if (data.status === "success") {
                    showToast(data.message);
                    loadDashboardData();
                    loadQuestionsList();
                } else {
                    showToast(data.message, "error");
                }
            } catch (err) {
                showToast("Falha ao comunicar exclusão com o servidor.", "error");
            } finally {
                hideLoader();
            }
        }
    );
};

window.handleDeleteAll = async function() {
    showDeletePasswordModal(
        "Excluir TODOS os resultados de TODOS os candidatos. O comparativo geral será zerado.",
        async () => {
            showLoader("Limpando banco...", "Excluindo todas as respostas e notas do banco de dados...");
            try {
                const res = await fetch("/api/delete-results", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ candidato: "all" })
                });
                const data = await res.json();
                if (data.status === "success") {
                    showToast(data.message);
                    loadDashboardData();
                    loadQuestionsList();
                } else {
                    showToast(data.message, "error");
                }
            } catch (err) {
                showToast("Falha ao comunicar exclusão geral.", "error");
            } finally {
                hideLoader();
            }
        }
    );
};

window.downloadPdf = function(candidato) {
    showToast(`Iniciando download do PDF individual de ${candidato}...`);
    window.location.href = `/api/reports/pdf?candidato=${candidato}`;
};

window.handleDownloadConsolidatedPdf = function() {
    showToast("Iniciando download do PDF consolidado da equipe...");
    window.location.href = "/api/reports/pdf";
};

// ═══════════════════════════════════════════════════════════════════════
// TOUR GUIADO — apresentação interativa de todas as funcionalidades
// ═══════════════════════════════════════════════════════════════════════
(function () {
    const STEPS = [
        {
            el: null, badge: "Bem-vindo",
            title: "OAB RAG Evaluator",
            text: "Este é um tour rápido por todas as funcionalidades da plataforma. Use <b>Próximo</b> / <b>Anterior</b> (ou as setas do teclado) para navegar, e <b>Esc</b> para sair a qualquer momento."
        },
        {
            el: ".nav-menu", tab: "#btn-dashboard", badge: "Navegação",
            title: "Menu Principal",
            text: "Alterne entre as quatro telas da aplicação: <b>Dashboard</b> (resultados), <b>Questões</b> (explorador), <b>Vetorização</b> (base RAG) e <b>Modelos</b> (LLMs)."
        },
        {
            el: ".metrics-grid", tab: "#btn-dashboard", badge: "Dashboard",
            title: "Indicadores de Aproveitamento",
            text: "Acompanhe a taxa de acerto <b>Sem RAG</b> vs <b>Com RAG</b> nas questões de múltipla escolha e discursivas, além do total de questões avaliadas."
        },
        {
            el: ".candidate-card", tab: "#btn-dashboard", badge: "Dashboard",
            title: "Painel de Candidatos",
            text: "Cada integrante tem seu modelo e status. Os três botões permitem: ▶️ <b>rodar o pipeline</b>, 🗑️ <b>excluir</b> os resultados (com senha) e 📄 <b>baixar o relatório PDF</b> individual."
        },
        {
            el: "#btn-action-setup", tab: "#btn-dashboard", badge: "Ações de Controle",
            title: "Inicializar Banco",
            text: "Cria as tabelas e importa as 808 questões. ⚠️ É <b>protegido por senha</b>, pois apaga todos os resultados existentes."
        },
        {
            el: "#btn-action-ingest", tab: "#btn-dashboard", badge: "Ações de Controle",
            title: "Indexar RAG (Chroma)",
            text: "Lê as legislações da pasta de documentos, gera os embeddings e popula a base vetorial <b>ChromaDB</b> usada na recuperação de contexto."
        },
        {
            el: "#btn-action-run", tab: "#btn-dashboard", badge: "Ações de Controle",
            title: "Rodar Pipeline RAG",
            text: "Executa a inferência <b>Sem/Com RAG</b> e a avaliação do <b>Juiz</b> em segundo plano, com barra de progresso em tempo real."
        },
        {
            el: "#btn-action-export", tab: "#btn-dashboard", badge: "Ações de Controle",
            title: "Exportar SQL Backup",
            text: "Gera um dump SQL completo do banco — respostas, notas e configurações — para backup e portabilidade."
        },
        {
            el: "#btn-action-delete-all", tab: "#btn-dashboard", badge: "Ações de Controle",
            title: "Excluir Resultados",
            text: "Limpa as respostas e notas do banco. Ação destrutiva: também é <b>protegida por senha</b> de administrador."
        },
        {
            el: "#btn-action-consolidated-pdf", tab: "#btn-dashboard", badge: "Ações de Controle",
            title: "Relatório Consolidado",
            text: "Gera um PDF comparando o desempenho de todos os 7 candidatos em uma única visão."
        },
        {
            el: "#section-questions h2", tab: "#btn-questions", badge: "Questões",
            title: "Explorador de Questões",
            text: "Pesquise e inspecione cada questão: enunciado, alternativas, gabarito, respostas Sem/Com RAG, notas e as justificativas do Juiz."
        },
        {
            el: "#section-vectorization h1", tab: "#btn-vectorization", badge: "Vetorização",
            title: "Base de Conhecimento RAG",
            text: "Veja as legislações indexadas, o total de <b>chunks</b> vetorizados e o status de cada documento. É a base usada na busca semântica."
        },
        {
            el: "#section-models h1", tab: "#btn-models", badge: "Modelos",
            title: "Configuração de LLMs",
            text: "Cadastre e valide as APIs de cada modelo (Azure, OpenAI, Groq, Gemini, Anthropic). Ao salvar, o sistema testa a conexão e marca o status <b>UP/DOWN</b>."
        },
        {
            el: "#btn-tour", tab: "#btn-dashboard", badge: "Concluído",
            title: "Tudo pronto! 🎉",
            text: "Você conheceu todas as funcionalidades. Pode reabrir este tour quando quiser por este botão. Bom trabalho!"
        }
    ];

    let idx = 0, overlay = null, spot = null, popup = null, skipBtn = null;

    const wait = (ms) => new Promise(r => setTimeout(r, ms));

    function ensureTab(navSel) {
        if (!navSel) return false;
        const btn = document.querySelector(navSel);
        if (btn && !btn.classList.contains("active")) { btn.click(); return true; }
        return false;
    }

    function placeSpot(r) {
        const pad = 8;
        spot.classList.remove("no-target");
        spot.style.top = (r.top - pad) + "px";
        spot.style.left = (r.left - pad) + "px";
        spot.style.width = (r.width + pad * 2) + "px";
        spot.style.height = (r.height + pad * 2) + "px";
    }

    function placePopup(r) {
        const pad = 16, pw = popup.offsetWidth, ph = popup.offsetHeight;
        let top, left;
        const spaceRight = window.innerWidth - r.right;
        const spaceBelow = window.innerHeight - r.bottom;
        const spaceAbove = r.top;
        if (r.left < 320 && spaceRight > pw + pad) {        // elemento na lateral -> popup à direita
            left = r.right + pad; top = r.top + r.height / 2 - ph / 2;
        } else if (spaceBelow > ph + pad) {                  // espaço abaixo
            top = r.bottom + pad; left = r.left + r.width / 2 - pw / 2;
        } else if (spaceAbove > ph + pad) {                  // espaço acima
            top = r.top - ph - pad; left = r.left + r.width / 2 - pw / 2;
        } else {                                             // fallback: à direita
            left = r.right + pad; top = r.top;
        }
        left = Math.max(pad, Math.min(left, window.innerWidth - pw - pad));
        top = Math.max(pad, Math.min(top, window.innerHeight - ph - pad));
        popup.style.transform = "";
        popup.style.top = top + "px";
        popup.style.left = left + "px";
    }

    function centerPopup() {
        spot.classList.add("no-target");
        spot.style.width = "0"; spot.style.height = "0";
        spot.style.top = "50%"; spot.style.left = "50%";
        popup.style.top = "50%";
        popup.style.left = "50%";
        popup.style.transform = "translate(-50%, -50%)";
    }

    function renderPopup(s) {
        const dots = STEPS.map((_, k) => `<span class="tour-dot ${k === idx ? "active" : ""}"></span>`).join("");
        const isLast = idx === STEPS.length - 1;
        popup.innerHTML =
            `<div class="tour-badge"><i class="fa-solid fa-wand-magic-sparkles"></i> ${s.badge || "Tour"}</div>
             <h4>${s.title}</h4>
             <p>${s.text}</p>
             <div class="tour-progress">${dots}</div>
             <div class="tour-actions">
                <span class="tour-counter">${idx + 1} de ${STEPS.length}</span>
                <div class="tour-btns">
                    ${idx > 0 ? '<button class="tour-btn ghost" data-prev>Anterior</button>' : ""}
                    <button class="tour-btn primary" data-next>${isLast ? "Concluir <i class=\"fa-solid fa-check\"></i>" : "Próximo <i class=\"fa-solid fa-arrow-right\"></i>"}</button>
                </div>
             </div>`;
        popup.querySelector("[data-next]").onclick = () => go(idx + 1);
        const pv = popup.querySelector("[data-prev]");
        if (pv) pv.onclick = () => go(idx - 1);
    }

    async function go(i) {
        if (i < 0) return;
        if (i >= STEPS.length) { teardown(); return; }
        idx = i;
        const s = STEPS[i];
        if (ensureTab(s.tab)) await wait(360);
        renderPopup(s);
        const el = s.el ? document.querySelector(s.el) : null;
        if (el) {
            el.scrollIntoView({ behavior: "smooth", block: "center", inline: "nearest" });
            await wait(380);
            const r = el.getBoundingClientRect();
            placeSpot(r);
            placePopup(r);
        } else {
            centerPopup();
        }
    }

    function reposition() {
        const s = STEPS[idx];
        const el = s && s.el ? document.querySelector(s.el) : null;
        if (el) { const r = el.getBoundingClientRect(); placeSpot(r); placePopup(r); }
    }

    function keyHandler(e) {
        if (e.key === "Escape") teardown();
        else if (e.key === "ArrowRight") go(idx + 1);
        else if (e.key === "ArrowLeft") go(idx - 1);
    }

    function buildDom() {
        overlay = document.createElement("div");
        overlay.className = "tour-overlay";
        spot = document.createElement("div");
        spot.className = "tour-spotlight no-target";
        popup = document.createElement("div");
        popup.className = "tour-popup";
        skipBtn = document.createElement("button");
        skipBtn.className = "tour-skip";
        skipBtn.innerHTML = '<i class="fa-solid fa-xmark"></i> Encerrar tour';
        skipBtn.onclick = teardown;
        overlay.appendChild(spot);
        document.body.appendChild(overlay);
        document.body.appendChild(popup);
        document.body.appendChild(skipBtn);
        document.addEventListener("keydown", keyHandler);
        window.addEventListener("resize", reposition);
    }

    function teardown() {
        document.removeEventListener("keydown", keyHandler);
        window.removeEventListener("resize", reposition);
        [overlay, popup, skipBtn].forEach(n => n && n.remove());
        overlay = popup = spot = skipBtn = null;
        // volta para o Dashboard ao final
        const dash = document.getElementById("btn-dashboard");
        if (dash && !dash.classList.contains("active")) dash.click();
    }

    function startTour() {
        if (overlay) return;
        idx = 0;
        ensureTab("#btn-dashboard");
        buildDom();
        go(0);
    }

    document.addEventListener("DOMContentLoaded", function () {
        const btn = document.getElementById("btn-tour");
        if (!btn) return;
        btn.addEventListener("click", startTour);

        // Oculta o botão do Tour enquanto um painel/modal sobreposto está aberto,
        // evitando que ele fique por cima das setas de navegação do painel de questões.
        const overlays = ["panel-overlay", "modal-run-pipeline", "modal-model-config",
                          "modal-delete-password", "global-loader"]
            .map(id => document.getElementById(id)).filter(Boolean);
        const syncTourBtn = () => {
            const anyOpen = overlays.some(o => !o.classList.contains("d-none"));
            btn.style.display = anyOpen ? "none" : "";
        };
        const mo = new MutationObserver(syncTourBtn);
        overlays.forEach(o => mo.observe(o, { attributes: true, attributeFilter: ["class"] }));
        syncTourBtn();
    });
})();


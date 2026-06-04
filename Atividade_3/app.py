import os
import sqlite3
import json
import threading
import secrets
from functools import wraps
from flask import Flask, render_template, jsonify, request, send_from_directory, redirect, url_for, session
from database import init_database, import_renato_subset, export_database_dump, DB_PATH, SQL_DUMP_PATH, get_connection, sync_legislacoes_metadata
from rag_engine import ingest_documents, DOCS_DIR, ingest_single_document
from pipeline import call_azure_openai_chat, execute_inference_loop, execute_judge_evaluation
from analytics import load_results, run_statistical_analysis, PLOT_PATH

# Estado global da execução assíncrona do pipeline
EVAL_STATUS = {
    "running": False,
    "current": 0,
    "total": 0,
    "candidato": None,
    "model_id": None,
    "error": None
}

app = Flask(__name__, template_folder="templates", static_folder="static")
# Chave de assinatura de sessão: SEMPRE via ambiente. Sem fallback fixo no código
# (uma chave pública permitiria forjar cookies de sessão). Se não houver variável
# de ambiente, gera uma aleatória por processo — segura, porém invalida as sessões
# a cada reinício, sinalizando que FLASK_SECRET_KEY precisa ser definida no .env.
app.secret_key = os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(32)

@app.after_request
def add_header(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

# Credenciais do Administrador — definidas EXCLUSIVAMENTE por variável de ambiente.
# Nunca embuta a senha no código: este arquivo é versionado em repositório público.
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD")
if not ADMIN_PASSWORD:
    # Sem senha no ambiente: gera uma aleatória nesta sessão (impede login com
    # senha padrão pública). Defina ADMIN_PASSWORD no .env do servidor para ter
    # uma senha fixa e conhecida apenas por você.
    ADMIN_PASSWORD = secrets.token_urlsafe(24)
    print("[Auth] AVISO: ADMIN_PASSWORD nao definido no ambiente. "
          "Senha temporaria valida apenas ate o proximo reinicio:", ADMIN_PASSWORD)

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("logged_in"):
            if request.path.startswith("/api/"):
                return jsonify({"status": "error", "message": "Autenticação requerida."}), 401
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function

@app.route("/login", methods=["GET", "POST"])
def login():
    """Rota para autenticação de administrador."""
    if session.get("logged_in"):
        return redirect(url_for("index"))

    if request.method == "POST":
        if request.is_json:
            data = request.get_json() or {}
            username = data.get("username")
            password = data.get("password")
        else:
            username = request.form.get("username")
            password = request.form.get("password")

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["logged_in"] = True
            if request.is_json:
                return jsonify({"status": "success", "message": "Login efetuado com sucesso!"})
            return redirect(url_for("index"))
        else:
            error_msg = "Usuário ou senha incorretos."
            if request.is_json:
                return jsonify({"status": "error", "message": error_msg}), 401
            return render_template("login.html", error=error_msg)

    return render_template("login.html")

@app.route("/logout")
def logout():
    """Rota para encerrar a sessão do usuário."""
    session.pop("logged_in", None)
    return redirect(url_for("login"))

@app.route("/")
@login_required
def index():
    """Serve a interface web principal do dashboard."""
    return render_template("index.html")

@app.route("/static/images/comparativo_rag.png")
@login_required
def get_plot_image():
    """Serve o gráfico comparativo gerado pelo matplotlib."""
    docs_dir = os.path.join(os.path.dirname(__file__), "docs")
    return send_from_directory(docs_dir, "comparativo_rag.png")

@app.route("/api/questions", methods=["GET"])
@login_required
def get_questions():
    """Retorna todas as questões registradas no SQLite com seus respectivos status."""
    if not os.path.exists(DB_PATH):
        return jsonify({"status": "no_database", "questions": []})

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT q.question_id, q.category, q.tipo, q.statement, q.turns_json, q.choices_json, q.answer_key,
           r.resposta_sem_rag, r.resposta_com_rag, r.nota_sem_rag, r.nota_com_rag,
           r.justificativa_sem_rag, r.justificativa_com_rag, q.candidato, r.modelo_usado, r.status_execucao
    FROM questoes q
    LEFT JOIN respostas_comparativo r ON q.question_id = r.question_id
    """)
    rows = cursor.fetchall()
    conn.close()

    questions = []
    for r in rows:
        q_id, cat, tipo, stmt, turns_json, choices_json, ans_key, resp_sem, resp_com, nota_sem, nota_com, just_sem, just_com, candidato, modelo_usado, status_execucao = r
        
        # Reconstrói turns e choices
        turns = json.loads(turns_json) if turns_json else []
        choices = json.loads(choices_json) if choices_json else {}

        questions.append({
            "question_id": q_id,
            "category": cat,
            "tipo": tipo,
            "statement": stmt,
            "turns": turns,
            "choices": choices,
            "answer_key": ans_key,
            "respondida": resp_sem is not None and resp_sem != "",
            "resposta_sem_rag": resp_sem,
            "resposta_com_rag": resp_com,
            "nota_sem_rag": nota_sem,
            "nota_com_rag": nota_com,
            "justificativa_sem_rag": just_sem,
            "justificativa_com_rag": just_com,
            "candidato": candidato,
            "modelo_usado": modelo_usado or "N/A",
            "status_execucao": status_execucao or "Pendente"
        })

    return jsonify({"status": "success", "questions": questions})

@app.route("/api/setup", methods=["POST"])
@login_required
def run_setup():
    """API para disparar a inicialização do banco SQLite e importação de Parquets."""
    try:
        init_database()
        import_renato_subset()
        return jsonify({"status": "success", "message": "Banco de dados e subset do Renato inicializados com sucesso!"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/legislacoes", methods=["GET"])
@login_required
def get_legislacoes():
    """Retorna o status e metadados de vetorização de todas as legislações."""
    try:
        # Sincroniza metadados com base nos arquivos reais e ChromaDB
        sync_legislacoes_metadata()
        
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT nome_arquivo, area_direito, tamanho_arquivo, chunks_count, status_vetorizado FROM legislacoes ORDER BY area_direito, nome_arquivo")
        rows = cursor.fetchall()
        conn.close()
        
        legislacoes = []
        for r in rows:
            nome, area, tamanho, chunks, status = r
            legislacoes.append({
                "nome_arquivo": nome,
                "area_direito": area,
                "tamanho_arquivo": tamanho,
                "chunks_count": chunks,
                "status_vetorizado": status
            })
            
        return jsonify({"status": "success", "legislacoes": legislacoes})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/ingest-single", methods=["POST"])
@login_required
def run_ingest_single():
    """API para indexar uma única legislação específica no ChromaDB local."""
    try:
        data = request.get_json() or {}
        file_name = data.get("file_name")
        if not file_name:
            return jsonify({"status": "error", "message": "Parâmetro file_name é obrigatório."}), 400

        chunks_count = ingest_single_document(file_name)
        return jsonify({
            "status": "success", 
            "message": f"Indexação vetorial de '{file_name}' finalizada com sucesso! Gerados {chunks_count} chunks.",
            "chunks_count": chunks_count
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/ingest", methods=["POST"])
@login_required
def run_ingest():
    """API para indexar toda a curadoria de PDFs no ChromaDB local."""
    try:
        # Garante que a pasta documentos existe
        if not os.path.exists(DOCS_DIR):
            os.makedirs(DOCS_DIR)

        ingest_documents()
        
        # Garante a sincronização dos metadados após ingestão geral
        sync_legislacoes_metadata()
        
        return jsonify({"status": "success", "message": "Indexação vetorial de todos os documentos finalizada localmente!"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

def update_progress(current, total):
    """Callback para atualizar o progresso em tempo real da thread de execução."""
    global EVAL_STATUS
    EVAL_STATUS["current"] = current
    EVAL_STATUS["total"] = total

def run_pipeline_thread(candidato, model_id, limit):
    """Execução paralela em segundo plano do pipeline completo."""
    global EVAL_STATUS
    try:
        execute_inference_loop(
            candidato=candidato, 
            model_id=model_id, 
            limit_questions=limit, 
            progress_callback=update_progress
        )
        execute_judge_evaluation(
            candidato=candidato, 
            limit_questions=limit, 
            progress_callback=update_progress
        )
        # Recalcula as estatísticas estatísticas pós-execução
        run_statistical_analysis()
        EVAL_STATUS["running"] = False
        EVAL_STATUS["error"] = None
    except Exception as e:
        import traceback
        traceback.print_exc()
        EVAL_STATUS["running"] = False

        # Mensagem de erro amigável
        err_str = str(e)
        if "rate_limit" in err_str.lower() or "429" in err_str.lower():
            # Tenta extrair tempo de espera
            import re
            match = re.search(r'try again in (\d+)m(\d+(?:\.\d+)?)?s', err_str)
            if match:
                mins = int(match.group(1))
                EVAL_STATUS["error"] = f"⏱️ Limite de tokens da API atingido. Aguarde ~{mins} min e tente novamente."
            else:
                EVAL_STATUS["error"] = "⏱️ Limite de tokens da API atingido. Aguarde alguns minutos e tente novamente."
        else:
            EVAL_STATUS["error"] = f"Erro: {err_str[:120]}"

        # Reseta o status "Em Andamento" no banco para não deixar registros travados
        try:
            from database import get_connection
            conn = get_connection()
            conn.execute("""
                UPDATE respostas_comparativo
                SET status_execucao = 'Aguardando'
                WHERE status_execucao = 'Em Andamento'
                  AND (resposta_sem_rag IS NULL OR resposta_sem_rag = '')
            """)
            conn.commit()
            conn.close()
        except Exception as db_err:
            print(f"[Pipeline] Aviso: Não foi possível resetar status no banco: {db_err}")

@app.route("/api/run-eval", methods=["POST"])
@login_required
def run_eval():
    """API para disparar o pipeline de inferência Sem/Com RAG + Juiz de forma assíncrona."""
    global EVAL_STATUS
    if EVAL_STATUS["running"]:
        return jsonify({"status": "error", "message": "Já existe uma execução do pipeline em andamento."}), 400

    try:
        data = request.get_json() or {}
        candidato = data.get("candidato")
        model_id = data.get("model_id")
        limit = data.get("limit")

        if candidato == "all" or candidato == "":
            candidato = None

        if limit:
            limit = int(limit)

        # Reseta o progresso global
        EVAL_STATUS["running"] = True
        EVAL_STATUS["current"] = 0
        EVAL_STATUS["total"] = 0
        EVAL_STATUS["candidato"] = candidato
        EVAL_STATUS["model_id"] = model_id
        EVAL_STATUS["error"] = None

        # Dispara thread
        t = threading.Thread(target=run_pipeline_thread, args=(candidato, model_id, limit))
        t.daemon = True
        t.start()

        return jsonify({
            "status": "success",
            "message": "Pipeline RAG iniciado com sucesso em segundo plano!"
        })
    except Exception as e:
        EVAL_STATUS["running"] = False
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/status-eval", methods=["GET"])
@login_required
def status_eval():
    """Retorna o status atual de progresso do pipeline em execução."""
    global EVAL_STATUS
    return jsonify(EVAL_STATUS)

@app.route("/api/delete-results", methods=["POST"])
@login_required
def delete_results():
    """API para limpar/excluir todas as respostas e notas do banco de dados (resets)."""
    try:
        data = request.get_json() or {}
        candidato = data.get("candidato")
        if candidato == "all" or candidato == "":
            candidato = None

        from database import reset_results
        reset_results(candidato=candidato)

        # Recalcula estatísticas com base nos dados vazios/atualizados
        run_statistical_analysis()

        return jsonify({
            "status": "success",
            "message": f"Resultados excluídos com sucesso para: {candidato if candidato else 'Todos'}."
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/reports/pdf", methods=["GET"])
@login_required
def get_pdf_report():
    """Gera dinamicamente e faz o download de relatórios em PDF individuais ou consolidados."""
    try:
        candidato = request.args.get("candidato")
        from report_builder import build_individual_report, build_consolidated_report

        temp_dir = os.path.join(os.path.dirname(__file__), "docs")
        if not os.path.exists(temp_dir):
            os.makedirs(temp_dir)

        if candidato and candidato != "all" and candidato != "":
            filename = f"Relatorio_Individual_{candidato}.pdf"
            output_path = os.path.join(temp_dir, filename)
            build_individual_report(candidato, DB_PATH, output_path)
        else:
            filename = "Relatorio_Consolidado_Equipe.pdf"
            output_path = os.path.join(temp_dir, filename)
            build_consolidated_report(DB_PATH, output_path)

        return send_from_directory(temp_dir, filename, as_attachment=True)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route("/api/stats", methods=["GET"])
@login_required
def get_stats():
    """Computa estatísticas resumidas de acertos e retorna dados prontos para o frontend."""
    if not os.path.exists(DB_PATH):
        return jsonify({"status": "no_database"})

    results = load_results()
    if not results:
        return jsonify({"status": "no_data"})

    # Separa por tipo
    abertas = [r for r in results if r['tipo'] == 'aberta']
    fechadas = [r for r in results if r['tipo'] == 'multipla_escolha']

    # Computa acertos múltipla escolha
    acertos_sem_fechadas = sum(1 for r in fechadas if r['nota_sem_rag'] == 1.0)
    acertos_com_fechadas = sum(1 for r in fechadas if r['nota_com_rag'] == 1.0)
    taxa_sem_fechadas = (acertos_sem_fechadas / len(fechadas)) * 100 if fechadas else 0
    taxa_com_fechadas = (acertos_com_fechadas / len(fechadas)) * 100 if fechadas else 0

    # Computa aproveitamento discursivas
    soma_max_abertas = sum(r['max_score'] for r in abertas) if abertas else 0
    soma_sem_abertas = sum(r['nota_sem_rag'] for r in abertas) if abertas else 0
    soma_com_abertas = sum(r['nota_com_rag'] for r in abertas) if abertas else 0
    taxa_sem_abertas = (soma_sem_abertas / soma_max_abertas) * 100 if soma_max_abertas > 0 else 0
    taxa_com_abertas = (soma_com_abertas / soma_max_abertas) * 100 if soma_max_abertas > 0 else 0

    # Agrupa por categoria para o gráfico
    categories = {}
    for r in results:
        cat = r['category']
        if cat not in categories:
            categories[cat] = {"count": 0, "sem": 0.0, "com": 0.0, "max": 0.0}
        categories[cat]["count"] += 1
        categories[cat]["sem"] += r['nota_sem_rag']
        categories[cat]["com"] += r['nota_com_rag']
        categories[cat]["max"] += r['max_score']

    categories_data = []
    for cat, val in categories.items():
        categories_data.append({
            "category": cat,
            "count": val["count"],
            "sem_pct": round((val["sem"] / val["max"]) * 100, 2) if val["max"] > 0 else 0,
            "com_pct": round((val["com"] / val["max"]) * 100, 2) if val["max"] > 0 else 0
        })

    # Verifica se gerou o gráfico estático
    plot_url = "/static/images/comparativo_rag.png" if os.path.exists(PLOT_PATH) else None

    return jsonify({
        "status": "success",
        "general": {
            "total_questions": len(results),
            "total_fechadas": len(fechadas),
            "total_abertas": len(abertas),
            "fechadas_sem_pct": round(taxa_sem_fechadas, 2),
            "fechadas_com_pct": round(taxa_com_fechadas, 2),
            "abertas_sem_pct": round(taxa_sem_abertas, 2),
            "abertas_com_pct": round(taxa_com_abertas, 2),
        },
        "categories": categories_data,
        "plot_url": plot_url
    })

@app.route("/api/export-dump", methods=["GET", "POST"])
@login_required
def export_dump():
    """Gera o dump SQL do banco e o entrega como download para o usuário."""
    try:
        export_database_dump()

        if not os.path.exists(SQL_DUMP_PATH):
            return jsonify({"status": "error", "message": "Falha ao gerar o arquivo de backup SQL."}), 500

        # POST mantém o comportamento antigo (apenas confirma a geração via JSON);
        # GET entrega o arquivo .sql como download direto no navegador.
        if request.method == "POST":
            return jsonify({"status": "success", "message": "Arquivo dump SQL de backup gerado com sucesso!"})

        dump_dir = os.path.dirname(SQL_DUMP_PATH)
        dump_name = os.path.basename(SQL_DUMP_PATH)
        return send_from_directory(dump_dir, dump_name, as_attachment=True)
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/modelos", methods=["GET"])
@login_required
def get_modelos():
    """Retorna todos os modelos cadastrados no SQLite com suas configurações e status."""
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        SELECT id_modelo, nome_modelo, versao, parametro_precisao, api_key, api_base, deployment_name, status_model
        FROM modelos
        ORDER BY id_modelo
        """)
        rows = cursor.fetchall()
        conn.close()

        modelos = []
        for r in rows:
            id_mod, nome, versao, param, key, base, depl, status = r
            modelos.append({
                "id_modelo": id_mod,
                "nome_modelo": nome,
                "versao": versao,
                "parametro_precisao": param,
                "api_key": key or "",
                "api_base": base or "",
                "deployment_name": depl or "",
                "status_model": status
            })

        return jsonify({"status": "success", "modelos": modelos})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/modelos/config", methods=["POST"])
@login_required
def configure_modelo():
    """Atualiza as credenciais de um modelo e executa validação dinâmica UP/DOWN."""
    try:
        data = request.get_json() or {}
        id_modelo = data.get("id_modelo")
        api_key = data.get("api_key", "").strip()
        api_base = data.get("api_base", "").strip()
        deployment_name = data.get("deployment_name", "").strip()

        if not id_modelo:
            return jsonify({"status": "error", "message": "ID do modelo é obrigatório."}), 400

        # Se campos estiverem vazios, define status como 'Pendente'
        if not api_key:
            status_model = "Pendente"
            err_details = "Nenhuma chave de API configurada."
        else:
            # Validação dinâmica em tempo real (chamada leve de teste)
            try:
                from openai import OpenAI, AzureOpenAI

                api_base_lower = api_base.lower()

                # Anthropic API
                is_anthropic = (
                    "anthropic.com" in api_base_lower
                    or api_key.startswith("sk-ant-")
                )
                # Azure OpenAI (Cognitive Services) — usa AzureOpenAI SDK
                is_azure_openai = (
                    "cognitiveservices.azure.com" in api_base_lower
                    or "openai.azure.com" in api_base_lower
                )
                # Azure AI Services / Foundry / GitHub Models — usa OpenAI SDK com base_url
                is_azure_ai_services = (
                    "services.ai.azure.com" in api_base_lower
                    or "inference.ai.azure.com" in api_base_lower
                    or "models.inference.ai.azure.com" in api_base_lower
                )

                is_responses = False
                if is_anthropic:
                    import anthropic
                    base_url = api_base if api_base and "api.anthropic.com" not in api_base_lower else None
                    client = anthropic.Anthropic(
                        api_key=api_key,
                        base_url=base_url
                    )
                elif is_azure_openai:
                    from urllib.parse import urlparse, parse_qs
                    parsed = urlparse(api_base)
                    cleaned_endpoint = f"{parsed.scheme}://{parsed.netloc}/"
                    query_params = parse_qs(parsed.query)
                    api_version = query_params.get("api-version", ["2024-02-15-preview"])[0]
                    is_responses = "/openai/responses" in api_base_lower

                    client = AzureOpenAI(
                        api_key=api_key,
                        azure_endpoint=cleaned_endpoint,
                        api_version=api_version
                    )
                elif is_azure_ai_services:
                    is_responses = False
                    base_url = api_base.rstrip("/")
                    if not base_url.endswith("/v1"):
                        base_url = base_url + "/openai/v1"
                    client = OpenAI(api_key=api_key, base_url=base_url)
                else:
                    is_responses = False
                    client = OpenAI(
                        api_key=api_key,
                        base_url=api_base if api_base else None
                    )

                # Ping leve — tenta max_tokens primeiro (modelos antigos)
                # fallback automático para max_completion_tokens (GPT-5, o1, o3...)
                def _ping(c, model):
                    if is_anthropic:
                        c.messages.create(
                            model=model,
                            max_tokens=5,
                            messages=[{"role": "user", "content": "ping"}],
                            timeout=15.0
                        )
                        return

                    if is_responses:
                        c.responses.create(
                            model=model,
                            input=[{"role": "user", "content": "ping"}],
                            timeout=15.0
                        )
                        return

                    try:
                        c.chat.completions.create(
                            model=model,
                            messages=[{"role": "user", "content": "ping"}],
                            max_tokens=5,
                            timeout=15.0
                        )
                    except Exception as e:
                        err_str = str(e)
                        if "max_tokens" in err_str or "max_completion_tokens" in err_str:
                            try:
                                c.chat.completions.create(
                                    model=model,
                                    messages=[{"role": "user", "content": "ping"}],
                                    max_completion_tokens=150,
                                    timeout=15.0
                                )
                                return
                            except Exception:
                                pass
                        # Final fallback without limit
                        c.chat.completions.create(
                            model=model,
                            messages=[{"role": "user", "content": "ping"}],
                            timeout=15.0
                        )

                _ping(client, deployment_name)
                status_model = "UP"
                err_details = "Modelo ativo e respondendo!"
            except Exception as test_err:
                status_model = "DOWN"
                err_details = str(test_err)

        # Salva no SQLite
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
        UPDATE modelos
        SET api_key = ?, api_base = ?, deployment_name = ?, status_model = ?
        WHERE id_modelo = ?
        """, (api_key, api_base, deployment_name, status_model, id_modelo))
        conn.commit()
        conn.close()

        return jsonify({
            "status": "success",
            "message": f"Configurações salvas! Status de validação: {status_model}",
            "status_model": status_model,
            "details": err_details
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route("/api/respostas/upload", methods=["POST"])
@login_required
def upload_respostas():
    """Recebe arquivos de respostas (TXT, JSON, JSONL) e realiza a carga em lote por candidato."""
    try:
        candidato = request.form.get("candidato")
        if not candidato:
            return jsonify({"status": "error", "message": "O candidato é obrigatório."}), 400

        if 'file' not in request.files:
            return jsonify({"status": "error", "message": "Nenhum arquivo enviado."}), 400

        file = request.files['file']
        filename = file.filename
        if not filename:
            return jsonify({"status": "error", "message": "Nome do arquivo inválido."}), 400

        content = file.read().decode("utf-8", errors="ignore")
        responses = []

        if filename.endswith(".json"):
            # Parse JSON
            try:
                data = json.loads(content)
                if isinstance(data, list):
                    responses = data
                elif isinstance(data, dict):
                    # Se for dicionário simples de chave-valor ou chave-objeto
                    if "responses" in data and isinstance(data["responses"], list):
                        responses = data["responses"]
                    else:
                        responses = [data]
            except Exception as json_err:
                return jsonify({"status": "error", "message": f"Erro no JSON: {json_err}"}), 400

        elif filename.endswith(".jsonl"):
            # Parse JSONL
            try:
                for line_idx, line in enumerate(content.split("\n")):
                    if line.strip():
                        responses.append(json.loads(line))
            except Exception as jsonl_err:
                return jsonify({"status": "error", "message": f"Erro no JSONL (linha {line_idx+1}): {jsonl_err}"}), 400

        elif filename.endswith(".txt"):
            # Parse TXT estruturado
            try:
                import re
                blocks = re.split(r'(?i)Quest[ãa]o:\s*|(?i)ID:\s*', content)
                for block in blocks:
                    if not block.strip():
                        continue
                    lines = block.strip().split("\n")
                    q_id = lines[0].strip()
                    block_body = "\n".join(lines[1:])
                    
                    sem_rag_match = re.search(r'(?i)Sem\s*RAG:\s*(.*?)(?=(?i)Com\s*RAG:|$)', block_body, re.DOTALL)
                    com_rag_match = re.search(r'(?i)Com\s*RAG:\s*(.*?)$', block_body, re.DOTALL)
                    
                    sem_rag = sem_rag_match.group(1).strip() if sem_rag_match else None
                    com_rag = com_rag_match.group(1).strip() if com_rag_match else None
                    
                    if q_id and (sem_rag or com_rag):
                        responses.append({
                            "question_id": q_id,
                            "resposta_sem_rag": sem_rag,
                            "resposta_com_rag": com_rag
                        })
            except Exception as txt_err:
                return jsonify({"status": "error", "message": f"Erro de parsing no TXT: {txt_err}"}), 400
        else:
            return jsonify({"status": "error", "message": "Formato de arquivo não suportado. Use TXT, JSON ou JSONL."}), 400

        if not responses:
            return jsonify({"status": "error", "message": "Nenhuma resposta válida encontrada no arquivo."}), 400

        # Salva no SQLite
        conn = get_connection()
        cursor = conn.cursor()
        updated_count = 0
        
        for resp in responses:
            q_id = resp.get("question_id") or resp.get("id")
            sem_rag = resp.get("resposta_sem_rag")
            com_rag = resp.get("resposta_com_rag")
            
            # Campos opcionais extras
            nota_sem = resp.get("nota_sem_rag")
            nota_com = resp.get("nota_com_rag")
            just_sem = resp.get("justificativa_sem_rag")
            just_com = resp.get("justificativa_com_rag")
            
            if not q_id:
                continue

            # Valida propriedade do candidato
            cursor.execute("SELECT candidato FROM questoes WHERE question_id = ?", (q_id,))
            row = cursor.fetchone()
            if not row:
                continue
            
            q_candidato = row[0]
            if q_candidato.lower() != candidato.lower():
                continue

            cursor.execute("""
            UPDATE respostas_comparativo
            SET resposta_sem_rag = COALESCE(?, resposta_sem_rag),
                resposta_com_rag = COALESCE(?, resposta_com_rag),
                nota_sem_rag = COALESCE(?, nota_sem_rag),
                nota_com_rag = COALESCE(?, nota_com_rag),
                justificativa_sem_rag = COALESCE(?, justificativa_sem_rag),
                justificativa_com_rag = COALESCE(?, justificativa_com_rag)
            WHERE question_id = ?
            """, (sem_rag, com_rag, nota_sem, nota_com, just_sem, just_com, q_id))
            
            if cursor.rowcount > 0:
                updated_count += 1

        conn.commit()
        conn.close()

        return jsonify({
            "status": "success",
            "message": f"Carga concluída com sucesso! Atualizadas {updated_count} respostas para o candidato {candidato}."
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


if __name__ == "__main__":
    print("[Web Server] Servidor local do OAB RAG Evaluator inicializado na porta 5000.")
    app.run(debug=True, port=5000)

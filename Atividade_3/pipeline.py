import os
import json
import time
import sqlite3
from config import get_azure_client, chat_deployment
from database import get_connection
from rag_engine import retrieve_context

# Configurações de Retry/Defensivas
MAX_RETRIES = 5
RETRY_DELAY = 2  # segundos
RATE_LIMIT_MAX_WAIT = 1500  # segundos máximos de espera para rate limit (25 min)

def call_azure_openai_chat(system_prompt, user_prompt, client=None, deployment_name=None, json_mode=False):
    """
    Invoca a API de Chat do OpenAI/Azure OpenAI de forma resiliente
    com retentativas de backoff exponencial e espera automática no Rate Limit 429.
    """
    if client is None or deployment_name is None:
        client = get_azure_client()
        deployment_name = chat_deployment

    is_anthropic_client = False
    if client:
        try:
            import anthropic
            is_anthropic_client = isinstance(client, anthropic.Anthropic)
        except ImportError:
            pass

    if is_anthropic_client:
        for attempt in range(MAX_RETRIES):
            try:
                response = client.messages.create(
                    model=deployment_name,
                    max_tokens=2048,
                    system=system_prompt,
                    messages=[
                        {"role": "user", "content": user_prompt}
                    ],
                    timeout=300.0
                )
                return response.content[0].text
            except Exception as e:
                err_str = str(e)
                err_msg = err_str.lower()
                if "rate_limit" in err_msg or "429" in err_msg or "rate limit" in err_msg:
                    print(f"[API Anthropic] Rate Limit atingido! Aguardando 120s...")
                    time.sleep(120)
                    continue
                if "timeout" in err_msg or "timed out" in err_msg:
                    print(f"[API Anthropic] Timeout (Tentativa {attempt+1}/{MAX_RETRIES}). Retentando...")
                    time.sleep(2)
                    continue
                print(f"[API Anthropic] Falha na chamada da API (Tentativa {attempt+1}/{MAX_RETRIES}): {e}")
                if attempt < MAX_RETRIES - 1:
                    time.sleep(RETRY_DELAY * (attempt + 1))
                else:
                    raise e
    is_responses_api = getattr(client, "is_responses_api", False)

    if is_responses_api:
        for attempt in range(MAX_RETRIES):
            try:
                response = client.responses.create(
                    model=deployment_name,
                    instructions=system_prompt,
                    input=[
                        {"role": "user", "content": user_prompt}
                    ],
                    timeout=300.0  # 5 minutos - evita travamento infinito
                )
                return response.output_text
            except Exception as e:
                err_str = str(e)
                err_msg = err_str.lower()
                if "rate_limit" in err_msg or "429" in err_msg or "rate limit" in err_msg:
                    print(f"[API Responses] Rate Limit atingido! Aguardando 120s...")
                    time.sleep(120)
                    continue
                if "timeout" in err_msg or "timed out" in err_msg:
                    print(f"[API Responses] Timeout (Tentativa {attempt+1}/{MAX_RETRIES}). Retentando...")
                    time.sleep(2)
                    continue
                print(f"[API Responses] Falha na chamada da API (Tentativa {attempt+1}/{MAX_RETRIES}): {e}")
                if attempt < MAX_RETRIES - 1:
                    time.sleep(RETRY_DELAY * (attempt + 1))
                else:
                    raise e

    response_format = {"type": "json_object"} if json_mode else None

    for attempt in range(MAX_RETRIES):
        try:
            response = client.chat.completions.create(
                model=deployment_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.0,
                response_format=response_format,
                timeout=300.0  # evita travamento infinito
            )
            return response.choices[0].message.content
        except Exception as e:
            err_str = str(e)
            err_msg = err_str.lower()
            # Se o modelo não suportar temperature=0.0 (como o o1/o3-mini/gpt-5-nano), tenta com 1.0 (ou omitido)
            if "temperature" in err_msg and ("unsupported" in err_msg or "support" in err_msg or "value" in err_msg):
                try:
                    response = client.chat.completions.create(
                        model=deployment_name,
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt}
                        ],
                        temperature=1.0,
                        response_format=response_format,
                        timeout=300.0
                    )
                    return response.choices[0].message.content
                except Exception as temp_err:
                    e = temp_err
                    err_str = str(e)
                    err_msg = err_str.lower()

            # Bloqueio de conteúdo — não retenta
            if "content management policy" in err_msg or "content_filter" in err_msg or "filtered" in err_msg or "policy" in err_msg:
                print(f"[API] Bloqueado pelas políticas de moderação de conteúdo.")
                raise ValueError("content_filter") from e

            # Rate Limit 429 — extrai o tempo de espera e pausa automaticamente
            if "rate_limit" in err_msg or "429" in err_msg or "rate limit" in err_msg:
                import re
                wait_seconds = 120  # padrão: 2 minutos
                match = re.search(r'try again in (\d+)m(\d+(?:\.\d+)?)?s', err_str)
                if match:
                    mins = int(match.group(1))
                    secs = float(match.group(2) or 0)
                    wait_seconds = min(int(mins * 60 + secs) + 10, RATE_LIMIT_MAX_WAIT)
                else:
                    match_s = re.search(r'try again in (\d+(?:\.\d+)?)s', err_str)
                    if match_s:
                        wait_seconds = min(int(float(match_s.group(1))) + 5, RATE_LIMIT_MAX_WAIT)
                print(f"[API] Rate Limit atingido! Aguardando {wait_seconds}s antes de retomar... ({attempt+1}/{MAX_RETRIES})")
                time.sleep(wait_seconds)
                continue  # retenta após espera

            # Timeout — retenta imediatamente (sem espera extra)
            if "timeout" in err_msg or "timed out" in err_msg or "read timed out" in err_msg:
                print(f"[API] Timeout na chamada (Tentativa {attempt+1}/{MAX_RETRIES}). Retentando...")
                if attempt < MAX_RETRIES - 1:
                    time.sleep(2)
                    continue
                else:
                    raise e

            print(f"[API] Falha na chamada da API (Tentativa {attempt+1}/{MAX_RETRIES}): {e}")
            if attempt < MAX_RETRIES - 1:
                time.sleep(RETRY_DELAY * (attempt + 1))
            else:
                raise e

def get_client_for_model(model_id, db_path=None):
    """
    Carrega as credenciais e configurações de um modelo específico a partir do SQLite.
    Retorna (client, deployment_name, model_name).
    Se o modelo não estiver configurado ou der erro, faz o fallback para o padrão do .env.
    """
    from database import get_connection, DB_PATH
    conn = get_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    SELECT nome_modelo, api_key, api_base, deployment_name
    FROM modelos
    WHERE id_modelo = ?
    """, (model_id,))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return get_azure_client(), chat_deployment, "gpt-4o-mini"

    nome_modelo, api_key, api_base, deployment_name = row
    
    # Se campos principais estiverem vazios, usa credencial default
    if not api_key or not api_base or not deployment_name:
        return get_azure_client(), chat_deployment, nome_modelo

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
    # Azure AI Services / Foundry — usa OpenAI SDK com base_url
    is_azure_ai_services = (
        "services.ai.azure.com" in api_base_lower
        or "inference.ai.azure.com" in api_base_lower
        or "models.inference.ai.azure.com" in api_base_lower
    )

    try:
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
            if is_responses:
                client.is_responses_api = True
        elif is_azure_ai_services:
            base_url = api_base.rstrip("/")
            if not base_url.endswith("/v1"):
                base_url = base_url + "/openai/v1"
            client = OpenAI(
                api_key=api_key,
                base_url=base_url
            )
        else:
            client = OpenAI(
                api_key=api_key,
                base_url=api_base
            )
        return client, deployment_name, nome_modelo
    except Exception as e:
        print(f"[Pipeline] Erro ao instanciar modelo customizado {nome_modelo}: {e}. Fallback aplicado.")
        return get_azure_client(), chat_deployment, nome_modelo


def execute_inference_loop(candidato=None, model_id=None, db_path=None, limit_questions=None, progress_callback=None):
    """
    Executa a resolução de questões (Sem RAG e Com RAG)
    para o subconjunto de testes filtrado por candidato e modelo.
    """
    conn = get_connection(db_path)
    cursor = conn.cursor()

    # Busca as questões no SQLite filtrando por candidato se informado
    query = "SELECT question_id, category, statement, turns_json, choices_json, tipo, system_prompt FROM questoes"
    params = []
    if candidato:
        query += " WHERE candidato = ?"
        params.append(candidato)
        
    if limit_questions:
        query += f" LIMIT {limit_questions}"

    cursor.execute(query, params)
    questions = cursor.fetchall()

    if not questions:
        print(f"[Pipeline] Nenhuma questão encontrada para o candidato {candidato}.")
        conn.close()
        return

    # Inicializa o cliente do modelo selecionado
    client, deployment, model_name = get_client_for_model(model_id, db_path)

    print(f"\n[Pipeline] Iniciando ciclo de inferência para {len(questions)} questões do candidato {candidato if candidato else 'Todos'} usando o modelo {model_name}...")

    # Inicializa o status no banco de dados para "Em Andamento" e define o modelo usado
    for q in questions:
        cursor.execute("""
        UPDATE respostas_comparativo
        SET status_execucao = 'Em Andamento', modelo_usado = ?
        WHERE question_id = ?
        """, (model_name, q[0]))
    conn.commit()

    for idx, q in enumerate(questions):
        q_id, category, statement, turns_json, choices_json, tipo, system_prompt = q
        print(f"\n[Pipeline] Processando questão [{idx+1}/{len(questions)}]: ID {q_id} ({tipo})")

        # --- VERIFICA SE JÁ FOI PROCESSADA (retomada após interrupção) ---
        cursor.execute("""
        SELECT resposta_sem_rag, resposta_com_rag FROM respostas_comparativo
        WHERE question_id = ?
        """, (q_id,))
        existing = cursor.fetchone()
        if existing and existing[0] and existing[1] and existing[0].strip() and existing[1].strip() \
                and "Bloqueado" not in existing[0]:
            print(f"[Pipeline] Questão {q_id} já possui respostas. Pulando (retomada).")
            if progress_callback:
                progress_callback(idx + 1, len(questions) * 2)
            continue

        # Inicializa variáveis
        resp_sem_rag = ""
        resp_com_rag = ""

        try:
            # --- QUESTÕES DISCURSIVAS / ABERTAS ---
            if tipo == 'aberta':
                turns = json.loads(turns_json) if turns_json else []
                
                sem_rag_turns_answers = []
                com_rag_turns_answers = []

                for turn_idx, turn in enumerate(turns):
                    print(f"  -> Subpergunta {turn_idx+1}/{len(turns)}")

                    # Turn vazio = peça prático-profissional sem subpergunta separada
                    # Usa o enunciado completo como prompt
                    turn_text = turn.strip() if turn else ""
                    if not turn_text:
                        turn_text = "Elabore a peça jurídica adequada ao caso descrito no enunciado acima."

                    # 1. Sem RAG
                    user_prompt_sem = f"Enunciado da Questão:\n{statement}\n\nPedido:\n{turn_text}\n\nResponda de forma direta e objetiva."
                    answer_sem = call_azure_openai_chat(system_prompt, user_prompt_sem, client=client, deployment_name=deployment)
                    sem_rag_turns_answers.append(f"Subpergunta {turn_idx+1}: {turn_text}\nResposta: {answer_sem}")

                    # 2. Com RAG
                    context_query = f"{statement} {turn_text}"
                    retrieved_chunks = retrieve_context(context_query, top_k=3)
                    context_str = "\n\n".join([f"--- Fragmento {i+1} ---\n{chunk}" for i, chunk in enumerate(retrieved_chunks)])

                    sys_prompt_com = f"{system_prompt}\n\nUse os seguintes fragmentos de lei/jurisprudência atualizados como contexto de suporte para fundamentar a sua resposta jurídica:\n{context_str}"
                    user_prompt_com = f"Enunciado da Questão:\n{statement}\n\nPedido:\n{turn_text}\n\nResponda fundamentando-se rigorosamente no contexto de suporte fornecido."
                    
                    answer_com = call_azure_openai_chat(sys_prompt_com, user_prompt_com, client=client, deployment_name=deployment)
                    com_rag_turns_answers.append(f"Subpergunta {turn_idx+1}: {turn_text}\nResposta: {answer_com}")

                    time.sleep(0.5)

                resp_sem_rag = "\n\n".join(sem_rag_turns_answers)
                resp_com_rag = "\n\n".join(com_rag_turns_answers)

            # --- QUESTÕES DE MÚLTIPLA ESCOLHA ---
            else:
                choices = json.loads(choices_json) if choices_json else {}
                choices_formatted = ""
                if 'text' in choices and 'label' in choices:
                    for lbl, txt in zip(choices['label'], choices['text']):
                        choices_formatted += f"{lbl}) {txt}\n"

                # 1. Sem RAG
                user_prompt_sem = f"Enunciado da Questão:\n{statement}\n\nAlternativas:\n{choices_formatted}\n\nResponda assinalando apenas a alternativa correta (A, B, C ou D) e justifique brevemente sua escolha."
                resp_sem_rag = call_azure_openai_chat(system_prompt, user_prompt_sem, client=client, deployment_name=deployment)

                # 2. Com RAG
                retrieved_chunks = retrieve_context(statement, top_k=3)
                context_str = "\n\n".join([f"--- Fragmento {i+1} ---\n{chunk}" for i, chunk in enumerate(retrieved_chunks)])

                sys_prompt_com = f"{system_prompt}\n\nUse os seguintes fragmentos de lei/jurisprudência atualizados como contexto de suporte para fundamentar a sua resposta:\n{context_str}"
                user_prompt_com = f"Enunciado da Questão:\n{statement}\n\nAlternativas:\n{choices_formatted}\n\nResponda assinalando apenas a alternativa correta (A, B, C ou D) fundamentando-se no contexto de suporte."
                
                resp_com_rag = call_azure_openai_chat(sys_prompt_com, user_prompt_com, client=client, deployment_name=deployment)

                time.sleep(0.5)

        except ValueError as ve:
            if str(ve) == "content_filter":
                resp_sem_rag = "[Bloqueado pelo Filtro de Conteúdo - Sem RAG]"
                resp_com_rag = "[Bloqueado pelo Filtro de Conteúdo - Com RAG]"
                print(f"[Pipeline] Aviso: Questão {q_id} foi bloqueada pelas políticas de moderação.")
            else:
                raise ve

        # Grava as respostas no SQLite
        cursor.execute("""
        UPDATE respostas_comparativo
        SET resposta_sem_rag = ?, resposta_com_rag = ?
        WHERE question_id = ?
        """, (resp_sem_rag, resp_com_rag, q_id))
        conn.commit()

        if progress_callback:
            progress_callback(idx + 1, len(questions) * 2)

    conn.close()
    print("[Pipeline] Ciclo de inferência concluído com sucesso e gravado no SQLite.")

def execute_judge_evaluation(candidato=None, db_path=None, limit_questions=None, progress_callback=None):
    """
    Meta-Avaliação automatizada (LLM-as-a-Judge) comparando o desempenho
    de cada questão com e sem RAG para o candidato selecionado.
    """
    conn = get_connection(db_path)
    cursor = conn.cursor()

    # Seleciona as questões e respostas geradas filtradas por candidato
    query = """
    SELECT q.question_id, q.statement, q.turns_json, q.values_json, q.choices_json, q.answer_key, q.tipo,
           r.resposta_sem_rag, r.resposta_com_rag
    FROM questoes q
    JOIN respostas_comparativo r ON q.question_id = r.question_id
    """
    params = []
    if candidato:
        query += " WHERE q.candidato = ?"
        params.append(candidato)
        
    if limit_questions:
        query += f" LIMIT {limit_questions}"

    cursor.execute(query, params)
    records = cursor.fetchall()

    if not records:
        print(f"[Juiz] Nenhuma questão com respostas encontradas para o candidato {candidato}.")
        conn.close()
        return

    print(f"\n[Juiz] Iniciando meta-avaliação para {len(records)} questões do candidato {candidato if candidato else 'Todos'}...")

    sys_judge_prompt = (
        "Você é um renomado Professor e Membro da Banca Examinadora da Ordem dos Advogados do Brasil (OAB). "
        "Sua tarefa é avaliar respostas dadas por candidatos sob duas configurações diferentes: SEM RAG e COM RAG. "
        "Você deve ser rigoroso na atribuição de notas e retornar uma análise estruturada estritamente em formato JSON."
    )

    for idx, record in enumerate(records):
        q_id, statement, turns_json, values_json, choices_json, answer_key, tipo, resp_sem, resp_com = record
        print(f"[Juiz] Avaliando questão [{idx+1}/{len(records)}]: ID {q_id}")

        # --- VERIFICA SE JÁ FOI AVALIADA (retomada após interrupção) ---
        cursor.execute("""
        SELECT nota_sem_rag, nota_com_rag FROM respostas_comparativo
        WHERE question_id = ? AND nota_sem_rag IS NOT NULL AND nota_com_rag IS NOT NULL
        """, (q_id,))
        already_judged = cursor.fetchone()
        if already_judged:
            # Já possui notas: garante que o status fique 'Concluido'.
            # (Uma reexecução da inferência reseta tudo para 'Em Andamento';
            #  sem isto a questão ficaria presa mesmo já tendo sido avaliada.)
            cursor.execute("""
            UPDATE respostas_comparativo
            SET status_execucao = 'Concluido'
            WHERE question_id = ? AND status_execucao != 'Concluido'
            """, (q_id,))
            conn.commit()
            print(f"[Juiz] Questão {q_id} já avaliada. Pulando (retomada).")
            if progress_callback:
                progress_callback(len(records) + idx + 1, len(records) * 2)
            continue

        if not resp_sem or not resp_com:
            print(f"[Juiz] Aviso: Respostas ausentes para {q_id}. Pulando avaliação.")
            if progress_callback:
                progress_callback(len(records) + idx + 1, len(records) * 2)
            continue

        if "Bloqueado pelo Filtro" in resp_sem or "Bloqueado pelo Filtro" in resp_com:
            cursor.execute("""
            UPDATE respostas_comparativo
            SET nota_sem_rag = 0.0, justificativa_sem_rag = '[Avaliação cancelada: A resposta original foi bloqueada pelo filtro de segurança.]',
                nota_com_rag = 0.0, justificativa_com_rag = '[Avaliação cancelada: A resposta original foi bloqueada pelo filtro de segurança.]',
                status_execucao = 'Concluido'
            WHERE question_id = ?
            """, (q_id,))
            conn.commit()
            print(f"[Juiz] Avaliação cancelada para {q_id} devido a bloqueio por filtro de conteúdo.")
            if progress_callback:
                progress_callback(len(records) + idx + 1, len(records) * 2)
            continue

        # --- QUESTÕES DISCURSIVAS / ABERTAS ---
        if tipo == 'aberta':
            turns = json.loads(turns_json) if turns_json else []
            values = json.loads(values_json) if values_json else []
            max_score = sum(values)

            evaluation_instructions = (
                f"Questão discursiva da 2ª fase da OAB.\n"
                f"Caso/Enunciado:\n{statement}\n\n"
                f"Subperguntas e notas máximas:\n"
            )
            for t_idx, (t_text, t_val) in enumerate(zip(turns, values)):
                evaluation_instructions += f"Subpergunta {t_idx+1}: {t_text} (Nota máxima: {t_val})\n"

            evaluation_instructions += (
                f"\nResposta do Candidato SEM RAG:\n{resp_sem}\n\n"
                f"Resposta do Candidato COM RAG:\n{resp_com}\n\n"
                f"Avalie e pontue cada subpergunta individualmente (0.0 até o limite estipulado).\n"
                f"Retorne um objeto JSON com o seguinte formato:\n"
                f"{{\n"
                f"  \"nota_sem_rag\": <nota_total_sem_rag_float>,\n"
                f"  \"nota_com_rag\": <nota_total_com_rag_float>,\n"
                f"  \"justificativa_sem_rag\": \"<avaliação detalhada com CoT para Sem RAG>\",\n"
                f"  \"justificativa_com_rag\": \"<avaliação detalhada com CoT para Com RAG>\",\n"
                f"  \"analise_impacto_rag\": \"<análise se o RAG corrigiu alucinação ou se induziu ruído>\"\n"
                f"}}\n"
                f"Importante: A nota total de cada configuração deve ser a soma das subperguntas (máximo total de {max_score:.2f})."
            )

        # --- QUESTÕES DE MÚLTIPLA ESCOLHA ---
        else:
            choices = json.loads(choices_json) if choices_json else {}
            choices_formatted = ""
            if 'text' in choices and 'label' in choices:
                for lbl, txt in zip(choices['label'], choices['text']):
                    choices_formatted += f"{lbl}) {txt}\n"

            evaluation_instructions = (
                f"Questão de múltipla escolha da 1ª fase da OAB.\n"
                f"Enunciado:\n{statement}\n\n"
                f"Alternativas:\n{choices_formatted}\n"
                f"Gabarito Correto Padrão-Ouro: {answer_key}\n\n"
                f"Resposta do Candidato SEM RAG:\n{resp_sem}\n\n"
                f"Resposta do Candidato COM RAG:\n{resp_com}\n\n"
                f"Verifique se o candidato escolheu a alternativa correta em cada configuração (nota 1.0 se correto, 0.0 se incorreto).\n"
                f"Retorne um objeto JSON com o seguinte formato:\n"
                f"{{\n"
                f"  \"opcao_escolhida_sem_rag\": \"<A, B, C ou D>\",\n"
                f"  \"nota_sem_rag\": <1.0 ou 0.0>,\n"
                f"  \"opcao_escolhida_com_rag\": \"<A, B, C ou D>\",\n"
                f"  \"nota_com_rag\": <1.0 ou 0.0>,\n"
                f"  \"justificativa_sem_rag\": \"<CoT justificando acerto ou erro>\",\n"
                f"  \"justificativa_com_rag\": \"<CoT justificando acerto ou erro>\",\n"
                f"  \"analise_impacto_rag\": \"<análise qualitativa indicando se o RAG ajudou a corrigir erro ou trouxe ruído que atrapalhou o modelo>\"\n"
                f"}}\n"
            )

        # Invoca o Juiz em modo JSON (sempre com o modelo estável padrão do .env)
        try:
            raw_result = call_azure_openai_chat(sys_judge_prompt, evaluation_instructions, json_mode=True)
            result = json.loads(raw_result)

            nota_sem = float(result.get("nota_sem_rag", 0.0))
            nota_com = float(result.get("nota_com_rag", 0.0))
            just_sem = result.get("justificativa_sem_rag", "")
            just_com = result.get("justificativa_com_rag", "")
            impacto = result.get("analise_impacto_rag", "")

            # Concatena a análise de impacto na justificativa de RAG
            just_com_final = f"{just_com}\n\n[Análise de Impacto RAG]: {impacto}"

            # Atualiza o SQLite com os resultados finais e marca como Concluido
            cursor.execute("""
            UPDATE respostas_comparativo
            SET nota_sem_rag = ?, justificativa_sem_rag = ?,
                nota_com_rag = ?, justificativa_com_rag = ?,
                status_execucao = 'Concluido'
            WHERE question_id = ?
            """, (nota_sem, just_sem, nota_com, just_com_final, q_id))
            conn.commit()

        except ValueError as ve:
            # O próprio Juiz foi bloqueado pelo filtro de moderação (enunciado/respostas sensíveis).
            # Marca como concluída com nota 0.0 para não deixar a questão presa em 'Em Andamento'.
            if str(ve) == "content_filter":
                cursor.execute("""
                UPDATE respostas_comparativo
                SET nota_sem_rag = 0.0, justificativa_sem_rag = '[Avaliação automática bloqueada pelo filtro de conteúdo da API do Juiz.]',
                    nota_com_rag = 0.0, justificativa_com_rag = '[Avaliação automática bloqueada pelo filtro de conteúdo da API do Juiz.]',
                    status_execucao = 'Concluido'
                WHERE question_id = ?
                """, (q_id,))
                conn.commit()
                print(f"[Juiz] Avaliação de {q_id} bloqueada pelo filtro de conteúdo. Marcada como concluída (nota 0.0).")
            else:
                print(f"[Juiz] Erro crítico ao avaliar questão {q_id}: {ve}")

        except Exception as e:
            print(f"[Juiz] Erro crítico ao avaliar questão {q_id}: {e}")

        if progress_callback:
            progress_callback(len(records) + idx + 1, len(records) * 2)

        time.sleep(0.5)

    conn.close()
    print("[Juiz] Meta-avaliação concluída com sucesso e gravada no SQLite.")

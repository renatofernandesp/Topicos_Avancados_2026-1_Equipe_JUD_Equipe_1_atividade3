import os
import sqlite3
import json
import pandas as pd
import numpy as np

# Caminhos padrões dos arquivos
DB_NAME = "oab_atividade3.db"
DB_PATH = os.path.join(os.path.dirname(__file__), DB_NAME)
BENCH_PARQUET = os.path.join(os.path.dirname(os.path.dirname(__file__)), "Dataset", "oab-bench.parquet")
EXAMS_PARQUET = os.path.join(os.path.dirname(os.path.dirname(__file__)), "Dataset", "oab_exams.parquet")
SQL_DUMP_PATH = os.path.join(os.path.dirname(__file__), "oab_database_backup.sql")

def clean_for_json(obj):
    """Converte recursivamente objetos NumPy (ndarray, float32, int64, etc.) para tipos padrão Python."""
    if isinstance(obj, dict):
        return {k: clean_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple, set)):
        return [clean_for_json(x) for x in obj]
    elif isinstance(obj, np.ndarray):
        return clean_for_json(obj.tolist())
    elif isinstance(obj, (np.int64, np.int32, np.int16, np.int8)):
        return int(obj)
    elif isinstance(obj, (np.float64, np.float32, np.float16)):
        return float(obj)
    elif isinstance(obj, np.bool_):
        return bool(obj)
    else:
        return obj

def get_connection(db_path=None):
    """Retorna uma conexão ativa com o banco SQLite."""
    if db_path is None:
        db_path = DB_PATH
    conn = sqlite3.connect(db_path, timeout=30.0)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn
def init_database(db_path=DB_PATH):
    """Cria a estrutura de tabelas do SQLite local."""
    conn = get_connection(db_path)
    cursor = conn.cursor()

    # Verifica se a tabela 'questoes' antiga existe sem a coluna 'candidato'
    cursor.execute("PRAGMA table_info(questoes);")
    columns = [col[1] for col in cursor.fetchall()]
    if columns and "candidato" not in columns:
        print("[SQLite] Tabela 'questoes' antiga sem coluna 'candidato' detectada. Recriando tabelas...")
        cursor.execute("DROP TABLE IF EXISTS respostas_comparativo;")
        cursor.execute("DROP TABLE IF EXISTS questoes;")
        conn.commit()

    # Criação da tabela de questões (unificada para abertas e fechadas)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS questoes (
        question_id TEXT PRIMARY KEY,
        category TEXT,
        statement TEXT,
        turns_json TEXT,       -- Para discursivas (lista de subperguntas)
        values_json TEXT,      -- Para discursivas (valores/pesos decimais das subperguntas)
        choices_json TEXT,     -- Para múltipla escolha (dicionário de opções)
        answer_key TEXT,       -- Para múltipla escolha (gabarito ex: A, B, C, D)
        tipo TEXT,             -- 'aberta' ou 'multipla_escolha'
        system_prompt TEXT,    -- O prompt de sistema padrão para o modelo
        candidato TEXT         -- O candidato dono desta questão
    );
    """)

    # Criação da tabela comparativa unificada para respostas e avaliações do Juiz
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS respostas_comparativo (
        question_id TEXT PRIMARY KEY,
        resposta_sem_rag TEXT,
        resposta_com_rag TEXT,
        nota_sem_rag REAL,
        justificativa_sem_rag TEXT,
        nota_com_rag REAL,
        justificativa_com_rag TEXT,
        modelo_usado TEXT,
        status_execucao TEXT DEFAULT 'Pendente',
        FOREIGN KEY (question_id) REFERENCES questoes (question_id) ON DELETE CASCADE
    );
    """)

    # Migração dinâmica caso a tabela já existisse sem as colunas novas
    try:
        cursor.execute("ALTER TABLE respostas_comparativo ADD COLUMN modelo_usado TEXT;")
    except sqlite3.OperationalError:
        pass
    try:
        cursor.execute("ALTER TABLE respostas_comparativo ADD COLUMN status_execucao TEXT DEFAULT 'Pendente';")
    except sqlite3.OperationalError:
        pass

    # Criação da tabela de legislações e metadados de vetorização
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS legislacoes (
        nome_arquivo TEXT PRIMARY KEY,
        area_direito TEXT,
        tamanho_arquivo INTEGER,
        chunks_count INTEGER,
        status_vetorizado TEXT
    );
    """)

    # Criação da tabela de modelos de LLM
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS modelos (
        id_modelo INTEGER PRIMARY KEY AUTOINCREMENT,
        nome_modelo TEXT UNIQUE NOT NULL,
        versao TEXT,
        parametro_precisao TEXT,
        api_key TEXT,
        api_base TEXT,
        deployment_name TEXT,
        status_model TEXT DEFAULT 'Pendente'
    );
    """)

    conn.commit()
    pre_populate_models(conn)
    conn.close()
    print("[SQLite] Estrutura do banco de dados inicializada com sucesso.")

def pre_populate_models(conn):
    """Preenche a tabela de modelos com os 22 modelos pré-cadastrados, se estiver vazia."""
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM modelos;")
    count = cursor.fetchone()[0]
    
    # Se a contagem for diferente de 22, limpa e reinicializa para garantir consistência
    if count == 22:
        return  # Já populada e correta

    if count > 0:
        print("[SQLite] Limpando tabela de modelos antiga para carregar o novo padrão de 22 modelos...")
        cursor.execute("DELETE FROM modelos;")
        conn.commit()

    modelos_iniciais = [
        ("Llama-3.1-8b-instant", "3.1", "temperature:0.1"),
        ("Llama-3.3-70b-versatile", "3.3", "temperature:0.1"),
        ("Llama-4-scout-17b-16e-instruct", "4", "temperature:0.1"),
        ("Gemini-3.1-flash-lite-preview", "3.1", "temperature:0.1"),
        ("Llama-3.3-70B-Groq", "3.3", "N/A"),
        ("Llama-3.1-8B-Groq", "3.1", "N/A"),
        ("Qwen-2.5-7B-Qwen", "2.5", "N/A"),
        ("GPT-4o Mini", "4", "temperature:1.0"),
        ("GPT-5.4 Nano", "5.4", "temperature:1.0"),
        ("GPT-5.4", "5.4", "N/A"),
        ("Gemini-3-flash", "3", "temperature:0.2"),
        ("Gemini-3.1-flash-lite", "3.1", "temperature:0.2"),
        ("Gemini-3.1-pro", "3.1", "temperature:0.2"),
        ("Llama 4 Maverick 17B", "4", "N/A"),
        ("GPT 5.4 PRO", "5.4", "N/A"),
        ("Claude Sonnet 4.6", "4.6", "N/A"),
        ("Gemini modelo rápido", "3", "N/A"),
        ("Gpt-oss-120b:free", "v1", "N/A"),
        ("GPT-4.1 Nano", "4.1", "N/A"),
        ("GPT-5 Nano", "5", "N/A"),
        ("Gemini-3.1-pro-preview", "3.1", "temperature:0.2"),
        ("Claude-sonnet-4-20250514", "4", "N/A")
    ]

    print("[SQLite] Pré-populando 22 modelos de LLM padrão a partir do print oficial...")
    for nome, versao, param in modelos_iniciais:
        cursor.execute("""
        INSERT INTO modelos (nome_modelo, versao, parametro_precisao)
        VALUES (?, ?, ?);
        """, (nome, versao, param))
    conn.commit()


def sync_legislacoes_metadata(conn=None):
    """
    Sincroniza a tabela 'legislacoes' com os arquivos reais da pasta de origem
    e os chunks atualmente indexados no ChromaDB.
    """
    close_conn = False
    if conn is None:
        conn = get_connection()
        close_conn = True
        
    cursor = conn.cursor()
    
    # Garante que a tabela de legislações existe
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS legislacoes (
        nome_arquivo TEXT PRIMARY KEY,
        area_direito TEXT,
        tamanho_arquivo INTEGER,
        chunks_count INTEGER,
        status_vetorizado TEXT
    );
    """)
    
    # Mapeamento oficial de Áreas do Direito
    area_map = {
        "Constituição.pdf": "Direito Constitucional",
        "D42121.pdf": "Direito Administrativo",
        "DEL 200.pdf": "Direito Administrativo",
        "DEL5452.pdf": "Direito do Trabalho",
        "Decreto nº 6514.pdf": "Direito Ambiental",
        "Del3689.pdf": "Direito Processual Penal",
        "L10406compilada.pdf": "Direito Civil",
        "L10741.pdf": "Estatuto do Idoso",
        "L10826.pdf": "Estatuto do Desarmamento",
        "L11719.pdf": "Direito Processual Penal",
        "L12016.pdf": "Mandado de Segurança",
        "L12986.pdf": "Direitos Humanos",
        "L13105.pdf": "Direito Processual Civil",
        "L4717.pdf": "Ação Popular",
        "L5172COMPILADO.pdf": "Direito Tributário",
        "L5197.pdf": "Direito Ambiental",
        "L6019.pdf": "Direito do Trabalho",
        "L6404consol.pdf": "Direito Empresarial",
        "L6815.pdf": "Direito Internacional",
        "L6830.pdf": "Execução Fiscal",
        "L7357.pdf": "Direito Empresarial",
        "L7492.pdf": "Crimes Financeiros",
        "L8069.pdf": "ECA",
        "L8078compilado.pdf": "Direito do Consumidor",
        "L8429.pdf": "Improbidade Administrativa",
        "L8666consol.pdf": "Licitações e Contratos",
        "L8842.pdf": "Direitos Humanos",
        "L8906.pdf": "Estatuto da OAB",
        "L8987consol.pdf": "Direito Administrativo",
        "L9474.pdf": "Direito Internacional",
        "L9514.pdf": "Direito Civil",
        "L9605.pdf": "Direito Ambiental",
        "L9613.pdf": "Lavagem de Dinheiro",
        "L9784.pdf": "Processo Administrativo",
        "L9868.pdf": "Direito Constitucional",
        "L9985.pdf": "Direito Ambiental",
        "Lei nº 11.079.pdf": "Direito Administrativo",
        "Lei nº 11.101.pdf": "Direito Empresarial",
        "Lei nº 11.277.pdf": "Direito Processual Civil",
        "Lei nº 11.340.pdf": "Lei Maria da Penha",
        "Lei nº 11.343.pdf": "Lei de Drogas",
        "Lei nº 11.428.pdf": "Direito Ambiental",
    }
    
    # Pastas de origem e destino
    origin_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "Legislacao")
    docs_dir = os.path.join(os.path.dirname(__file__), "documentos")
    
    all_files = {}
    
    # Escaneia a pasta original 'Legislacao'
    if os.path.exists(origin_dir):
        for f in os.listdir(origin_dir):
            if f.endswith(('.pdf', '.txt')):
                file_path = os.path.join(origin_dir, f)
                all_files[f] = {
                    "size": os.path.getsize(file_path),
                    "area": area_map.get(f, "Outros")
                }
                
    # Escaneia também a pasta local 'documentos' caso existam leis adicionais
    if os.path.exists(docs_dir):
        for f in os.listdir(docs_dir):
            if f.endswith(('.pdf', '.txt')) and f not in all_files:
                file_path = os.path.join(docs_dir, f)
                all_files[f] = {
                    "size": os.path.getsize(file_path),
                    "area": area_map.get(f, "Outros")
                }
                
    # Consulta dinamicamente a contagem de chunks reais do ChromaDB (Zero Circular Dependency)
    from rag_engine import get_chunks_count_for_file
    
    for nome_arquivo, info in all_files.items():
        chunks = get_chunks_count_for_file(nome_arquivo)
        status = "Vetorizado" if chunks > 0 else "Não Vetorizado"
        
        cursor.execute("""
        INSERT INTO legislacoes (nome_arquivo, area_direito, tamanho_arquivo, chunks_count, status_vetorizado)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(nome_arquivo) DO UPDATE SET
            tamanho_arquivo = excluded.tamanho_arquivo,
            chunks_count = excluded.chunks_count,
            status_vetorizado = excluded.status_vetorizado
        """, (nome_arquivo, info["area"], info["size"], chunks, status))
        
    conn.commit()
    if close_conn:
        conn.close()
    print("[SQLite] Sincronização dos metadados de vetorização concluída.")


def import_renato_subset(db_path=DB_PATH, bench_path=BENCH_PARQUET, exams_path=EXAMS_PARQUET):
    """Carrega os datasets Parquet e importa o subset completo de todos os candidatos para o SQLite."""
    if not os.path.exists(bench_path) or not os.path.exists(exams_path):
        raise FileNotFoundError(
            f"Erro: Datasets Parquet não encontrados. Certifique-se de que {bench_path} e {exams_path} existem."
        )

    print("[SQLite] Carregando datasets Parquet...")
    df_bench = pd.read_parquet(bench_path)
    df_exams = pd.read_parquet(exams_path)

    # Filtragem do subset completo dos 7 candidatos
    # Abertas: índices 0 a 69 (70 questões)
    subset_bench = df_bench.iloc[0:70]
    # Múltipla Escolha: índices 0 a 737 (738 questões)
    subset_exams = df_exams.iloc[0:738]

    conn = get_connection(db_path)
    cursor = conn.cursor()

    # Limpa dados anteriores para garantir idoneidade na re-execução (Zero Mocked)
    cursor.execute("DELETE FROM respostas_comparativo;")
    cursor.execute("DELETE FROM questoes;")
    conn.commit()

    # Importação do subset de Questões Abertas (oab-bench)
    print(f"[SQLite] Importando {len(subset_bench)} questões discursivas (abertas) para todos os candidatos...")
    for idx, (_, row) in enumerate(subset_bench.iterrows()):
        # Trata turns e values como strings JSON
        turns_list = list(row['turns']) if row['turns'] is not None else []
        values_list = list(row['values']) if row['values'] is not None else []

        # Mapeamento do candidato
        candidato = "Outro"
        if 0 <= idx < 10: candidato = "Poliana"
        elif 10 <= idx < 20: candidato = "Thomas"
        elif 20 <= idx < 30: candidato = "Renato"
        elif 30 <= idx < 40: candidato = "Eduardo"
        elif 40 <= idx < 50: candidato = "Helena"
        elif 50 <= idx < 60: candidato = "Rafael"
        elif 60 <= idx < 70: candidato = "Wilson"

        cursor.execute("""
        INSERT INTO questoes (question_id, category, statement, turns_json, values_json, choices_json, answer_key, tipo, system_prompt, candidato)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            row['question_id'],
            row['category'],
            row['statement'],
            json.dumps(clean_for_json(turns_list)),
            json.dumps(clean_for_json(values_list)),
            None,
            None,
            'aberta',
            row['system'],
            candidato
        ))

        # Cria linha correspondente na tabela de comparativos
        cursor.execute("INSERT INTO respostas_comparativo (question_id) VALUES (?)", (row['question_id'],))

    # Importação do subset de Questões Fechadas (oab_exams)
    print(f"[SQLite] Importando {len(subset_exams)} questões de múltipla escolha para todos os candidatos...")
    for idx, (_, row) in enumerate(subset_exams.iterrows()):
        # Trata choices como string JSON
        choices_dict = row['choices'] if isinstance(row['choices'], dict) else {}

        # Mapeamento do candidato
        candidato = "Outro"
        if 0 <= idx < 106: candidato = "Poliana"
        elif 106 <= idx < 212: candidato = "Thomas"
        elif 212 <= idx < 318: candidato = "Renato"
        elif 318 <= idx < 424: candidato = "Eduardo"
        elif 424 <= idx < 530: candidato = "Helena"
        elif 530 <= idx < 636: candidato = "Rafael"
        elif 636 <= idx < 738: candidato = "Wilson"

        cursor.execute("""
        INSERT INTO questoes (question_id, category, statement, turns_json, values_json, choices_json, answer_key, tipo, system_prompt, candidato)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            row['id'],
            row['question_type'],
            row['question'],
            None,
            None,
            json.dumps(clean_for_json(choices_dict)),
            row['answerKey'],
            'multipla_escolha',
            "Você é um bacharel em direito que está realizando a primeira fase da prova da Ordem dos Advogados do Brasil (OAB), organizada pela FGV. Responda à questão de múltipla escolha assinalando a alternativa correta.",
            candidato
        ))

        # Cria linha correspondente na tabela de comparativos
        cursor.execute("INSERT INTO respostas_comparativo (question_id) VALUES (?)", (row['id'],))

    conn.commit()
    conn.close()
    print("[SQLite] Importação completa dos 7 candidatos concluída com sucesso.")

def export_database_dump(db_path=DB_PATH, dump_path=SQL_DUMP_PATH):
    """Gera um dump SQL completo do banco SQLite para o arquivo de backup."""
    if not os.path.exists(db_path):
        print(f"[SQLite] Erro: arquivo do banco de dados {db_path} não existe para exportação.")
        return

    print(f"[SQLite] Gerando backup dump SQL do banco de dados...")
    conn = get_connection(db_path)
    with open(dump_path, 'w', encoding='utf-8') as f:
        for line in conn.iterdump():
            f.write('%s\n' % line)
    conn.close()
    print(f"[SQLite] Dump SQL exportado com sucesso para: {dump_path}")

def reset_results(candidato=None, db_path=DB_PATH):
    """
    Limpa/reseta as respostas, notas, justificativas, status e modelo usado
    em respostas_comparativo para um candidato específico ou para todos.
    """
    conn = get_connection(db_path)
    cursor = conn.cursor()
    if candidato:
        cursor.execute("""
        UPDATE respostas_comparativo
        SET resposta_sem_rag = NULL,
            resposta_com_rag = NULL,
            nota_sem_rag = NULL,
            justificativa_sem_rag = NULL,
            nota_com_rag = NULL,
            justificativa_com_rag = NULL,
            modelo_usado = NULL,
            status_execucao = 'Pendente'
        WHERE question_id IN (
            SELECT question_id FROM questoes WHERE candidato = ?
        )
        """, (candidato,))
    else:
        cursor.execute("""
        UPDATE respostas_comparativo
        SET resposta_sem_rag = NULL,
            resposta_com_rag = NULL,
            nota_sem_rag = NULL,
            justificativa_sem_rag = NULL,
            nota_com_rag = NULL,
            justificativa_com_rag = NULL,
            modelo_usado = NULL,
            status_execucao = 'Pendente'
        """)
    conn.commit()
    conn.close()
    print(f"[SQLite] Resultados resetados para o candidato: {candidato if candidato else 'Todos'}")

if __name__ == "__main__":
    # Teste de execução rápida do módulo
    init_database()
    import_renato_subset()
    export_database_dump()

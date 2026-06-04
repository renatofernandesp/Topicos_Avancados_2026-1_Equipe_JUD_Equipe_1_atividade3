import os
import pypdf
import chromadb
from chromadb.api.types import EmbeddingFunction, Documents, Embeddings

# Caminhos padrões
DOCS_DIR = os.path.join(os.path.dirname(__file__), "documentos")
CHROMA_DIR = os.path.join(os.path.dirname(__file__), "chroma_db")
COLLECTION_NAME = "oab_legal_kb"

_MODEL_CACHE = None

class LocalSentenceTransformerEmbeddingFunction(EmbeddingFunction):
    """
    Classe adaptadora para usar o SentenceTransformers localmente
    dentro da interface de embeddings do ChromaDB.
    """
    def __init__(self, model_name="all-MiniLM-L6-v2"):
        global _MODEL_CACHE
        if _MODEL_CACHE is None:
            from sentence_transformers import SentenceTransformer
            # Carrega o modelo offline leve e de alta performance apenas uma vez
            _MODEL_CACHE = SentenceTransformer(model_name)
        self.model = _MODEL_CACHE

    def __call__(self, input: Documents) -> Embeddings:
        # Gera os embeddings vetoriais locais usando a CPU/GPU local
        embeddings = self.model.encode(input, convert_to_numpy=True)
        return embeddings.tolist()

def get_chroma_client():
    """Inicializa e retorna o cliente persistente do ChromaDB."""
    return chromadb.PersistentClient(path=CHROMA_DIR)

def get_or_create_collection():
    """Retorna a coleção oficial do RAG configurada com embeddings locais."""
    client = get_chroma_client()
    emb_func = LocalSentenceTransformerEmbeddingFunction()
    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=emb_func
    )

def get_collection_readonly():
    """
    Retorna a coleção apenas para operações de LEITURA de metadados
    (count / get por 'source'), SEM carregar o modelo de embeddings.

    Ler chunks e contagens não recalcula vetores — eles já estão persistidos —,
    então essas operações não precisam do SentenceTransformer. Isso evita que o
    painel de Vetorização dependa do download do modelo da HuggingFace (que pode
    falhar ou estourar o timeout do gunicorn no servidor) só para exibir o status.
    Retorna None se a coleção ainda não existir.
    """
    client = get_chroma_client()
    try:
        return client.get_collection(name=COLLECTION_NAME)
    except Exception:
        return None

def split_text(text, chunk_size=800, chunk_overlap=150):
    """
    Fatiador de texto defensivo. Fatia o texto por parágrafos primeiro 
    e depois faz recortes por caracteres caso os blocos sejam muito grandes,
    garantindo que não haja perda de contexto (overlap).
    """
    paragraphs = text.split("\n\n")
    chunks = []
    current_chunk = ""

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        
        # Se cabe no bloco atual
        if len(current_chunk) + len(para) < chunk_size:
            if current_chunk:
                current_chunk += "\n\n" + para
            else:
                current_chunk = para
        else:
            # Salva o bloco atual
            if current_chunk:
                chunks.append(current_chunk)
            
            # Se o próprio parágrafo for maior que o chunk_size, faz split por caractere com sobreposição
            if len(para) >= chunk_size:
                start = 0
                while start < len(para):
                    end = start + chunk_size
                    chunks.append(para[start:end])
                    start += chunk_size - chunk_overlap
                current_chunk = ""
            else:
                current_chunk = para

    if current_chunk:
        chunks.append(current_chunk)

    return chunks

def extract_text_from_pdf(pdf_path):
    """Extrai texto legível de um arquivo PDF usando pypdf."""
    text = ""
    try:
        reader = pypdf.PdfReader(pdf_path)
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    except Exception as e:
        print(f"[RAG] Erro ao extrair texto do PDF {pdf_path}: {e}")
    return text

def extract_text_from_txt(txt_path):
    """Extrai texto legível de um arquivo TXT."""
    try:
        with open(txt_path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    except Exception as e:
        print(f"[RAG] Erro ao carregar arquivo de texto {txt_path}: {e}")
    return ""

def get_chunks_count_for_file(file_name):
    """
    Consulta o ChromaDB para contar quantos chunks existem
    pertencentes a um documento específico.
    """
    try:
        # Usa o acessor somente-leitura: contar chunks não precisa do modelo
        # de embeddings, então o status carrega mesmo se o modelo não subir.
        collection = get_collection_readonly()
        if collection is None:
            return 0
        results = collection.get(
            where={"source": file_name}
        )
        if results and 'ids' in results:
            return len(results['ids'])
    except Exception:
        pass
    return 0

def ingest_documents(docs_dir=DOCS_DIR):
    """
    Varre a pasta de documentos, extrai textos de PDFs e TXTs,
    aplica o fatiamento e ingere os vetores resultantes no ChromaDB local.
    """
    import shutil
    if not os.path.exists(docs_dir):
        os.makedirs(docs_dir)
        print(f"[RAG] Diretório de documentos criado em {docs_dir}.")

    # Copia as legislações automaticamente da pasta de origem, se disponível
    origin_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "Legislacao")
    if os.path.exists(origin_dir):
        print(f"[RAG] Copiando legislações de {origin_dir} para {docs_dir}...")
        for f in os.listdir(origin_dir):
            if f.endswith(('.pdf', '.txt')):
                shutil.copy(os.path.join(origin_dir, f), os.path.join(docs_dir, f))

    collection = get_or_create_collection()
    files = [f for f in os.listdir(docs_dir) if f.endswith(('.pdf', '.txt'))]

    if not files:
        print(f"[RAG] Nenhum arquivo PDF ou TXT encontrado em: {docs_dir}")
        return

    print(f"[RAG] Iniciando indexação de {len(files)} documentos no ChromaDB...")
    
    # Limpa a coleção antes de reinserir para manter integridade
    client = get_chroma_client()
    try:
        client.delete_collection(COLLECTION_NAME)
        print("[RAG] Coleção anterior limpa para re-indexação.")
    except Exception:
        pass
    
    # Recria coleção limpa
    collection = get_or_create_collection()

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

    total_chunks = 0
    for file_name in files:
        file_path = os.path.join(docs_dir, file_name)
        print(f"[RAG] Processando arquivo: {file_name}")

        if file_name.endswith('.pdf'):
            text = extract_text_from_pdf(file_path)
        else:
            text = extract_text_from_txt(file_path)

        if not text.strip():
            print(f"[RAG] Aviso: Documento {file_name} não contém texto legível.")
            continue

        chunks = split_text(text)
        print(f"[RAG] Gerados {len(chunks)} fragmentos (chunks) para {file_name}")

        # Ingestão no ChromaDB
        documents = []
        metadatas = []
        ids = []

        for idx, chunk in enumerate(chunks):
            documents.append(chunk)
            metadatas.append({"source": file_name, "chunk_index": idx})
            ids.append(f"{file_name}_chunk_{idx}")

        if documents:
            collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            total_chunks += len(documents)

        # Salva o status de vetorização no SQLite
        try:
            from database import get_connection
            conn = get_connection()
            cursor = conn.cursor()
            area = area_map.get(file_name, "Outros")
            size = os.path.getsize(file_path)
            chunks_cnt = len(chunks)
            status = "Vetorizado" if chunks_cnt > 0 else "Não Vetorizado"
            
            cursor.execute("""
            INSERT INTO legislacoes (nome_arquivo, area_direito, tamanho_arquivo, chunks_count, status_vetorizado)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(nome_arquivo) DO UPDATE SET
                tamanho_arquivo = excluded.tamanho_arquivo,
                chunks_count = excluded.chunks_count,
                status_vetorizado = excluded.status_vetorizado
            """, (file_name, area, size, chunks_cnt, status))
            conn.commit()
            conn.close()
        except Exception as db_err:
            print(f"[RAG] Erro ao atualizar tabela SQLite para {file_name}: {db_err}")

    print(f"[RAG] Ingestão concluída com sucesso! Total de {total_chunks} fragmentos indexados localmente.")

def ingest_single_document(file_name, docs_dir=DOCS_DIR):
    """
    Ingere um único documento específico no ChromaDB local e
    sincroniza seu status no SQLite.
    """
    import shutil
    if not os.path.exists(docs_dir):
        os.makedirs(docs_dir)

    origin_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "Legislacao")
    file_path = os.path.join(docs_dir, file_name)

    # Copia se não existir localmente mas existir na origem
    if not os.path.exists(file_path) and os.path.exists(origin_dir):
        origin_path = os.path.join(origin_dir, file_name)
        if os.path.exists(origin_path):
            shutil.copy(origin_path, file_path)

    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Arquivo {file_name} não encontrado para vetorização.")

    # Remove chunks anteriores deste arquivo para integridade
    collection = get_or_create_collection()
    try:
        collection.delete(where={"source": file_name})
    except Exception:
        pass

    print(f"[RAG] Processando arquivo individual: {file_name}")
    if file_name.endswith('.pdf'):
        text = extract_text_from_pdf(file_path)
    else:
        text = extract_text_from_txt(file_path)

    if not text.strip():
        raise ValueError(f"Documento {file_name} não contém texto legível.")

    chunks = split_text(text)
    print(f"[RAG] Gerados {len(chunks)} fragmentos para {file_name}")

    documents = []
    metadatas = []
    ids = []

    for idx, chunk in enumerate(chunks):
        documents.append(chunk)
        metadatas.append({"source": file_name, "chunk_index": idx})
        ids.append(f"{file_name}_chunk_{idx}")

    if documents:
        collection.add(
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )

    # Salva no SQLite
    try:
        from database import get_connection
        conn = get_connection()
        cursor = conn.cursor()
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
        area = area_map.get(file_name, "Outros")
        size = os.path.getsize(file_path)
        chunks_cnt = len(chunks)
        status = "Vetorizado" if chunks_cnt > 0 else "Não Vetorizado"

        cursor.execute("""
        INSERT INTO legislacoes (nome_arquivo, area_direito, tamanho_arquivo, chunks_count, status_vetorizado)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(nome_arquivo) DO UPDATE SET
            tamanho_arquivo = excluded.tamanho_arquivo,
            chunks_count = excluded.chunks_count,
            status_vetorizado = excluded.status_vetorizado
        """, (file_name, area, size, chunks_cnt, status))
        conn.commit()
        conn.close()
    except Exception as db_err:
        print(f"[RAG] Erro ao atualizar tabela SQLite para individual {file_name}: {db_err}")

    return len(chunks)

def retrieve_context(query, top_k=3):
    """
    Busca no ChromaDB os top_k fragmentos mais semanticamente semelhantes
    à query fornecida.
    """
    collection = get_or_create_collection()
    results = collection.query(
        query_texts=[query],
        n_results=top_k
    )
    
    # Formata os resultados de retorno
    contexts = []
    if results and 'documents' in results and results['documents']:
        contexts = results['documents'][0]
    
    return contexts

if __name__ == "__main__":
    # Teste de execução rápida de ingestão e busca
    ingest_documents()
    print("\n--- Teste de busca ---")
    resultados = retrieve_context("matriz de alocação de riscos em licitações")
    for idx, res in enumerate(resultados):
        print(f"\n[Fragmento {idx+1}]:\n{res}")

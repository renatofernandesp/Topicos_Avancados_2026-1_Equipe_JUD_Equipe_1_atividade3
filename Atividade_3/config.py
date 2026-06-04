import os
from dotenv import load_dotenv
from openai import AzureOpenAI

# Carrega as variáveis de ambiente a partir do .env local na pasta da Atividade_3
dotenv_path = os.path.join(os.path.dirname(__file__), '.env')
load_dotenv(dotenv_path)

# Recupera configurações
api_key = os.getenv("AZURE_OPENAI_KEY")
api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2025-01-01-preview")
azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
chat_deployment = os.getenv("AZURE_OPENAI_CHAT_DEPLOYMENT", "gpt-4o-mini")

# Valida presença das chaves obrigatórias
if not api_key or not azure_endpoint:
    raise ValueError(
        "Erro: AZURE_OPENAI_KEY e AZURE_OPENAI_ENDPOINT devem estar configurados no arquivo .env"
    )

def get_azure_client():
    """Retorna uma nova instância configurada do cliente AzureOpenAI."""
    return AzureOpenAI(
        api_key=api_key,
        api_version=api_version,
        azure_endpoint=azure_endpoint
    )

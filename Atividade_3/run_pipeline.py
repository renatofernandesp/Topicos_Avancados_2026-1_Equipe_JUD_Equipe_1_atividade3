import time
import webbrowser
import threading
from app import app

def open_browser():
    """Abre o navegador padrão automaticamente após a inicialização do servidor Flask."""
    time.sleep(1.5)
    webbrowser.open("http://localhost:5000")

if __name__ == "__main__":
    banner = """
  +=================================================================+
  |                 OAB RAG EVALUATOR - WEB APP                     |
  |              Modulo do Candidato: RENATO                        |
  +=================================================================+
    """
    print(banner)
    print("[Web Server] Servidor local sendo inicializado na porta 5000...")
    print("[Web Server] Abrindo o seu navegador padrão em: http://localhost:5000 ...")
    print("\n-----------------------------------------------------------------")
    print("Para encerrar o servidor, basta fechar esta janela do terminal.")
    print("-----------------------------------------------------------------\n")

    # Dispara a abertura do navegador em background
    threading.Thread(target=open_browser, daemon=True).start()

    # Executa o servidor Flask local de forma síncrona
    app.run(port=5000, debug=False)

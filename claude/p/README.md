# Previne POA
App: `python3 -m http.server 8000`
Banco e avisos (Python 3.11+, Ollama com `ollama pull llama3.2:1b`):
    export NTFY_PREFIXO=previne-poa-x7k2   # sem isso, só simula
Agendar com `crontab -e` (repita o NTFY_PREFIXO no topo do crontab):
    0 6 * * * cd /caminho/projeto && python3 coletor.py coletar
    0 * * * * cd /caminho/projeto && python3 coletor.py avisar
No index.html, use o mesmo valor em CFG.NTFY. Cada pessoa assina `<prefixo>-geral` e `<prefixo>-<bairro>` no app ntfy.
Limites: a coleta lê manchetes do Google Notícias, não mapas oficiais; bairros próximos têm previsão parecida.

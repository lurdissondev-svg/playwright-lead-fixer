# Lead Fixer

Automação para corrigir leads do Bitrix24 que não foram identificados corretamente.

## Objetivo

Este projeto busca leads de **janeiro/2026** que estão:
- Com origem **"Não identificado"** (ID 634)
- Com campanha **"Tratamento de Orelha Rasgada"** (ID 8214) - que foi marcada erroneamente

Para cada lead, a automação:
1. Abre a página do lead no Bitrix24 via Playwright
2. Extrai as mensagens do chat/timeline
3. Identifica a origem correta usando a mesma lógica do projeto `chatbot identificador de lead`
4. Atualiza os campos via API REST

## Instalação

```bash
cd /home/lucas/DEV/DEV\ CREPALDI/playwright-lead-fixer

# Criar ambiente virtual
python -m venv venv
source venv/bin/activate

# Instalar dependências
pip install -r requirements.txt

# Instalar navegador do Playwright
playwright install chromium
```

## Configuração

1. Copie o arquivo de exemplo:
```bash
cp .env.example .env
```

2. Edite o `.env` com suas credenciais:
```env
BITRIX_EMAIL=seu_email@crepaldi.com.br
BITRIX_PASSWORD=sua_senha
```

## Uso

### Modo Dry-Run (recomendado para testar)

Mostra o que seria feito sem alterar nada:

```bash
python -m src.main --dry-run
```

### Processar alguns leads

Processa apenas N leads (útil para teste):

```bash
python -m src.main --dry-run --limit 5
```

### Execução completa

```bash
python -m src.main
```

### Modo headless (sem interface)

```bash
python -m src.main --headless
```

## Opções

| Opção | Descrição |
|-------|-----------|
| `--dry-run` | Não altera nada, apenas mostra o que seria feito |
| `--limit N` | Processa no máximo N leads |
| `--headless` | Executa sem mostrar o navegador |
| `--verbose`, `-v` | Mostra mais detalhes |

## Relatórios

Os relatórios são salvos em `reports/` no formato CSV:

```
reports/lead_fixes_20260119_143052.csv
```

Colunas:
- `lead_id`: ID do lead
- `nome`: Nome do lead
- `origem_anterior` / `origem_nova`: IDs de origem
- `campanha_anterior` / `campanha_nova`: IDs de campanha
- `codigo_encontrado`: Código de rastreamento encontrado (ex: `bbnt`)
- `status`: `atualizado`, `ignorado`, `erro`, `pendente`

## Estrutura

```
playwright-lead-fixer/
├── src/
│   ├── main.py                 # Ponto de entrada
│   ├── config.py               # Configurações
│   ├── browser/
│   │   ├── bitrix_auth.py      # Login no Bitrix24
│   │   └── chat_extractor.py   # Extrai mensagens do chat
│   ├── services/
│   │   ├── bitrix_api.py       # API REST do Bitrix
│   │   └── keyword_service.py  # Identificação de origem
│   ├── models/
│   │   └── schemas.py          # Modelos de dados
│   └── utils/
│       ├── message_parser.py   # Parser de mensagens
│       └── report.py           # Gerador de relatórios
├── reports/                    # Relatórios CSV
├── .session/                   # Sessão do navegador (ignorar)
├── requirements.txt
└── .env
```

## Dependências

O projeto usa o arquivo `CAMPANHAS.md` do projeto original:
```
../chatbot identificador de lead/docs/CAMPANHAS.md
```

Este arquivo é a fonte de verdade para os códigos de rastreamento e mapeamento de campanhas.

## Observações

- O primeiro login pode pedir autenticação 2FA - complete manualmente no navegador
- A sessão é salva em `.session/` para reutilização
- Recomenda-se sempre rodar `--dry-run` primeiro para verificar os resultados

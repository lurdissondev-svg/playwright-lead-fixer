# Guia de Campanhas e Origens

## Estrutura do Arquivo

> **Este arquivo é a fonte de dados!** Os códigos de rastreamento são lidos diretamente das tabelas abaixo e carregados no banco de dados automaticamente na inicialização do container.

### Formato das tabelas:

Cada seção de perfil segue o formato:
```markdown
### Nome do Perfil (origem_id: XXXX)

| Código | Campanha | campanha_id | Ads |
|--------|----------|-------------|-----|
| `codigo` | Nome da Campanha | `1234` | `[TAG] [ADS]` |
```

| Coluna | Descrição | Exemplo |
|--------|-----------|---------|
| `Código` | Código de rastreamento entre backticks | `cfspa` |
| `Campanha` | Nome descritivo da campanha | Massagem Cranio Facial |
| `campanha_id` | ID da campanha no Bitrix entre backticks | `7416` |
| `Ads` | Tag de anúncio entre backticks ou `-` se vazio | `[SPA] [ENG-WHATS] [2025]` |

---

## Origens Cadastradas

| origem_id | Nome | Perfil |
|-----------|------|--------|
| `3570` | Instagram - Perfil SPA | SPA |
| `7370` | Remarketing SPA | SPA |
| `3568` | Instagram - Perfil Grupo Crepaldi | Clínica Crepaldi |
| `7380` | Remarketing Clinica Crepaldi | Clínica Crepaldi |
| `3566` | Instagram - Perfil Dra Natasha | Dra Natasha |
| `3674` | Instagram - Perfil Dra Kelly | Dra Kelly |
| `3574` | Instagram - Perfil Bela Laser | Espaço Bela Laser |
| `3572` | Instagram - Perfil Convenios | Convênios |
| `7746` | Instagram - Perfil Dr Paulo | Dr Paulo |
| `2138` | Facebook | Genérico |
| `136` | Google | Genérico |
| `208` | Indicação | Genérico |
| `200` | Site | Genérico |
| `634` | Não identificado | Fallback |

---

## Campanhas por Perfil

### SPA (origem_id: 3570)

| Código | Campanha | campanha_id | Ads |
|--------|----------|-------------|-----|
| `cfspa` | Massagem Cranio Facial | `7416` | `[SPA] [ENG-WHATS] [MASSAGENS] [2025]` |
| `pspa` | Massagem com Pindas | `7418` | `[SPA] [ENG-WHATS] [MASSAGENS] [2025]` |
| `xspa` | Massagem Relaxante | `7420` | `[SPA] [ENG-WHATS] [MASSAGENS] [2025]` |
| `dspa` | Day Spa de Aniversario | `7300` | `[SPA] [ENG-WHATS] [DAY SPA DE ANIVERSARIO] [2025]` |
| `vspa` | Geral | `7424` | `[SPA] [ENG-WHATS] [MASSAGENS] [2025]` |
| `fkspa` | Face Skin Koreano | `7688` | `[SPA] [ENG-WHATS] [MASSAGENS] [2025]` |
| `chspa` | Chikungunya | `7718` | `[SPA] [ENG-WHATS] [MASSAGENS] [2025]` |
| `mfspa` | Geral | `7424` | `[SPA] [ENG-WHATS] [MASSAGENS] [2025]` |
| `dmspa` | Geral | `7424` | `[SPA] [ENG-WHATS] [DIA DAS MAES] [2025] [F]` |
| `cpspa` | Geral | `7424` | - |
| `inspa` | Post Direcionando ao Whats | `7702` | `[SPA] [ENG-WHATS] [POST WHATS] [2025]` |
| `mmspa` | Day Spa Mês de Mulher | `10124` | - |

---

### Remarketing SPA (origem_id: 7370)

| Código | Campanha | campanha_id | Ads |
|--------|----------|-------------|-----|
| `rspa` | Geral | `7424` | `[SPA] [ENG-WHATS] [RMKT] [2025]` |

---

### Clínica Crepaldi (origem_id: 3568)

| Código | Campanha | campanha_id | Ads |
|--------|----------|-------------|-----|
| `ucc` | Ultraforme III | `7346` | `[CC] [ENG-WHATS] [ULTRAFORMER] [2025]` |
| `lpcc` | Limpeza de Pele | `7322` | `[CC] [ENG-WHATS] [DRENA-DEPI-LIMPELE] [2025]` |
| `fcc` | Fotona | `7410` | `[CC] [ENG-WHATS] [FOTONA] [2025]` |
| `vcc` | Volnewmer | `7340` | `[CC] [ENG-WHATS] [VOLNEWMER] [2025]` |
| `mcc` | Melasma | `7472` | `[CC] [ENG-WHATS] [MELASMA] [2025]` |
| `fkcc` | Face Skin Koreano | `7688` | `[CC] [ENG-WHATS] [FACE SKIN KOREANO] [2025]` |
| `pscc` | Pure Skin Ritual | `7712` | `[CC] [ENG-WHATS] [DRENA-DEPI-LIMPELE] [2025]` |
| `dcc` | Drenagem | `7700` | `[CC] [ENG-WHATS] [DRENA-DEPI-LIMPELE] [2025]` |
| `dpcc` | Depilacao a Laser | `3720` | `[CC] [ENG-WHATS] [DRENA-DEPI-LIMPELE] [2025]` |
| `agcc` | Geral | `7424` | `[CC] [ENG-WHATS] [DRENA-DEPI-LIMPELE] [2025]` |
| `tcc` | Geral | `7424` | `[CC] [ENG-WHATS] [TATUAGEM] [2025]` |
| `dncc` | Dia dos Namorados | `8026` | `[CC] [ENG-WHATS] [DIA DOS NAMORADOS] [2025]` |
| `xcc` | Botox | `7422` | - |
| `bcc` | Blefaroplastia | `7266` | - |
| `ahcc` | Acido Hialuronico | `8202` | - |
| `becc` | Geral | `7424` | - |
| `aglcc` | Avaliacao Gratuita - Lipedema | `8332` | - |
| `cpcc` | Geral | `7424` | - |
| `ccc` | Care Carnaval | `10188` | - |
| `ingc` | Post Direcionando ao Whats | `7702` | - |
| `vicc` | Virtue | `10200` | - |
| `recc` | Resgate de orçamento | `10272` | - |

---

### Remarketing Clínica Crepaldi (origem_id: 7380)

| Código | Campanha | campanha_id | Ads |
|--------|----------|-------------|-----|
| `rcc` | Geral | `7424` | `[CC] [ENG-WHATS] [RMKT] [2025]` |

---

### Dra Natasha (origem_id: 3566)

| Código | Campanha | campanha_id | Ads |
|--------|----------|-------------|-----|
| `snt` | Soft Lift | `7316` | `[NT] [ENG-WHATS] [DRENA-DEPI-LIMPELE] [2025]` |
| `wnt` | Volnewmer | `7340` | `[NT] [ENG-WHATS] [VOLNEWMER] [2025]` |
| `bnt` | Blefaroplastia | `7266` | `[NT] [ENG-WHATS] [BLEFARO] [2025]` |
| `xnt` | Botox | `7422` | `[NT] [ENG-WHATS] [BOTOX] [2025]` |
| `mnt` | Melasma | `7472` | `[NT] [ENG-WHATS] [MELASMA] [2025]` |
| `fknt` | Face Skin Koreano | `7688` | `[NT] [ENG-WHATS] [FACE SKIN KOREANO] [2025]` |
| `rbnt` | Blefaroplastia (Remarketing) | `7266` | `[NT] [ENG-WHATS] [RMKT] [BLEFARO] [2025]` |
| `ahnt` | Rinomodelacao | `8208` | - |
| `bent` | Geral | `7424` | - |
| `sent` | Suspensao Elastica - Cuiaba + Raio | `8286` | - |
| `sentp` | Suspensao Elastica - Profissoes | `8292` | - |
| `sentc` | Suspensao Elastica - Outras Cidades | `8294` | - |
| `natnt` | Naturalidade | `8348` | - |
| `bbnt` | Bumbum | `9626` | - |

---

### Dra Kelly (origem_id: 3674)

| Código | Campanha | campanha_id | Ads |
|--------|----------|-------------|-----|
| `xk` | Botox | `7422` | - |
| `bk` | Blefaroplastia | `7266` | - |
| `tk` | Ultraforme III | `7346` | - |
| `rk` | Rinomodelacao | `8208` | - |

---

### Espaço Bela Laser (origem_id: 3574)

| Código | Campanha | campanha_id | Ads |
|--------|----------|-------------|-----|
| `vqbl` | Geral | `7424` | - |
| `drbl` | Drenagem | `7700` | - |
| `lpbl` | Limpeza de Pele | `7322` | `[BL] [ENG-WHATS] [LIMPEZA-PELE] [2025]` |
| `zfbl` | Zfield | `7478` | `[BL] [ENG-WHATS] [ZFIELD] [2025]` |
| `tcbl` | Ultraforme III | `7346` | - |
| `psbl` | Power Shape | `7352` | `[BL] [ENG-WHATS] [POWER-SHAPE] [2025]` |
| `hcbl` | Heccus | `7364` | - |
| `utbl` | Ultraforme III | `7346` | `[BL] [ENG-WHATS] [ULTRAFORMER] [2025]` |
| `utblbf` | Ultraforme III | `7346` | - |
| `depbl` | Depilacao a Laser | `3720` | `[BL] [ENG-WHATS] [DEPILACAO] [2025]` |
| `depblbf` | Depilacao a Laser | `3720` | - |
| `mbl` | Massagem Relaxante | `7420` | `[BL] [ENG-WHATS] [MASSAGEM] [2025]` |
| `inbl` | Post Direcionando ao Whats | `7702` | - |
| `depblc` | Depilação a laser folia | `10182` | - |
| `dephbl` | Depilação a Laser Homens | `10278` | - |

---

### Palavras-chave Genéricas (sem código)

| Palavras-chave | Origem | campanha_id | Campanha |
|----------------|--------|-------------|----------|
| `instagram\|insta\|ig` | Instagram - Perfil Grupo Crepaldi (3568) | `7358` | Nao veio por campanha |
| `facebook\|face\|fb` | Facebook (2138) | `7358` | Nao veio por campanha |
| `google\|pesquisei\|busquei` | Google (136) | `7358` | Nao veio por campanha |
| `indicacao\|indicou\|amiga\|amigo` | Indicação (208) | `7358` | Nao veio por campanha |
| `site\|website\|pagina` | Site (200) | `7358` | Nao veio por campanha |

---

## Como Adicionar Nova Campanha

### Passo 1: Definir os dados

1. **Código**: Sigla curta (2-5 letras) + sufixo do perfil
   - SPA: `spa` (ex: `novospa`)
   - Clínica Crepaldi: `cc` (ex: `novocc`)
   - Dra Natasha: `nt` (ex: `novont`)
   - Dra Kelly: `k` (ex: `novok`)
   - Bela Laser: `bl` (ex: `novobl`)

2. **Campanha ID**: Criar no Bitrix ou usar existente

3. **Ads**: Seguir padrão `[PERFIL] [ENG-WHATS] [SERVICO] [ANO]`

### Passo 2: Adicionar na tabela

Encontre a seção do perfil correspondente neste arquivo e adicione uma nova linha na tabela:

```markdown
| `novospa` | Nome da Nova Campanha | `9999` | `[SPA] [ENG-WHATS] [NOVO] [2025]` |
```

### Passo 3: Reiniciar o serviço

```bash
# Reiniciar para carregar o novo mapeamento (seed automático na inicialização)
docker-compose restart app
# ou
./run_local.sh
```

---

## Exemplos Práticos

### Exemplo 1: Nova campanha de Botox no SPA

Adicione na tabela da seção "SPA (origem_id: 3570)":
```markdown
| `bxspa` | Botox | `7422` | `[SPA] [ENG-WHATS] [BOTOX] [2025]` |
```

### Exemplo 2: Nova campanha na Clínica Crepaldi

Adicione na tabela da seção "Clínica Crepaldi (origem_id: 3568)":
```markdown
| `lipocc` | Lipoescultura | `8500` | `[CC] [ENG-WHATS] [LIPO] [2025]` |
```

### Exemplo 3: Nova campanha sem Ads

Se não tiver tag de Ads, use `-`:
```markdown
| `rmkbl` | Geral | `7424` | - |
```

---

## IDs de Campanhas Existentes (Referência Rápida)

| campanha_id | Nome |
|-------------|------|
| `3720` | Depilacao a Laser |
| `7266` | Blefaroplastia |
| `7300` | Day Spa de Aniversario |
| `7316` | Soft Lift |
| `7322` | Limpeza de Pele |
| `7340` | Volnewmer |
| `7346` | Ultraforme III |
| `7352` | Power Shape |
| `7358` | Nao veio por campanha |
| `7364` | Heccus |
| `7410` | Fotona |
| `7416` | Massagem Cranio Facial |
| `7418` | Massagem com Pindas |
| `7420` | Massagem Relaxante |
| `7422` | Botox |
| `7424` | Geral |
| `7472` | Melasma |
| `7478` | Zfield |
| `7688` | Face Skin Koreano |
| `7702` | Post Direcionando ao Whats |
| `7700` | Drenagem |
| `7712` | Pure Skin Ritual |
| `7718` | Chikungunya |
| `8026` | Dia dos Namorados |
| `8202` | Acido Hialuronico |
| `8214` | Tratamento de Orelha Rasgada |
| `8208` | Rinomodelacao |
| `8286` | Suspensao Elastica - Cuiaba + Raio |
| `8292` | Suspensao Elastica - Profissoes |
| `8294` | Suspensao Elastica - Outras Cidades |
| `8332` | Avaliacao Gratuita - Lipedema |
| `8348` | Naturalidade |
| `10182` | Depilação a laser folia |
| `10188` | Care Carnaval |
| `10200` | Virtue |
| `10272` | Resgate de orçamento |

---

## Campos Bitrix Utilizados

### Lead
- `UF_CRM_1692640693814` → Origem
- `UF_CRM_1729176132205` → Campanha
- `UF_CRM_1732313201238` → Ads

### Contato
- `UF_CRM_1737667443883` → Origem
- `UF_CRM_1737667479518` → Campanha
- `UF_CRM_1744924832218` → Ads

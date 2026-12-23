# Deadlines

Organizador de prazos de submissão de conferências acadêmicas em **Engenharia de Software (SE)**,
**Linguagens de Programação (PL)**, **Educação em Computação (Edu)** e das conferências apoiadas pelo
**programa do CGI.br (CGI)**.

É um site estático (um `index.html` e um `data/confs.json`) servido por nginx, pensado para deploy no
[Railway](https://railway.com). Não há banco de dados nem backend próprio: a página lê o JSON e calcula tudo
no navegador. A única parte de servidor é um repasse no nginx que envia sugestões de novos eventos para o
[ntfy](https://ntfy.sh).

---

## Sumário

- [Funcionalidades](#funcionalidades)
- [Eventos monitorados](#eventos-monitorados)
- [Como a página funciona](#como-a-página-funciona)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Formato dos dados (`data/confs.json`)](#formato-dos-dados-dataconfsjson)
- [Regras de curadoria](#regras-de-curadoria)
- [Como adicionar ou atualizar um evento](#como-adicionar-ou-atualizar-um-evento)
- [Conferir e atualizar os prazos](#conferir-e-atualizar-os-prazos)
- [Sugestões de eventos via ntfy](#sugestões-de-eventos-via-ntfy)
- [Rodar localmente](#rodar-localmente)
- [Deploy no Railway](#deploy-no-railway)
- [Variáveis de ambiente](#variáveis-de-ambiente)
- [Limitações conhecidas](#limitações-conhecidas)
- [Próximos passos](#próximos-passos)

---

## Funcionalidades

**Tabela de prazos**
- Contagem regressiva ("faltam 24 dias", "último dia", "encerrado") calculada no navegador, sempre em
  **AoE** (*Anywhere on Earth*, UTC−12): um prazo em 10/03 vale até 10/03 23:59 AoE.
- Cores por situação: verde (aberto), amarelo (14 dias ou menos), cinza (a definir), vermelho (encerrado).
- **Resumo obrigatório** em linha própria (RESUMO / ARTIGO). Enquanto o resumo ainda não passou, ele é o
  "próximo passo": fica em negrito e é por ele que a lista é ordenada.
- **Vários ciclos** (OOPSLA, ECOOP, VARIABILITY…) num único registro, com uma linha por ciclo; vale o próximo
  ciclo ainda aberto.
- **A data é um link** para o sistema de submissão (HotCRP, EasyChair, JEMS…), quando ele é conhecido e o
  prazo ainda não passou (sublinhado pontilhado).
- Linha de apoio padronizada com a **data de notificação**.
- Eventos ainda sem prazo aparecem como **a definir**, com o prazo da edição anterior como referência
  ("em 2026: 01/06/2026").

**Outras trilhas**
- Indústria, demos, NIER, educação, doctoral symposium, journal-first, artefatos etc. ficam **dentro da linha
  do evento**, num painel "+ N trilhas · K em aberto" que abre e fecha. Cada trilha tem prazo, contagem,
  link da página da trilha, link de submissão na data e "+ agenda".

**Filtros e busca**
- Área: **SE | PL | Edu | CGI**.
- Comunidade: internacionais, brasileiras ou favoritas.
- Ano da edição (gerado a partir dos dados).
- Busca por sigla, nome, local, área, nome antigo (`aka`) e nomes de trilhas.
- **Ocultar encerrados**: remove o que não tem mais nada aberto, sem mudar a ordem da lista. Se o
  *research track* fechou mas ainda há trilha aberta, o evento continua e mostra a próxima trilha aberta.

**Outros**
- **Favoritas** (★): o evento sobe para o topo com uma animação curta e a página rola até a tabela.
  Ficam salvas no `localStorage` do navegador.
- **+ agenda**: abre o Google Calendar com o prazo já preenchido (título, horário em AoE convertido para o
  fuso do usuário, descrição e link). Em eventos com resumo há dois botões: "+ resumo" e "+ artigo".
- Resumo no topo: próximo prazo, quantos estão em aberto, quantos vencem em 30 dias e quantos estão a definir.
- **Sugerir evento**: formulário no fim da página que envia um push para o mantenedor via ntfy.

---

## Eventos monitorados

| Área | Fonte | Eventos |
|---|---|---|
| **SE** | [CSIndex `se-confs.csv`](https://github.com/aserg-ufmg/CSIndex/blob/master/data/se-confs.csv) | ICSE, FSE, ASE, ISSTA, MSR, ICSME, ESEM, MODELS, SANER, RE, VARIABILITY (antiga SPLC), ICPC, ICST, iFS (antiga FASE), ICSA |
| **SE** | adicionados | CAIN, AIware, ACM CAIS, ICFEM, CIbSE, WER; brasileiros: SBES, SBCARS, SAST, SBMF, SBSC, SBSI |
| **PL** | [CSIndex `pl-confs.csv`](https://github.com/aserg-ufmg/CSIndex/blob/master/data/pl-confs.csv) | PLDI, POPL, OOPSLA, PPoPP, ICFP, ECOOP, CGO, GPCE, ESOP; brasileiro: SBLP |
| **Edu** | [CSIndex `cse-confs.csv`](https://github.com/aserg-ufmg/CSIndex/blob/master/data/cse-confs.csv) | SIGCSE TS, ITiCSE, ICER; brasileiro: CBIE |
| **CGI** | [cgi.gustavopinto.org](https://cgi.gustavopinto.org/) | IJCAI, SIGMOD, SIGIR, ICML, ICWE, Deep Learning Indaba, ISWC, NeurIPS, TheWebConf, CHI, KHIPU, FAccT, WSDM |

Os periódicos que aparecem nos CSVs do CSIndex (TSE, TOSEM, TOPLAS, TOCE etc.) ficam de fora: o foco são
prazos de conferências.

---

## Como a página funciona

```
navegador ──GET /──────────────▶ nginx ──▶ index.html
          ──GET /data/confs.json▶ nginx ──▶ data/confs.json   (Cache-Control: no-cache)
          ──POST /api/suggest───▶ nginx ──▶ https://ntfy.sh/<NTFY_TOPIC>   (push no celular)
```

1. `index.html` busca `data/confs.json` e monta a tabela no navegador.
2. Para cada evento calcula o **status** (aberto, ≤ 14 dias, a definir ou encerrado) a partir do próximo passo:
   o resumo, se ainda não passou; senão o artigo; com ciclos, o próximo ciclo aberto.
3. A **ordem** é fixa e não depende dos filtros: abertos pelo próximo prazo → a definir (pelo mês do prazo
   anterior) → encerrados (mais recente primeiro). Favoritas vêm antes, mantendo essa ordem entre si.
4. A contagem é recalculada a cada hora enquanto a página estiver aberta.

Nada é enviado ao servidor além da sugestão de evento: favoritas e filtros ficam só no navegador.

---

## Estrutura do repositório

```
.
├── index.html            # Página completa: HTML, CSS e JavaScript (sem build, sem dependências)
├── data/
│   └── confs.json        # Todos os eventos, prazos, trilhas e links: é aqui que se atualiza
├── src/deadlines/        # Verificador de prazos em Python (não vai para a imagem Docker)
│   ├── cli.py            # Linha de comando e relatório
│   ├── verificador.py    # Compara cada prazo salvo com o publicado
│   ├── propostas.py      # Decide o que pode ser gravado sem revisão
│   ├── researchr.py      # Lê as páginas /dates do researchr
│   ├── paginas.py        # Downloads e Chrome para páginas com JavaScript
│   └── datas.py          # Reconhece datas em português e inglês
├── tests/                # Testes do verificador e validação do confs.json (sem internet)
├── pyproject.toml        # Pacote, dependências e configuração de testes e lint
├── Makefile              # Atalhos: instalar, verificar, testar, lint, site
├── Dockerfile            # nginx:alpine servindo index.html e data/
├── nginx.conf.template   # Porta via $PORT, /health, cache de /data e repasse /api/suggest → ntfy
├── railway.toml          # Build pelo Dockerfile e healthcheck em /health
├── .dockerignore
└── .gitignore
```

A única dependência externa da página são as fontes Inter e Space Grotesk do Google Fonts.

---

## Formato dos dados (`data/confs.json`)

```json
{
  "updated": "2026-12-14",
  "events": [ { ... }, { ... } ]
}
```

`updated` aparece no rodapé da tabela ("Dados atualizados em …"): atualize-o a cada revisão.

### Campos de um evento

| Campo | Obrigatório | Descrição |
|---|---|---|
| `acronym` | sim | Sigla **atual** do evento (ver [regras](#regras-de-curadoria)). |
| `year` | sim | Ano da edição (não do prazo: o prazo do ICSE 2028 é em 2027). |
| `name` | sim | Nome oficial com o número da edição, quando conhecido (ex.: `49th IEEE/ACM International Conference on Software Engineering`). Sem notas ou explicações. |
| `url` | sim | Site da edição. |
| `area` | sim | `SE`, `PL`, `Edu` ou `CGI`. |
| `group` | sim | `intl` ou `br` (eventos brasileiros recebem o selo **BR**). |
| `deadline` | sim | Prazo do artigo completo (`AAAA-MM-DD`, AoE) ou `null` se ainda não divulgado. Com `cycles`, use o prazo do último ciclo. |
| `abstract` | não | Prazo do resumo/registro obrigatório, quando anterior ao artigo. |
| `notification` | não | Data de notificação aos autores. |
| `cycles` | não | Lista de ciclos: `[{ "label": "1º ciclo", "deadline": "…", "notification": "…" }]`. |
| `deadline_label` | não | Rótulo do prazo quando não é "artigo" (ex.: `inscrição`, `1º ciclo`, `últ. ciclo`). |
| `previous_deadline` | não | Prazo da edição anterior, mostrado quando `deadline` é `null`. |
| `submission_url` | não | Link direto do sistema de submissão. Só use links lidos em página oficial. |
| `start`, `end` | não | Datas do evento (`AAAA-MM-DD`). |
| `dates_text` | não | Datas aproximadas quando não há dia exato (ex.: `julho de 2027`). |
| `location` | não | `Cidade, País` em português; no Brasil, `Cidade, UF`. |
| `aka` | não | Nome antigo (ex.: `SPLC`, `FASE`, `SIGCSE`); usado só na busca. |
| `target` | não | `true` para o selo **alvo** (eventos mais próximos do projeto CGI.br). |
| `csindex` | não | `true` se o evento está numa lista do CSIndex (informativo). |
| `source` | não | Página onde os dados foram conferidos. |
| `tracks` | não | Outras trilhas (ver abaixo). |

### Campos de uma trilha (`tracks`)

| Campo | Descrição |
|---|---|
| `track` | Nome curto (ex.: `Industry (SEIP)`, `NIER`, `Doctoral Symposium`). |
| `deadline` | Prazo (`AAAA-MM-DD`) ou `null` se a definir. |
| `abstract` | Prazo do resumo, se houver. |
| `notification` | Data de notificação aos autores, se divulgada. |
| `url` | Página da trilha. |
| `submission_url` | Link de submissão da trilha. |

### Exemplos

Evento com resumo, trilhas e link de submissão:

```json
{
  "acronym": "ICSME",
  "year": 2027,
  "area": "SE",
  "group": "intl",
  "name": "43rd IEEE International Conference on Software Maintenance and Evolution",
  "url": "https://conf.researchr.org/home/icsme-2027",
  "deadline": "2027-02-26",
  "abstract": "2027-02-19",
  "notification": "2027-05-25",
  "start": "2027-09-07",
  "end": "2027-09-11",
  "location": "Toronto, Canadá",
  "tracks": [
    {
      "track": "Registered Reports",
      "deadline": "2027-04-28",
      "url": "https://conf.researchr.org/track/icsme-2027/icsme-2027-registered-reports",
      "submission_url": "https://easychair.org/my/conference?conf=icsme2027rr"
    }
  ]
}
```

Evento com dois ciclos (um único registro):

```json
{
  "acronym": "VARIABILITY",
  "aka": "SPLC",
  "year": 2027,
  "area": "SE",
  "group": "intl",
  "name": "International Conference on Software and Systems Reuse, Product Lines, and Configuration",
  "url": "https://conf.researchr.org/home/variability-2027",
  "deadline": "2027-04-02",
  "cycles": [
    { "label": "1º ciclo", "deadline": "2027-01-07", "notification": "2027-03-01" },
    { "label": "2º ciclo", "deadline": "2027-04-02", "notification": "2027-06-01" }
  ],
  "submission_url": "https://easychair.org/conferences/?conf=variability2027"
}
```

Evento ainda sem prazo:

```json
{
  "acronym": "SBCARS",
  "year": 2027,
  "area": "SE",
  "group": "br",
  "name": "21º Simpósio Brasileiro de Componentes, Arquiteturas e Reutilização de Software",
  "url": "https://cbsoft.sbc.org.br/2027/",
  "deadline": null,
  "previous_deadline": "2026-06-26",
  "start": "2027-09-27",
  "end": "2027-10-01",
  "location": "Belo Horizonte, MG"
}
```

---

## Regras de curadoria

1. **Nome atual do evento.** Se a conferência mudou de nome ou se fundiu, use o nome atual em `acronym`
   (VARIABILITY, não SPLC; iFS, não FASE; SIGCSE TS, não SIGCSE) e guarde o antigo em `aka`.
2. **Um registro por edição.** Ciclos vão em `cycles` e outras trilhas em `tracks`, nunca como linhas separadas.
3. **Prazo principal = artigo completo do research track.** Resumo/registro obrigatório vai em `abstract`.
4. **Datas em AoE**, no formato `AAAA-MM-DD`. Se o site informar outro fuso, prefira não ajustar a data e
   confira o horário antes de submeter.
5. **Prazo prorrogado**: atualize `deadline` (e `abstract`) para a nova data.
6. **Edição seguinte sem datas**: `deadline: null` e o prazo da edição anterior em `previous_deadline`.
7. **Links só de páginas oficiais.** Não monte URLs por padrão (ex.: `evento2027.hotcrp.com`): se o site
   não publicou o link, deixe sem `submission_url`.
8. **Nome limpo.** `name` tem só o nome oficial e a edição, sem notas ("antiga…", "prorrogado" etc.).
9. **Trilhas**: inclua trilhas de submissão (indústria, demos, NIER, educação, doctoral, journal-first,
   artefatos, registered reports…). Workshops, tutoriais, minicursos e prêmios ficam de fora.
10. **Conferências, não periódicos.**

---

## Como adicionar ou atualizar um evento

1. Abra a página **Important Dates** da edição. Para eventos no researchr, ela fica em
   `https://conf.researchr.org/dates/<evento>-<ano>` e lista todas as trilhas.
2. Encontre o link de submissão no *Call for Papers* de cada trilha.
3. Edite `data/confs.json` seguindo o [formato](#formato-dos-dados-dataconfsjson) e as [regras](#regras-de-curadoria).
4. Atualize `updated`.
5. Confira se o JSON é válido e se as datas batem com o site: `make testar` e
   `.venv/bin/deadlines-verificar SIGLA`.
6. Veja o resultado localmente (`make site`) e faça o commit. O Railway publica sozinho a
   partir da branch `main`.

Algumas páginas (como as do SBSI e da SBC) são montadas por JavaScript e aparecem vazias para ferramentas de
download simples. Para ler o conteúdo delas, use um navegador ou o Chrome headless:

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new \
  --virtual-time-budget=10000 --dump-dom https://sbsi.sbc.org.br/2027/ > pagina.html
```

---

## Conferir e atualizar os prazos

**Requisitos:** Python 3.10 ou mais novo, `make` e, para as páginas montadas por JavaScript (SBC, CBSoft), o Google
Chrome ou o Chromium. Sem o Chrome, esses eventos saem como "conferir à mão".

```bash
make atualizar          # confere tudo e grava as mudanças seguras no JSON
make verificar          # só confere os próximos 60 dias, sem gravar
make verificar-tudo     # só confere tudo, inclusive o que está "a definir"
make testar             # testes, sem internet
make lint               # análise do código com o ruff
```

O primeiro comando cria o ambiente virtual em `.venv` e instala o pacote com as ferramentas de desenvolvimento
(pytest e ruff). O verificador em si só usa a biblioteca padrão. Para as demais opções, chame o comando direto:

```bash
.venv/bin/deadlines-verificar ICSE SBES    # só essas siglas
.venv/bin/deadlines-verificar --dias 30    # outra janela
.venv/bin/deadlines-verificar -v           # mostra as páginas abertas no Chrome e o tempo
```

Sem `make`: `python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'`.

**Rotina:** rode `make atualizar`, revise com `git diff data/confs.json`, corrija à mão o que sobrar na lista e faça o
commit. São conferidos prazo, resumo e notificação dos eventos, ciclos e trilhas.

Só é gravado sozinho o que vem da tabela `/dates/` do researchr, com a trilha identificada e uma única leitura
possível. Rodadas múltiplas, mudanças de mais de 90 dias e todos os outros sites viram sugestão, porque ali uma data
pode ser confundida com a de outra trilha.

O comando sai com 0 se está tudo certo, 1 se há algo a revisar e 2 em erro de uso. O resultado vem em grupos:

- **GRAVADO**: o que `make atualizar` escreveu no JSON.
- **REVISAR**: a data salva não está mais no site (provável prorrogação); mostra o que o site diz agora.
- **NOVO**: prazo publicado para um evento ou trilha "a definir", ou resumo ou notificação que falta no JSON.
- **CONFERIR À MÃO**: o site não abriu ou não tem datas legíveis.
- **OK**: a data salva continua no site, com o trecho em que ela aparece.

Nos eventos do researchr a comparação é por trilha, pela página `/dates/`. Nos demais, "OK" quer dizer que a data
aparece em alguma página oficial: na dúvida, leia o trecho mostrado. Para que funcione bem, `source` deve apontar
para a página oficial com as datas da edição.

---

## Sugestões de eventos via ntfy

O formulário **Sugerir evento** no fim da página manda o texto ("Evento: …", "Site: …") para `/api/suggest`.
O nginx repassa ao ntfy, que entrega um push com o título "SE Deadlines: novo evento sugerido".

**Configurar**
1. Instale o app **ntfy** (Android/iOS, gratuito) no celular.
2. Assine um tópico **difícil de adivinhar**, por exemplo `se-deadlines-8f3k2q9x`. No ntfy.sh qualquer pessoa
   que souber o nome do tópico pode ler e publicar nele.
3. No Railway, defina a variável `NTFY_TOPIC` com esse nome.

**Proteções**
- O tópico fica só no servidor e nunca aparece no JavaScript da página.
- Só `POST` é aceito (`GET` responde 403).
- Limite de **3 envios por minuto por IP** (`429` ao exceder), corpo de no máximo 2 KB.
- Os **cabeçalhos e a query string do visitante são descartados**: o ntfy aceita parâmetros como `Email`,
  `Attach` e `Click`, que poderiam ser usados para disparar e-mails ou anexos.
- Campo-isca contra robôs e checagem de duplicata (se a sigla já está na lista, nada é enviado).

**Observações**
- O ntfy.sh guarda as mensagens por cerca de 12 horas; o push é o único registro da sugestão.
- Rodando com `python3 -m http.server`, o formulário mostra erro (esse servidor não aceita `POST`).
  Para testar o envio, use a imagem Docker.

---

## Rodar localmente

**Só a página** (sem o formulário de sugestões):

```bash
python3 -m http.server 8080
# abra http://localhost:8080
```

Abra pelo servidor, não pelo arquivo: aberto como `file://`, o navegador bloqueia a leitura de
`data/confs.json` e a tabela fica vazia.

**Igual à produção** (nginx + repasse para o ntfy):

```bash
docker build -t deadlines .
docker run --rm -p 8080:8080 -e NTFY_TOPIC=seu-topico deadlines
# http://localhost:8080 e http://localhost:8080/health
```

Teste rápido do repasse:

```bash
curl -X POST --data 'Evento: TESTE' http://localhost:8080/api/suggest   # 200 e push no ntfy
curl -i http://localhost:8080/api/suggest                               # 403
```

---

## Deploy no Railway

1. No [Railway](https://railway.com), crie um projeto a partir deste repositório do GitHub.
2. O `railway.toml` aponta para o `Dockerfile`; o build e o healthcheck em `/health` são automáticos.
3. Defina as [variáveis de ambiente](#variáveis-de-ambiente) (pelo menos `NTFY_TOPIC`).
4. Gere um domínio público em *Settings → Networking*.
5. A cada push na `main`, o Railway reconstrói e publica.

O Railway injeta `PORT`; o template do nginx usa essa variável. O `nginx:alpine` aplica `envsubst` aos
arquivos em `/etc/nginx/templates/` na inicialização.

---

## Variáveis de ambiente

| Variável | Padrão | Descrição |
|---|---|---|
| `PORT` | `8080` | Porta do nginx (o Railway define automaticamente). |
| `NTFY_TOPIC` | `defina-o-topico` | Tópico do ntfy que recebe as sugestões. **Defina no Railway.** |
| `NTFY_URL` | `https://ntfy.sh` | Servidor ntfy (troque se usar um servidor próprio). |
| `NTFY_HOST` | `ntfy.sh` | Host do servidor ntfy (cabeçalho `Host` do repasse). |

---

## Limitações conhecidas

- **Atualização manual.** Os prazos mudam (prorrogações, novas edições, links de submissão) e hoje precisam
  de uma rodada de `make atualizar`; fora do researchr, a correção em `data/confs.json` é manual.
- **Favoritas por navegador.** Ficam no `localStorage`: não acompanham o usuário em outro navegador ou
  dispositivo e somem se os dados do site forem apagados. A chave é sigla + ano, então a edição seguinte
  começa sem estrela.
- **"+ agenda" é uma cópia.** O evento criado no Google Calendar não acompanha prorrogações.
- **Fuso dos eventos brasileiros.** Alguns sites não informam o fuso do prazo; a página trata todos como AoE.
- **Uma área por evento.** Um evento que esteja em duas listas (por exemplo, SE e CGI) precisaria de suporte
  a várias áreas.

---

## Próximos passos

- **Atualização automática**: um GitHub Action semanal que roda `make atualizar` e abre um pull
  request com o que mudou.
- **Assinatura de calendário (`.ics`)**: feeds por área, comunidade ou evento, que o Google/Apple/Outlook
  atualizam sozinhos quando um prazo muda (resolve a limitação do "+ agenda").
- **Notificações no celular**: Web Push a partir das favoritas, ou um canal no Telegram com lembretes
  (7 dias e 1 dia antes) e avisos de prorrogação.

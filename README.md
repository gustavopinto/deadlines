# Deadlines

Organizador de prazos de submissão de conferências de Engenharia de Software (SE), Linguagens de Programação (PL) e Educação em Computação (Edu).

SE:
as do [CSIndex](https://github.com/aserg-ufmg/CSIndex/blob/master/data/se-confs.csv)
(ICSE, FSE, ASE, ISSTA, MSR, ICSME, ESEM, MODELS, SANER, RE, SPLC, ICPC, ICST, FASE, ICSA),
mais CAIN, AIware, ACM CAIS, ICFEM, CIbSE e os eventos brasileiros SBES, SBCARS, SAST, SBMF, SBSC e SBSI.
PL ([pl-confs.csv](https://github.com/aserg-ufmg/CSIndex/blob/master/data/pl-confs.csv)): PLDI, POPL, OOPSLA, PPoPP, ICFP, ECOOP, CGO, GPCE, ESOP e SBLP.
Edu ([cse-confs.csv](https://github.com/aserg-ufmg/CSIndex/blob/master/data/cse-confs.csv)): SIGCSE TS, ITiCSE e ICER, mais o CBIE.
CGI ([cgi.gustavopinto.org](https://cgi.gustavopinto.org/)): IJCAI, SIGMOD, SIGIR, ICML, ICWE, Deep Learning Indaba, ISWC, NeurIPS, TheWebConf, CHI, KHIPU, FAccT e WSDM.

Site estático (HTML + JS) servido por nginx, com:
- contagem regressiva em AoE (UTC−12), recalculada no navegador;
- filtros por comunidade (internacional/brasileira), ano, busca e "ocultar encerrados";
- favoritas (salvas no `localStorage`);
- botão "+ agenda" que abre o Google Calendar com o prazo preenchido;
- outras trilhas (indústria, demos, educação…) e link direto de submissão.

## Estrutura

```
.
├── index.html            # Página e lógica (renderiza data/confs.json)
├── data/confs.json       # Os prazos: edite aqui
├── Dockerfile            # nginx:alpine servindo o site
├── nginx.conf.template   # Porta via $PORT, /health
└── railway.toml          # Configuração de deploy no Railway
```

## Atualizar prazos

Edite `data/confs.json`. Cada edição é um objeto:

| campo | descrição |
|---|---|
| `acronym`, `year` | sigla e ano da edição |
| `cycle` | opcional, para eventos com mais de um ciclo |
| `area` | `SE`, `PL`, `Edu` ou `CGI` |
| `group` | `intl` ou `br` |
| `csindex` | `true` se está no `se-confs.csv` |
| `name`, `url` | nome completo e site da edição |
| `deadline` | prazo do artigo completo (`AAAA-MM-DD`) ou `null` se a definir |
| `abstract`, `notification` | opcionais |
| `previous_deadline` | prazo da edição anterior, mostrado quando `deadline` é `null` |
| `start`, `end`, `location` | datas e local do evento |
| `source` | fonte consultada |
| `deadline_label` | rótulo do prazo quando não é "artigo" (ex.: `inscrição`, `1º ciclo`) |
| `dates_text` | datas aproximadas do evento quando não há dia exato (ex.: `julho de 2027`) |
| `target` | `true` para marcar como "alvo" (lista do CGI) |
| `aka` | nome antigo do evento (ex.: `SPLC` para VARIABILITY), usado na busca |
| `cycles` | opcional: `[{label, deadline, notification}]` para eventos com vários ciclos (um único registro) |
| `submission_url` | link direto do sistema de submissão (HotCRP, EasyChair…) |
| `tracks` | outras trilhas: `[{track, deadline, abstract, url, submission_url}]`, mostradas dentro do evento |

Regra de nomes: use sempre o nome atual do evento (ex.: VARIABILITY, não SPLC; iFS, não FASE) e guarde o antigo em `aka`.

Atualize também `updated` no topo do arquivo.

## Sugestões de eventos (ntfy)

O formulário no fim da página envia a sugestão para `/api/suggest`. O nginx repassa o texto ao
[ntfy](https://ntfy.sh), que manda um push para o seu celular. O tópico fica só no servidor.
Os cabeçalhos e a query string do visitante são descartados, e há um limite de 3 envios por minuto por IP.

1. Instale o app ntfy no celular e assine um tópico difícil de adivinhar (ex.: `se-deadlines-8f3k2q9x`).
2. No Railway, defina a variável `NTFY_TOPIC` com esse nome.
   Se usar um servidor ntfy próprio, defina também `NTFY_URL` e `NTFY_HOST`.

## Rodar localmente

```bash
python3 -m http.server 8080
# ou, igual ao Railway:
docker build -t se-deadlines . && docker run -p 8080:8080 -e NTFY_TOPIC=seu-topico se-deadlines
```

## Deploy no Railway

1. Suba este diretório para um repositório Git.
2. No [Railway](https://railway.com), crie um projeto a partir do repositório.
3. O `railway.toml` aponta para o `Dockerfile`; build e healthcheck (`/health`) são automáticos.
4. O Railway injeta `PORT`, usado pelo `nginx.conf.template`.

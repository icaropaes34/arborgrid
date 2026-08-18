# ArborGrid AI — MVP de Foz do Iguaçu

> **VERSÃO 4.3 — PRONTA PARA NUVEM.** Este pacote inclui 44.486 coordenadas PS de
> Foz do Iguaçu em `data/pontos_suporte_foz.csv`. O antigo fallback de oito
> pontos fictícios foi removido: se a base não estiver presente, o app mostra um
> erro claro e para, em vez de abrir silenciosamente a demonstração antiga. Sob
> vento acima de 50 km/h, pontos entre 2 m e 5 m passam para alerta preventivo.

Painel Streamlit para priorizar inspeções de vegetação próxima à rede elétrica de
distribuição. O MVP combina distância copa–condutor, contexto de espécie, clima
atual ou simulado e capacidade solar associada.

## Obter um link público

O projeto está preparado para o Streamlit Community Cloud. Publique os arquivos em
um repositório GitHub, selecione `app.py` como arquivo principal e receba um endereço
terminado em `.streamlit.app`. O procedimento completo está em
[`DEPLOY_STREAMLIT_CLOUD.md`](DEPLOY_STREAMLIT_CLOUD.md).

Antes do upload, execute `py scripts\predeploy_check.py` no PowerShell. Nunca envie
uma chave real ao GitHub; cadastre uma chave nova diretamente em **Advanced settings
> Secrets** no painel da hospedagem. Os comandos estão reunidos em
[`COMANDOS_POWERSHELL.md`](COMANDOS_POWERSHELL.md).

```mermaid
flowchart LR
    A[44.486 pontos PS reais] --> B[Piloto de 500 pontos]
    C[Clima ou simulação] --> D[Regra de risco]
    B --> D
    D --> E[Mapa agrupado e fila]
    D --> F[GD simulada ameaçada]
```

> A localização e o identificador dos 44.486 pontos PS são provenientes do recorte
> de Foz do arquivo `Todos_PS_GEO.csv`. Espécie, LiDAR e potência de GD permanecem
> **simulados** no piloto de 500 pontos.

## O que já funciona

- clima atual do OpenWeatherMap por latitude/longitude de Foz;
- fallback **climático** explícito quando a chave ou a API não estiver disponível;
- simulação de tempestade de 0 a 120 km/h para a apresentação;
- faixa preventiva de tempestade ajustável, com valor inicial de 5 m;
- recorte validado com 44.486 coordenadas únicas de Foz do Iguaçu;
- camada agrupada rápida com opções de 1.000, 5.000 ou todos os pontos;
- piloto determinístico de 500 pontos, repetível entre execuções;
- upload e validação de CSV de ativos reais autorizados;
- regra determinística de risco e soma dinâmica de geração distribuída ameaçada;
- mapa Folium com raios vermelhos, laranjas e verdes;
- filtros, tabela operacional e download da priorização;
- testes automatizados para os limites de risco e a qualidade dos dados.

Neste MVP, coordenadas e IDs PS são reais. LiDAR, classificação de espécie e GD
entram como **atributos simulados e claramente rotulados**. O código não transforma
uma nuvem `.las/.laz` nem uma imagem Sentinel-2 bruta. Essa separação mantém a
demonstração funcional e evita afirmar que um pipeline científico ainda não validado
já está em produção.

## Verdade dos dados

| Campo | Situação no piloto padrão |
|---|---|
| Identificador PS | Real, fornecido no CSV georreferenciado |
| Latitude e longitude | Reais, recortadas pelo código IBGE 4108304 |
| Município | Real |
| Espécie | Simulada deterministicamente |
| Distância LiDAR | Simulada deterministicamente |
| Energia solar associada | Simulada deterministicamente |
| Vento e condição | OpenWeatherMap ou fallback/simulação do júri |
| Classe de risco | Calculada pela regra do MVP |

## Executar localmente

Requer Python 3.10 ou superior.

### Windows PowerShell — procedimento recomendado

1. Feche qualquer Streamlit antigo pressionando `Ctrl+C` em cada terminal aberto.
2. Extraia o ZIP novo em uma pasta nova. Não copie somente o `app.py` para a pasta
   antiga, porque a base real fica dentro da subpasta `data`.
3. Abra a pasta extraída e confirme que ela contém `app.py`, `requirements.txt`,
   `VERSION.txt` e a pasta `data`.
4. Clique na barra de endereço do Explorador de Arquivos, digite `powershell` e
   pressione Enter. O terminal será aberto na pasta correta.
5. Execute, uma linha por vez:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8503
```

6. Abra `http://localhost:8503` no navegador. A porta 8503 evita que uma aba ou
   processo antigo na porta padrão 8501 seja confundido com esta versão.

Não é necessário ativar o ambiente virtual quando os comandos usam explicitamente
`.\.venv\Scripts\python.exe`.

### Como confirmar que a versão correta abriu

Na tela devem aparecer estes três sinais:

- faixa verde com **VERSÃO 4.3 — PRONTA PARA NUVEM · 44.486 COORDENADAS PS**;
- aviso **BASE PS REAL CARREGADA: 44.486 coordenadas únicas**;
- KPI **Pontos PS em Foz: 44.486**, além dos pontos azuis agrupados no mapa.

No terminal, estes comandos também devem localizar a versão e o CSV real:

```powershell
Get-Location
Get-Item .\data\pontos_suporte_foz.csv
Select-String -Path .\app.py -Pattern "VERSÃO 4.3"
Get-Content .\VERSION.txt
```

Se o primeiro comando mostrar outra pasta, encerre com `Ctrl+C`, abra o PowerShell
pela pasta extraída correta e repita o comando do Streamlit.

### Linux ou macOS

```bash
cd arborgrid_foz_mvp
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

No Windows PowerShell, ative o ambiente com:

```powershell
.venv\Scripts\Activate.ps1
```

O app funciona imediatamente com a base híbrida de Foz. Para ativar o clima ao vivo,
crie uma conta no OpenWeatherMap. Para uma demonstração local, basta colar a
chave no campo mascarado **Chave OpenWeatherMap** da barra lateral. Ela permanece
somente na sessão atual e não é incluída nos downloads.

Para uma implantação persistente, prefira uma destas opções:

```bash
export OPENWEATHER_API_KEY="sua_chave"
streamlit run app.py
```

ou copie `.streamlit/secrets.toml.example` para `.streamlit/secrets.toml` e preencha
a chave. O arquivo real de segredo já está ignorado pelo Git.

Nunca grave a chave diretamente em `app.py`, não a envie ao GitHub e não a inclua
em capturas de tela. Se uma chave for publicada em chat, apresentação ou repositório,
revogue-a no provedor e gere uma nova.

## Base georreferenciada incluída

O arquivo `data/pontos_suporte_foz.csv` tem 44.486 registros e aproximadamente
4,4 MB. Ele foi derivado do CSV original de 245 MB, convertendo a vírgula decimal
para ponto e mantendo os identificadores como texto.

Para reconstruir o recorte a partir do arquivo original:

```bash
python scripts/build_foz_assets.py --input caminho/Todos_PS_GEO.csv
```

O script processa a fonte em blocos, seleciona o código IBGE `4108304`, verifica
campos vazios, IDs duplicados, coordenadas duplicadas e limites geográficos, e gera
também um arquivo de metadados com hash da fonte.

Por desempenho, o mapa mostra 5.000 pontos azuis por padrão usando agrupamento
rápido. O usuário pode escolher 1.000 ou os 44.486 pontos na barra lateral. Os raios
coloridos pertencem apenas ao piloto de risco de 500 pontos.

## Substituir a simulação por dados de campo

Use **Baixar modelo de CSV** no painel. Cada linha representa um ponto/ativo:

| Coluna | Obrigatória | Exemplo | Origem recomendada |
|---|---:|---|---|
| Ativo | Sim | FI-P-0001 | cadastro autorizado |
| Latitude | Sim | -25.516300 | GNSS/GPS revisado |
| Longitude | Sim | -54.585400 | GNSS/GPS revisado |
| Espécie | Sim | Eucalipto | inventário ou classificação validada |
| Distância LiDAR (m) | Sim | 0.80 | nuvem de pontos/medição de campo |
| Energia Solar (kW) | Sim | 150 | associação autorizada com GD |
| Município | Não | Foz do Iguaçu | cadastro |
| Alimentador | Não | AL-01 | cadastro autorizado da rede |
| Fonte dos Dados | Não | Vistoria 2026-08-18 | rastreabilidade |
| Data da Inspeção | Não | 2026-08-18 | rastreabilidade |

Não use identificadores ou topologia sensível da distribuidora sem autorização.
Para o hackathon, valide em campo de 10 a 30 pontos do piloto. Substitua os atributos
simulados gradualmente, mantendo a origem registrada em cada linha.

## Regra do MVP

| Estado | Condição |
|---|---|
| Risco Crítico | vento/rajada > 50 km/h **e** distância < 2,0 m |
| Alerta Preventivo de poda | distância < 2,0 m sem a combinação crítica |
| Alerta Preventivo de tempestade | vento/rajada > 50 km/h **e** 2,0 m ≤ distância < faixa configurada, inicialmente 5,0 m |
| Estável | demais casos |

O limite superior preventivo pode ser ajustado entre 2 m e 10 m na barra lateral.
Ele representa uma faixa de projeção ou oscilação potencial da copa, não uma norma
técnica. Todos os limites são hipóteses de produto para a prova de conceito. Antes
do uso operacional, devem ser calibrados por engenharia da distribuidora, segurança,
arborização, espécie, direção do vento e histórico local de ocorrências.

## Plano realista para as próximas 72 horas

### Dia 1 — produto funcionando e escopo fechado

1. Execute o app e cole uma chave nova no campo mascarado do OpenWeatherMap.
2. Escolha um corredor/alimentador piloto em Foz com um responsável técnico.
3. Escolha 10 a 30 pontos PS do piloto e registre quais serão revisados.
4. Tire capturas dos estados estável, preventivo e tempestade extrema.

### Dia 2 — evidência técnica

1. Colete foto, espécie provável e distância para os pontos já georreferenciados.
2. Documente como o LiDAR produz a menor distância entre copa e condutor.
3. Se houver imagem Sentinel-2, mostre uma cena L2A e as bandas Red-Edge como
   evidência do pipeline; não afirme classificação automática sem validação de campo.
4. Valide pelo menos cinco resultados com um especialista e anote falsos positivos.

### Dia 3 — entrega e apresentação

1. Rode `python -m unittest discover -s tests -v` e teste o app em outro computador.
2. Publique no Streamlit Community Cloud ou ambiente escolhido.
3. Ensaiar uma demo de 90 segundos: cenário calmo → tempestade → lista priorizada.
4. Leve um vídeo ou capturas de tela como plano B para falha de internet.

## O que falta para produção

- topologia dos segmentos de média/baixa tensão e alimentadores;
- LiDAR aerotransportado, móvel ou de drone com referência dos condutores;
- pipeline Sentinel-2 L2A com amostras locais rotuladas e métricas de confiança;
- previsão espacial de rajadas, chuva e saturação do solo, não apenas clima no centro;
- histórico de interrupções para calibrar probabilidade e custo esperado;
- autenticação, banco geoespacial, logs, monitoramento e revisão humana;
- integração com ordem de serviço e regras de segurança da concessionária.

Fontes públicas úteis para essa evolução:

- [ANEEL — Base de Dados Geográfica da Distribuidora (BDGD)](https://dadosabertos.aneel.gov.br/dataset/base-de-dados-geografica-da-distribuidora-bdgd)
- [ANEEL — empreendimentos de micro e minigeração distribuída](https://dadosabertos.aneel.gov.br/dataset/relacao-de-empreendimentos-de-geracao-distribuida)
- [Copernicus Data Space — APIs e Sentinel](https://documentation.dataspace.copernicus.eu/APIs.html)
- [SIMEPAR — modelos numéricos](https://www.simepar.br/simepar/modelos_numericos)
- [IAT Paraná — geodados](https://www.iat.pr.gov.br/Pagina/Geodados-Aplicacoes)
- [Copel — poda ou erradicação de árvores](https://www.copel.com/site/copel-distribuicao/poda-ou-erradicacao-de-arvores/)

## Roteiro de demonstração

1. Abra com o mapa e diga: “Hoje a distribuidora reage a milhares de pontos; nós
   transformamos satélite, LiDAR e clima em uma fila explicável de inspeção.”
2. Mostre os pontos PS azuis e explique que são coordenadas reais de Foz.
3. Mostre um raio laranja com menos de 2 m e deixe claro que o risco é simulado.
4. Ative **Modo Tempestade Extrema** e coloque 80 km/h.
5. Mostre 115 pontos críticos, 151 alertas preventivos e 4.010 kW simulados de
   capacidade solar ameaçada.
6. Termine na tabela: “A entrega não é só um mapa; é a próxima ação de campo,
   ordenada por risco e impacto energético.”

O sistema apoia decisão. Ele não autoriza poda, intervenção em rede energizada nem
substitui inspeção técnica e procedimentos da concessionária.

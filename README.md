# Estimativa de preço de apartamentos em São Paulo

**Demo online:** https://iasmiin.github.io/preco-justo-sp/

**Estudo passo a passo:** [estudo.ipynb](estudo.ipynb), um notebook que refaz o treino célula por célula e explica cada decisão.
[![Abrir no Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/iasmiin/preco-justo-sp/blob/main/estudo.ipynb)

Modelo de Machine Learning que estima o **aluguel** ou o **preço de venda** de um apartamento em São Paulo e diz se um anúncio está **abaixo, dentro ou acima do mercado**. Ele foi treinado com mais de 13 mil anúncios reais e roda inteiro no navegador, sem servidor.

## O problema

Em um marketplace de imóveis, quem anuncia precisa saber quanto pedir, e quem procura precisa saber se o preço faz sentido. Hoje a referência mais comum é multiplicar a área pelo preço médio do m² no bairro. Este projeto testa quanto um modelo de ML melhora essa conta.

## Resultados

Avaliação em 20% dos anúncios, separados antes do treino:

**Venda** (4.940 treino / 1.235 teste)

| Método | Erro médio | Erro mediano | Acerta ±15% | R² |
|---|---:|---:|---:|---:|
| Mediana da cidade (R$/m² × área) | R$ 187.024 | 25,0% | 29% | 0,58 |
| Mediana do bairro (R$/m² × área) | R$ 114.831 | 13,1% | 55% | 0,83 |
| Regressão linear | R$ 98.625 | 12,2% | 59% | 0,88 |
| **Gradient Boosting (final)** | **R$ 89.770** | **11,0%** | **62%** | **0,90** |

**Aluguel** (5.498 treino / 1.375 teste)

| Método | Erro médio | Erro mediano | Acerta ±15% | R² |
|---|---:|---:|---:|---:|
| Mediana da cidade (R$/m² × área) | R$ 1.145 | 28,6% | 26% | 0,47 |
| Mediana do bairro (R$/m² × área) | R$ 842 | 20,7% | 38% | 0,73 |
| Regressão linear | R$ 728 | 17,4% | 44% | 0,71 |
| **Gradient Boosting (final)** | **R$ 697** | **16,3%** | **46%** | **0,73** |

**Principais conclusões:**
- Na venda, o modelo erra **22% menos em reais** que o "método do corretor" (mediana do m² no bairro). Ele acerta dentro de ±15% em 62% dos casos.
- O aluguel é mais difícil de prever: varia muito com fatores que o dataset não tem, como andar, conservação e mobília. Mesmo assim, o erro médio cai 17% em relação à mediana do bairro.
- A área e o bairro explicam a maior parte do preço. Vagas, piscina e suítes vêm depois.

## Como funciona

1. **Limpeza:** remove duplicatas, áreas fora de 15 a 600 m² e anúncios com R$/m² nos 1% extremos (erros de digitação). De 13.640 linhas, sobram 13.048.
2. **Bairro como número:** cada um dos 96 bairros vira o seu preço típico por m² (*target encoding* suavizado) e a sua localização média (latitude e longitude). No treino, o encoding é calculado *fora do fold* (5-fold), para o modelo não "ver a resposta".
3. **Modelo:** `GradientBoostingRegressor` (400 árvores, profundidade 4) treinado no **log do preço**, para que o erro seja relativo e não dominado pelos imóveis caros. Há um modelo para aluguel e outro para venda.
4. **Faixa de confiança:** usa os quantis de 10% e 90% do erro no teste. 80% dos imóveis caem dentro da faixa mostrada, e é ela que define se um anúncio está "acima" ou "abaixo do mercado".
5. **Deploy sem servidor:** as árvores são exportadas para JSON (cerca de 0,5 MB) e avaliadas em JavaScript puro no GitHub Pages. A previsão no navegador é idêntica à do Python.

## Busca em linguagem natural com LLM

**Demo:** https://iasmiin.github.io/preco-justo-sp/busca/

Uma extensão do projeto: a pessoa escreve o que procura do jeito dela ("2 dorms em Moema até 4k com vaga") e o Claude transforma o texto em filtros. A busca roda nos anúncios e o modelo de preço acima aponta quais estão abaixo do mercado.

- **Formato garantido:** a resposta segue um JSON Schema (*structured outputs*), então o modelo só pode devolver bairros que existem no catálogo.
- **Avaliação:** 50 buscas de teste com resposta conhecida, em 7 categorias (gírias e números, regiões, "perto de" lugares conhecidos, pedidos fora do escopo...). Uma busca só conta como certa se todos os filtros vierem certos.

| Configuração | Buscas exatas | Tempo (mediana) | Custo por 1.000 buscas |
|---|---:|---:|---:|
| Claude Haiku 5.5 | 88% | 1,0 s | US$ 0,15 |
| Claude Opus 5.5 (esforço baixo) | 98% | 2,1 s | US$ 5,80 |
| **Claude Opus 5.5 (esforço médio)** | **100%** | **2,1 s** | **US$ 6,00** |

O Haiku acertou todas as buscas com gírias, números e regiões, mas errou 6 das 9 do tipo "perto de" um lugar, incluindo bairros vizinhos que ficam longe. O que separa os modelos é conhecimento de mundo, não a interpretação do texto.

```bash
cd busca
python anuncios.py   # estimativa de preço de cada anúncio (validação cruzada)
python avaliar.py    # roda as 50 buscas (precisa de ANTHROPIC_API_KEY) e gera docs/busca/avaliacao.json
python avaliar.py --pontuar   # recalcula as métricas com as respostas salvas, sem chamar a API
```

## Como rodar

```bash
pip install -r requirements.txt
python train.py               # treina, imprime as métricas e gera docs/model.json e docs/metrics.json
python -m http.server -d docs # abre a página em http://localhost:8000
```

## Estrutura

```
train.py           # limpeza, features, comparação de modelos e exportação
estudo.ipynb       # estudo passo a passo do treino (abre no Colab)
busca/             # busca em linguagem natural com LLM: prompt, 50 buscas de teste e avaliação
data/              # dataset original (CSV)
docs/index.html    # página publicada no GitHub Pages
docs/model.json    # modelos exportados (árvores + estatísticas dos bairros)
docs/metrics.json  # métricas de avaliação exibidas na página
```

## Limitações e próximos passos

- Os dados são de **abril de 2019** e os preços não foram corrigidos. Com dados atuais, o mesmo pipeline se aplicaria.
- O modelo não usa texto nem fotos do anúncio. Um próximo passo natural é extrair atributos da descrição com um LLM (andar, reforma, vista) e medir quanto isso reduz o erro, principalmente no aluguel.
- Também seria possível detectar anúncios suspeitos: preços muito abaixo da faixa são um sinal clássico de golpe em classificados.

## Dados

[São Paulo Properties, abril/2019](https://github.com/bernardoslavecristo/sao-paulo-properties-april-2019): anúncios de apartamentos para aluguel e venda na cidade de São Paulo, publicados originalmente no Kaggle.

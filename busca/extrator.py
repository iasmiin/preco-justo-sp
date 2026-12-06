"""Transforma uma busca em linguagem natural em filtros estruturados, usando o Claude.

O formato da resposta é garantido por structured outputs (um JSON Schema): o modelo
não consegue devolver um bairro que não existe nem um campo fora do formato.
"""
import json
import time

import anthropic

from catalogo import BAIRROS, ZONAS

# Preços em US$ por milhão de tokens (entrada, saída). Leitura de cache custa 10% da entrada
# e escrita de cache custa 125%.
PRECOS = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-haiku-5-5": (0.10, 0.50),
}

# Modelos que aceitam o fallback automático do servidor em caso de recusa.
COM_FALLBACK = {"claude-opus-5-5"}

CAMPOS_NUMERICOS = [
    "preco_min", "preco_max", "area_min", "area_max", "quartos_min", "quartos_max",
    "suites_min", "banheiros_min", "vagas_min",
]
CAMPOS_SIM_NAO = ["mobiliado", "piscina", "elevador", "novo"]
CAMPOS = ["negociacao", "bairros", *CAMPOS_NUMERICOS, *CAMPOS_SIM_NAO, "abaixo_do_mercado"]

def _ou_vazio(tipo: dict) -> dict:
    """Aceita o tipo pedido ou null (filtro não informado)."""
    return {"anyOf": [tipo, {"type": "null"}]}


_numero = _ou_vazio({"type": "number"})
_inteiro = _ou_vazio({"type": "integer"})
_sim_nao = _ou_vazio({"type": "boolean"})

SCHEMA = {
    "type": "object",
    "properties": {
        "negociacao": _ou_vazio({"type": "string", "enum": ["aluguel", "venda"]}),
        "bairros": {"type": "array", "items": {"type": "string", "enum": BAIRROS}},
        "preco_min": _numero, "preco_max": _numero,
        "area_min": _numero, "area_max": _numero,
        "quartos_min": _inteiro, "quartos_max": _inteiro,
        "suites_min": _inteiro, "banheiros_min": _inteiro, "vagas_min": _inteiro,
        "mobiliado": _sim_nao, "piscina": _sim_nao, "elevador": _sim_nao, "novo": _sim_nao,
        "abaixo_do_mercado": {"type": "boolean"},
        "observacao": {"type": "string"},
    },
    "required": [*CAMPOS, "observacao"],
    "additionalProperties": False,
}

_catalogo = "\n".join(
    f"- {zona}: " + ", ".join(bairros) for zona, bairros in ZONAS.items()
)

SISTEMA = f"""Você é o interpretador de buscas de um site de anúncios de apartamentos na cidade de São Paulo.
Recebe o texto que a pessoa digitou e devolve os filtros de busca no formato pedido.

O site só tem APARTAMENTOS da cidade de São Paulo, com estes dados: tipo de negociação (aluguel ou venda),
bairro, preço, área (m²), quartos, suítes, banheiros, vagas de garagem, mobiliado, piscina, elevador e imóvel novo.
Cada anúncio também tem uma estimativa de preço de mercado, feita por um modelo de Machine Learning.

## Bairros disponíveis, por zona
{_catalogo}

## Regras de interpretação
- Use null (ou lista vazia em "bairros") para tudo o que a pessoa não pediu. Nunca invente um filtro.
- negociacao: "aluguel" para alugar, aluguel, por mês. "venda" para comprar, compra, financiar, na planta.
  Se a pessoa não disser, deduza pela escala do preço: até R$ 50 mil é aluguel, a partir de R$ 100 mil é venda.
  Sem preço e sem palavra que indique, use null.
- bairros: só nomes da lista acima. "Zona X" ou "região X" significa todos os bairros daquela zona.
  "Perto de" um lugar conhecido (avenida, parque, estação, universidade) significa o bairro onde ele fica
  e os vizinhos imediatos. Corrija erros de digitação e falta de acento ("Tatuape" é Tatuapé).
- Preço: "até X" é preco_max; "a partir de X" ou "acima de X" é preco_min; "entre X e Y" preenche os dois.
  "Por volta de X", "uns X" ou "na faixa de X" é de X - 10% a X + 10%. Um preço solto, sem "até", é preco_max.
  Entenda "3 mil", "3k", "R$ 3.000", "meio milhão", "1,2 mi", "300k", "dois mil e quinhentos".
- Quartos: "X quartos" (ou dorms, dormitórios) preenche quartos_min e quartos_max com X.
  "Pelo menos X" ou "X ou mais" preenche só quartos_min; "no máximo X" só quartos_max; "X ou Y" vai de X a Y.
  "Mais de X" é X + 1. A mesma lógica vale para área, suítes, banheiros e vagas.
- Studio, kitnet ou quitinete: area_max = 40 e quartos_max = 1.
- Vagas: "com vaga", "garagem" ou "tenho carro" é vagas_min = 1; "2 carros" é vagas_min = 2.
- Suíte: "com suíte" é suites_min = 1.
- mobiliado, piscina, elevador, novo: true se a pessoa exige, false se ela quer sem, null se não falou.
  "Lançamento" e "na planta" são novo = true. "Sem móveis" é mobiliado = false.
- abaixo_do_mercado: true quando a pessoa pede algo barato, uma oportunidade, um bom negócio, uma pechincha
  ou abaixo do preço de mercado. Nesses casos não invente um teto de preço.
- Palavras vagas de tamanho ("pequeno", "grande", "espaçoso") não viram filtro de área.
- observacao: uma frase curta, em português, explicando o que a pessoa pediu e o site não consegue filtrar
  (metrô, pet, varanda, andar, casa, cidade fora de São Paulo, pedido sem relação com imóveis).
  Se tudo foi atendido, use uma string vazia.
"""


def _custo(modelo: str, uso) -> float:
    entrada, saida = PRECOS[modelo]
    tokens_entrada = (
        uso.input_tokens
        + (uso.cache_creation_input_tokens or 0) * 1.25
        + (uso.cache_read_input_tokens or 0) * 0.10
    )
    return (tokens_entrada * entrada + uso.output_tokens * saida) / 1e6


def extrair(cliente: anthropic.Anthropic, texto: str, modelo: str, esforco: str = "low") -> dict:
    """Chama o Claude e devolve os filtros, o uso de tokens, o custo e o tempo de resposta."""
    pedido = dict(
        model=modelo,
        max_tokens=8000,
        # O prompt do sistema é igual em todas as buscas: marcá-lo para cache faz as buscas seguintes
        # pagarem só 10% por ele. (O cache automático marcaria o texto da busca, que muda toda vez.)
        system=[{"type": "text", "text": SISTEMA, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": texto}],
        output_config={"effort": esforco, "format": {"type": "json_schema", "schema": SCHEMA}},
    )
    inicio = time.perf_counter()
    if modelo in COM_FALLBACK:
        resposta = cliente.beta.messages.create(
            **pedido, betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        )
    else:
        resposta = cliente.messages.create(**pedido)
    segundos = time.perf_counter() - inicio

    resultado = {
        "modelo_usado": resposta.model,
        "stop_reason": resposta.stop_reason,
        "segundos": round(segundos, 2),
        "tokens_entrada": resposta.usage.input_tokens,
        "tokens_cache_lidos": resposta.usage.cache_read_input_tokens or 0,
        "tokens_cache_escritos": resposta.usage.cache_creation_input_tokens or 0,
        "tokens_saida": resposta.usage.output_tokens,
        "custo_usd": _custo(modelo, resposta.usage),
        "filtros": None,
        "erro": None,
    }
    if resposta.stop_reason != "end_turn":
        resultado["erro"] = f"stop_reason = {resposta.stop_reason}"
        return resultado
    texto_json = next(b.text for b in resposta.content if b.type == "text")
    resultado["filtros"] = json.loads(texto_json)
    return resultado

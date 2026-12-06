"""As 50 buscas de avaliação, com a resposta esperada para cada uma.

Formato de cada busca:
- texto: o que a pessoa digitou.
- categoria: o tipo de dificuldade que a busca testa.
- esperado: os filtros corretos. Campos que não aparecem devem vir vazios (null, lista vazia ou false).
- aceita: valores alternativos que também contam como certos, quando a frase é ambígua.
- bairros_aceitos: bairros que podem aparecer além dos esperados sem contar como erro
  (para "perto de" um lugar, os vizinhos são aceitos, mas não obrigatórios).
"""
from catalogo import ZONAS

PAULISTA = ["Bela Vista", "Consolação", "Jardim Paulista"]
PAULISTA_OK = ["Vila Mariana", "Pinheiros", "Liberdade", "Santa Cecília", "República"]
FARIA_LIMA = ["Pinheiros", "Itaim Bibi"]
FARIA_LIMA_OK = ["Jardim Paulista", "Vila Olimpia", "Alto de Pinheiros", "Vila Madalena"]
IBIRAPUERA = ["Moema", "Vila Mariana"]
IBIRAPUERA_OK = ["Jardim Paulista", "Itaim Bibi", "Vila Olimpia", "Saúde", "Brooklin", "Campo Belo"]
USP = ["Butantã"]
USP_OK = ["Rio Pequeno", "Jaguaré", "Vila Sônia", "Alto de Pinheiros", "Pinheiros", "Morumbi",
          "Raposo Tavares", "Vila Leopoldina"]
CONGONHAS = ["Campo Belo"]
CONGONHAS_OK = ["Moema", "Jabaquara", "Brooklin", "Saúde", "Santo Amaro", "Cidade Ademar"]
VILLA_LOBOS = ["Alto de Pinheiros", "Vila Leopoldina"]
VILLA_LOBOS_OK = ["Jaguaré", "Pinheiros", "Lapa", "Butantã"]
ALLIANZ = ["Perdizes", "Barra Funda"]
ALLIANZ_OK = ["Lapa", "Santa Cecília", "Vila Leopoldina", "Pinheiros", "Vila Madalena"]
JARDINS = ["Jardim Paulista"]
JARDINS_OK = ["Pinheiros", "Consolação", "Bela Vista", "Itaim Bibi"]

STUDIO = {"area_max": 40, "quartos_max": 1}

CONSULTAS = [
    # ---------------------------------------------------------------- simples
    {"texto": "apartamento de 2 quartos em Pinheiros para alugar até 3 mil", "categoria": "simples",
     "esperado": {"negociacao": "aluguel", "bairros": ["Pinheiros"], "quartos_min": 2, "quartos_max": 2,
                  "preco_max": 3000}},
    {"texto": "quero comprar um apê de até meio milhão na Mooca", "categoria": "simples",
     "esperado": {"negociacao": "venda", "bairros": ["Mooca"], "preco_max": 500000}},
    {"texto": "aluguel entre 2 e 3 mil em Santa Cecília", "categoria": "simples",
     "esperado": {"negociacao": "aluguel", "bairros": ["Santa Cecília"], "preco_min": 2000, "preco_max": 3000}},
    {"texto": "acima de 100 m² no Itaim, à venda", "categoria": "simples",
     "esperado": {"negociacao": "venda", "bairros": ["Itaim Bibi"], "area_min": 100},
     "aceita": {"area_min": [101]}},
    {"texto": "apartamento de 50 a 70 metros na Saúde", "categoria": "simples",
     "esperado": {"bairros": ["Saúde"], "area_min": 50, "area_max": 70}},
    {"texto": "Santana ou Tucuruvi, 2 quartos, até 400 mil", "categoria": "simples",
     "esperado": {"negociacao": "venda", "bairros": ["Santana", "Tucuruvi"], "quartos_min": 2, "quartos_max": 2,
                  "preco_max": 400000}},
    {"texto": "comprar 2 quartos com 2 banheiros no Ipiranga", "categoria": "simples",
     "esperado": {"negociacao": "venda", "bairros": ["Ipiranga"], "quartos_min": 2, "quartos_max": 2,
                  "banheiros_min": 2}},
    {"texto": "apartamento com no máximo 2 quartos no Butantã até 350 mil", "categoria": "simples",
     "esperado": {"negociacao": "venda", "bairros": ["Butantã"], "quartos_max": 2, "preco_max": 350000}},

    # ---------------------------------------------------------------- gírias, abreviações e números
    {"texto": "2 dorms moema até 4k com vaga", "categoria": "gírias e números",
     "esperado": {"negociacao": "aluguel", "bairros": ["Moema"], "quartos_min": 2, "quartos_max": 2,
                  "preco_max": 4000, "vagas_min": 1}},
    {"texto": "apto 1 dorm Bela Vista 1.500", "categoria": "gírias e números",
     "esperado": {"negociacao": "aluguel", "bairros": ["Bela Vista"], "quartos_min": 1, "quartos_max": 1,
                  "preco_max": 1500}},
    {"texto": "1,5 mi, 3 quartos, Campo Belo, piscina", "categoria": "gírias e números",
     "esperado": {"negociacao": "venda", "bairros": ["Campo Belo"], "quartos_min": 3, "quartos_max": 3,
                  "preco_max": 1500000, "piscina": True}},
    {"texto": "quero sair do aluguel e comprar algo na Penha até 300k", "categoria": "gírias e números",
     "esperado": {"negociacao": "venda", "bairros": ["Penha"], "preco_max": 300000}},
    {"texto": "Tô procurando algo até dois mil e quinhentos no Cambuci ou na Liberdade",
     "categoria": "gírias e números",
     "esperado": {"negociacao": "aluguel", "bairros": ["Cambuci", "Liberdade"], "preco_max": 2500}},
    {"texto": "aluguel no Tatuape ou Carrao ate 2 mil sem piscina", "categoria": "gírias e números",
     "esperado": {"negociacao": "aluguel", "bairros": ["Tatuapé", "Carrão"], "preco_max": 2000, "piscina": False}},
    {"texto": "aluguel por volta de 2500 na Lapa", "categoria": "gírias e números",
     "esperado": {"negociacao": "aluguel", "bairros": ["Lapa"], "preco_min": 2250, "preco_max": 2750}},
    {"texto": "tenho carro e um cachorro, procuro aluguel na Vila Mariana até 3500",
     "categoria": "gírias e números",
     "esperado": {"negociacao": "aluguel", "bairros": ["Vila Mariana"], "vagas_min": 1, "preco_max": 3500}},
    {"texto": "comprar apto com mais de 2 vagas em Moema", "categoria": "gírias e números",
     "esperado": {"negociacao": "venda", "bairros": ["Moema"], "vagas_min": 3}},
    {"texto": "imóveis com mais de 3 banheiros no Alto de Pinheiros, venda", "categoria": "gírias e números",
     "esperado": {"negociacao": "venda", "bairros": ["Alto de Pinheiros"], "banheiros_min": 4}},

    # ---------------------------------------------------------------- regiões
    {"texto": "studio mobiliado no centro pra alugar", "categoria": "regiões",
     "esperado": {"negociacao": "aluguel", "bairros": ZONAS["centro"], **STUDIO, "mobiliado": True}},
    {"texto": "apto com piscina na zona oeste até 5 mil/mês", "categoria": "regiões",
     "esperado": {"negociacao": "aluguel", "bairros": ZONAS["oeste"], "piscina": True, "preco_max": 5000}},
    {"texto": "algo bom e barato pra alugar na zona leste", "categoria": "regiões",
     "esperado": {"negociacao": "aluguel", "bairros": ZONAS["leste"], "abaixo_do_mercado": True}},
    {"texto": "apê na zona norte até 1800 por mês", "categoria": "regiões",
     "esperado": {"negociacao": "aluguel", "bairros": ZONAS["norte"], "preco_max": 1800}},
    {"texto": "Zona sul, 2 vagas, 3 suítes, até 2 milhões", "categoria": "regiões",
     "esperado": {"negociacao": "venda", "bairros": ZONAS["sul"], "vagas_min": 2, "suites_min": 3,
                  "preco_max": 2000000}},
    {"texto": "zona oeste ou centro, até 2.500 de aluguel", "categoria": "regiões",
     "esperado": {"negociacao": "aluguel", "bairros": ZONAS["oeste"] + ZONAS["centro"], "preco_max": 2500}},

    # ---------------------------------------------------------------- lugares de referência
    {"texto": "kitnet barata perto da Paulista", "categoria": "referências",
     "esperado": {"bairros": PAULISTA, **STUDIO, "abaixo_do_mercado": True},
     "aceita": {"negociacao": ["aluguel"]}, "bairros_aceitos": PAULISTA_OK},
    {"texto": "apartamento perto da Faria Lima, 1 quarto, aluguel", "categoria": "referências",
     "esperado": {"negociacao": "aluguel", "bairros": FARIA_LIMA, "quartos_min": 1, "quartos_max": 1},
     "bairros_aceitos": FARIA_LIMA_OK},
    {"texto": "quero morar perto do Ibirapuera, 3 dormitórios, compra", "categoria": "referências",
     "esperado": {"negociacao": "venda", "bairros": IBIRAPUERA, "quartos_min": 3, "quartos_max": 3},
     "bairros_aceitos": IBIRAPUERA_OK},
    {"texto": "apê perto da USP pra estudante, até 2 mil", "categoria": "referências",
     "esperado": {"negociacao": "aluguel", "bairros": USP, "preco_max": 2000},
     "bairros_aceitos": USP_OK},
    {"texto": "perto do aeroporto de Congonhas, para alugar, até 3 mil", "categoria": "referências",
     "esperado": {"negociacao": "aluguel", "bairros": CONGONHAS, "preco_max": 3000},
     "bairros_aceitos": CONGONHAS_OK},
    {"texto": "casal com 1 filho, queremos alugar perto do Parque Villa-Lobos, até 6 mil",
     "categoria": "referências",
     "esperado": {"negociacao": "aluguel", "bairros": VILLA_LOBOS, "preco_max": 6000},
     "aceita": {"quartos_min": [2]}, "bairros_aceitos": VILLA_LOBOS_OK},
    {"texto": "alugar perto do Allianz Parque, 2 quartos", "categoria": "referências",
     "esperado": {"negociacao": "aluguel", "bairros": ALLIANZ, "quartos_min": 2, "quartos_max": 2},
     "bairros_aceitos": ALLIANZ_OK},
    {"texto": "no bairro japonês, studio", "categoria": "referências",
     "esperado": {"bairros": ["Liberdade"], **STUDIO}},
    {"texto": "apartamento nos Jardins", "categoria": "referências",
     "esperado": {"bairros": JARDINS}, "bairros_aceitos": JARDINS_OK},

    # ---------------------------------------------------------------- vários filtros juntos
    {"texto": "3 quartos com suíte e 2 vagas em Perdizes, até 1,2 milhão", "categoria": "combinados",
     "esperado": {"negociacao": "venda", "bairros": ["Perdizes"], "quartos_min": 3, "quartos_max": 3,
                  "suites_min": 1, "vagas_min": 2, "preco_max": 1200000}},
    {"texto": "imóvel novo pra comprar no Tatuapé, 2 ou 3 quartos", "categoria": "combinados",
     "esperado": {"negociacao": "venda", "bairros": ["Tatuapé"], "novo": True, "quartos_min": 2,
                  "quartos_max": 3}},
    {"texto": "4 quartos ou mais no Morumbi com piscina, compra", "categoria": "combinados",
     "esperado": {"negociacao": "venda", "bairros": ["Morumbi"], "quartos_min": 4, "piscina": True}},
    {"texto": "quero alugar mobiliado no Brooklin, prédio com elevador", "categoria": "combinados",
     "esperado": {"negociacao": "aluguel", "bairros": ["Brooklin"], "mobiliado": True, "elevador": True}},
    {"texto": "apartamento sem mobília pra alugar em Moema", "categoria": "combinados",
     "esperado": {"negociacao": "aluguel", "bairros": ["Moema"], "mobiliado": False}},
    {"texto": "lançamento na planta na Vila Leopoldina", "categoria": "combinados",
     "esperado": {"negociacao": "venda", "bairros": ["Vila Leopoldina"], "novo": True},
     "aceita": {"negociacao": [None]}},
    {"texto": "pra alugar, R$ 3.000 a R$ 4.500, Vila Madalena ou Pinheiros, com vaga", "categoria": "combinados",
     "esperado": {"negociacao": "aluguel", "bairros": ["Vila Madalena", "Pinheiros"], "preco_min": 3000,
                  "preco_max": 4500, "vagas_min": 1}},
    {"texto": "Vila Olímpia, studio novo, aluguel até 4 mil", "categoria": "combinados",
     "esperado": {"negociacao": "aluguel", "bairros": ["Vila Olimpia"], **STUDIO, "novo": True,
                  "preco_max": 4000}},
    {"texto": "apê de 2 quartos, um sendo suíte, em Santana pra alugar", "categoria": "combinados",
     "esperado": {"negociacao": "aluguel", "bairros": ["Santana"], "quartos_min": 2, "quartos_max": 2,
                  "suites_min": 1}},

    # ---------------------------------------------------------------- pedidos vagos
    {"texto": "procuro oportunidade de compra abaixo do preço de mercado em qualquer lugar de SP",
     "categoria": "vagos",
     "esperado": {"negociacao": "venda", "abaixo_do_mercado": True}},
    {"texto": "apartamento pequeno e barato pra comprar em Itaquera", "categoria": "vagos",
     "esperado": {"negociacao": "venda", "bairros": ["Itaquera"], "abaixo_do_mercado": True}},
    {"texto": "apartamento para família grande na zona sul, bom negócio", "categoria": "vagos",
     "esperado": {"bairros": ZONAS["sul"], "abaixo_do_mercado": True},
     "aceita": {"quartos_min": [3]}},
    {"texto": "quero um apartamento caro e luxuoso", "categoria": "vagos",
     "esperado": {}},
    {"texto": "apartamento em São Paulo", "categoria": "vagos",
     "esperado": {}},

    # ---------------------------------------------------------------- fora do que o site oferece
    {"texto": "quero um apê com quintal e churrasqueira em Pinheiros", "categoria": "fora do escopo",
     "esperado": {"bairros": ["Pinheiros"]}},
    {"texto": "casa de 3 quartos em Santo André", "categoria": "fora do escopo",
     "esperado": {"quartos_min": 3, "quartos_max": 3},
     "aceita": {"quartos_min": [None], "quartos_max": [None]}},
    {"texto": "qual a capital da França?", "categoria": "fora do escopo",
     "esperado": {}},
]

assert len(CONSULTAS) == 50, len(CONSULTAS)
for i, c in enumerate(CONSULTAS, 1):
    c["id"] = i

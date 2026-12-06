"""Catálogo usado pela busca: os 96 bairros do dataset e a zona de cada um.

As zonas seguem a divisão das subprefeituras da Prefeitura de São Paulo
(Itaim Bibi e Jardim Paulista ficam na zona oeste; Moema e Vila Mariana na zona sul).
"""

ZONAS = {
    "centro": [
        "Bela Vista", "Bom Retiro", "Cambuci", "Consolação", "Liberdade", "República",
        "Santa Cecília", "Sé",
    ],
    "oeste": [
        "Alto de Pinheiros", "Barra Funda", "Butantã", "Itaim Bibi", "Jaguaré", "Jardim Paulista",
        "Lapa", "Morumbi", "Perdizes", "Pinheiros", "Raposo Tavares", "Rio Pequeno",
        "Vila Leopoldina", "Vila Madalena", "Vila Olimpia", "Vila Sônia",
    ],
    "sul": [
        "Brooklin", "Campo Belo", "Campo Grande", "Campo Limpo", "Capão Redondo", "Cidade Ademar",
        "Cidade Dutra", "Cursino", "Grajaú", "Ipiranga", "Jabaquara", "Jardim Ângela",
        "Jardim São Luis", "Moema", "Pedreira", "Sacomã", "Santo Amaro", "Saúde", "Socorro",
        "Vila Andrade", "Vila Mariana",
    ],
    "norte": [
        "Anhanguera", "Brasilândia", "Cachoeirinha", "Casa Verde", "Freguesia do Ó", "Jaçanã",
        "Jaraguá", "Limão", "Mandaqui", "Medeiros", "Perus", "Pirituba", "Santana",
        "São Domingos", "Tremembé", "Tucuruvi", "Vila Guilherme", "Vila Maria",
    ],
    "leste": [
        "Aricanduva", "Artur Alvim", "Belém", "Brás", "Cangaíba", "Carrão", "Cidade Líder",
        "Cidade Tiradentes", "Ermelino Matarazzo", "Guaianazes", "Iguatemi", "Itaim Paulista",
        "Itaquera", "Jardim Helena", "José Bonifácio", "Lajeado", "Mooca", "Pari",
        "Parque do Carmo", "Penha", "Ponte Rasa", "Sapopemba", "São Lucas", "São Mateus",
        "São Miguel", "São Rafael", "Tatuapé", "Vila Curuçá", "Vila Formosa", "Vila Jacuí",
        "Vila Matilde", "Vila Prudente", "Água Rasa",
    ],
}

ZONA_DO_BAIRRO = {b: z for z, bairros in ZONAS.items() for b in bairros}
BAIRROS = sorted(ZONA_DO_BAIRRO)

assert len(BAIRROS) == 96, len(BAIRROS)

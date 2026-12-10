"""Coordenadas geograficas de cidades brasileiras para plotagem no mapa.

Mantido exclusivamente em app/backend/ para nao alterar os arquivos de dados
originais em data/input/.
"""

import hashlib
import math
import unicodedata

# Capitais e centroides aproximados por UF
CAPITAIS_UF = {
    "AC": (-9.97499, -67.8243),
    "AL": (-9.66599, -35.7350),
    "AM": (-3.11903, -60.0217),
    "AP": (0.03493, -51.0694),
    "BA": (-12.9714, -38.5014),
    "CE": (-3.71722, -38.5433),
    "DF": (-15.7939, -47.8828),
    "ES": (-20.3155, -40.3128),
    "GO": (-16.6869, -49.2648),
    "MA": (-2.53073, -44.3068),
    "MG": (-19.9167, -43.9345),
    "MS": (-20.4697, -54.6201),
    "MT": (-15.6014, -56.0979),
    "PA": (-1.45583, -48.5044),
    "PB": (-7.11950, -34.8450),
    "PE": (-8.04756, -34.8770),
    "PI": (-5.08921, -42.8016),
    "PR": (-25.4284, -49.2733),
    "RJ": (-22.9068, -43.1729),
    "RN": (-5.79448, -35.2110),
    "RO": (-8.76116, -63.9004),
    "RR": (2.82351, -60.6758),
    "RS": (-30.0346, -51.2177),
    "SC": (-27.5954, -48.5480),
    "SE": (-10.9472, -37.0731),
    "SP": (-23.5505, -46.6333),
    "TO": (-10.1840, -48.3336),
}

# Principais municipios brasileiros (especialmente os mais frequentes no dataset)
CIDADES_BR = {
    ("sao paulo", "SP"): (-23.5505, -46.6333),
    ("rio de janeiro", "RJ"): (-22.9068, -43.1729),
    ("belo horizonte", "MG"): (-19.9167, -43.9345),
    ("brasilia", "DF"): (-15.7939, -47.8828),
    ("curitiba", "PR"): (-25.4284, -49.2733),
    ("campinas", "SP"): (-22.9099, -47.0626),
    ("porto alegre", "RS"): (-30.0346, -51.2177),
    ("salvador", "BA"): (-12.9714, -38.5014),
    ("guarulhos", "SP"): (-23.4538, -46.5333),
    ("sao bernardo do campo", "SP"): (-23.6914, -46.5646),
    ("niteroi", "RJ"): (-22.8832, -43.1034),
    ("santo andre", "SP"): (-23.6639, -46.5383),
    ("osasco", "SP"): (-23.5329, -46.7915),
    ("santos", "SP"): (-23.9608, -46.3336),
    ("goiania", "GO"): (-16.6869, -49.2648),
    ("sao jose dos campos", "SP"): (-23.1896, -45.8841),
    ("fortaleza", "CE"): (-3.7172, -38.5433),
    ("sorocaba", "SP"): (-23.5015, -47.4526),
    ("recife", "PE"): (-8.0476, -34.8770),
    ("florianopolis", "SC"): (-27.5954, -48.5480),
    ("jundiai", "SP"): (-23.1857, -46.8978),
    ("ribeirao preto", "SP"): (-21.1704, -47.8103),
    ("belem", "PA"): (-1.4558, -48.5044),
    ("nova iguacu", "RJ"): (-22.7592, -43.4511),
    ("barueri", "SP"): (-23.5112, -46.8761),
    ("juiz de fora", "MG"): (-21.7642, -43.3503),
    ("contagem", "MG"): (-19.9321, -44.0539),
    ("sao goncalo", "RJ"): (-22.8268, -43.0539),
    ("mogi das cruzes", "SP"): (-23.5228, -46.1883),
    ("vitoria", "ES"): (-20.3155, -40.3128),
    ("uberlandia", "MG"): (-18.9186, -48.2772),
    ("piracicaba", "SP"): (-22.7253, -47.6492),
    ("sao jose do rio preto", "SP"): (-20.8197, -49.3794),
    ("bauru", "SP"): (-22.3145, -49.0587),
    ("maceio", "AL"): (-9.6660, -35.7350),
    ("joao pessoa", "PB"): (-7.1195, -34.8450),
    ("natal", "RN"): (-5.7945, -35.2110),
    ("sao luis", "MA"): (-2.5307, -44.3068),
    ("teresina", "PI"): (-5.0892, -42.8016),
    ("campo grande", "MS"): (-20.4697, -54.6201),
    ("cuiaba", "MT"): (-15.6014, -56.0979),
    ("aracaju", "SE"): (-10.9472, -37.0731),
    ("manaus", "AM"): (-3.1190, -60.0217),
    ("joinville", "SC"): (-26.3044, -48.8487),
    ("blumenau", "SC"): (-26.9194, -49.0661),
    ("londrina", "PR"): (-23.3045, -51.1696),
    ("maringa", "PR"): (-23.4205, -51.9333),
    ("caxias do sul", "RS"): (-29.1678, -51.1794),
    ("pelotas", "RS"): (-31.7654, -52.3376),
    ("canoas", "RS"): (-29.9178, -51.1836),
    ("vila velha", "ES"): (-20.3297, -40.2925),
    ("serra", "ES"): (-20.1286, -40.3078),
    ("duque de caxias", "RJ"): (-22.7858, -43.3117),
    ("petropolis", "RJ"): (-22.5050, -43.1786),
    ("campos dos goytacazes", "RJ"): (-21.7545, -41.3244),
    ("volta redonda", "RJ"): (-22.5231, -44.1044),
    ("sao caetano do sul", "SP"): (-23.6229, -46.5548),
    ("diadema", "SP"): (-23.6865, -46.6234),
    ("maua", "SP"): (-23.6677, -46.4613),
    ("carapicuiba", "SP"): (-23.5227, -46.8358),
    ("taboao da serra", "SP"): (-23.6019, -46.7526),
    ("cotia", "SP"): (-23.6022, -46.9190),
    ("suzano", "SP"): (-23.5425, -46.3108),
    ("indaiatuba", "SP"): (-23.0903, -47.2181),
    ("americana", "SP"): (-22.7392, -47.3314),
    ("franca", "SP"): (-20.5386, -47.4008),
    ("taubate", "SP"): (-23.0264, -45.5553),
    ("limeira", "SP"): (-22.5647, -47.4017),
    ("marilia", "SP"): (-22.2139, -49.9458),
    ("presidente prudente", "SP"): (-22.1256, -51.3889),
    ("sao carlos", "SP"): (-22.0174, -47.8908),
    ("araraquara", "SP"): (-21.7946, -48.1766),
    ("praia grande", "SP"): (-24.0058, -46.4028),
    ("sao vicente", "SP"): (-23.9631, -46.3919),
    ("guaruja", "SP"): (-23.9931, -46.2564),
    ("jandira", "SP"): (-23.5275, -46.9022),
    ("mairipora", "SP"): (-23.3186, -46.5869),
    ("ipua", "SP"): (-20.4369, -48.0128),
    ("adamantina", "SP"): (-21.6853, -51.0725),
    ("mogi guacu", "SP"): (-22.3719, -46.9439),
    ("atibaia", "SP"): (-23.1171, -46.5506),
    ("braganca paulista", "SP"): (-22.9527, -46.5419),
    ("itu", "SP"): (-23.2642, -47.2992),
    ("valinhos", "SP"): (-22.9706, -46.9958),
    ("vinhedo", "SP"): (-23.0297, -46.9753),
    ("sumare", "SP"): (-22.8219, -47.2669),
    ("hortolandia", "SP"): (-22.8583, -47.2200),
    ("botucatu", "SP"): (-22.8858, -48.4450),
    ("jacarei", "SP"): (-23.3053, -45.9658),
    ("pindamonhangaba", "SP"): (-22.9239, -45.4617),
    ("betim", "MG"): (-19.9678, -44.1983),
    ("montes claros", "MG"): (-16.7282, -43.8578),
    ("uberaba", "MG"): (-19.7472, -47.9381),
    ("governador valadares", "MG"): (-18.8511, -41.9494),
    ("ipatinga", "MG"): (-19.4683, -42.5367),
    ("sete lagoas", "MG"): (-19.4658, -44.2467),
    ("divinopolis", "MG"): (-20.1386, -44.8839),
    ("pocos de caldas", "MG"): (-21.7878, -46.5614),
    ("araxa", "MG"): (-19.5933, -46.9406),
    ("itanhandu", "MG"): (-22.2953, -44.9347),
    ("bom despacho", "MG"): (-19.7364, -45.2522),
    ("pouso alegre", "MG"): (-22.2300, -45.9364),
    ("varginha", "MG"): (-21.5514, -45.4303),
    ("patos de minas", "MG"): (-18.5789, -46.5181),
    ("feira de santana", "BA"): (-12.2664, -38.9663),
    ("vitoria da conquista", "BA"): (-14.8661, -40.8394),
    ("camacari", "BA"): (-12.6975, -38.3242),
    ("itabuna", "BA"): (-14.7856, -39.2803),
    ("ilheus", "BA"): (-14.7935, -39.0464),
    ("lauro de freitas", "BA"): (-12.8944, -38.3272),
    ("criciuma", "SC"): (-28.6775, -49.3697),
    ("itajai", "SC"): (-26.9078, -48.6619),
    ("chapeco", "SC"): (-27.1004, -52.6152),
    ("sao jose", "SC"): (-27.6136, -48.6278),
    ("balneario camboriu", "SC"): (-26.9906, -48.6348),
    ("jaragua do sul", "SC"): (-26.4851, -49.0713),
    ("palhoca", "SC"): (-27.6455, -48.6697),
    ("arapongas", "PR"): (-23.4194, -51.4244),
    ("ponta grossa", "PR"): (-25.0916, -50.1668),
    ("cascavel", "PR"): (-24.9555, -53.4552),
    ("sao jose dos pinhais", "PR"): (-25.5349, -49.2064),
    ("foz do iguacu", "PR"): (-25.5478, -54.5882),
    ("colombo", "PR"): (-25.2917, -49.2242),
    ("colatina", "ES"): (-19.5394, -40.6306),
    ("cariacica", "ES"): (-20.2639, -40.4203),
    ("cachoeiro de itapemirim", "ES"): (-20.8492, -41.1128),
    ("linhares", "ES"): (-19.3911, -40.0722),
    ("barra de santo antonio", "AL"): (-9.4036, -35.5072),
    ("bom jardim", "PE"): (-7.7956, -35.5872),
    ("jaboatao dos guararapes", "PE"): (-8.1128, -35.0147),
    ("olinda", "PE"): (-8.0089, -34.8553),
    ("caruaru", "PE"): (-8.2833, -35.9761),
    ("petrolina", "PE"): (-9.3891, -40.5030),
    ("abaetetuba", "PA"): (-1.7219, -48.8788),
    ("ananindeua", "PA"): (-1.3656, -48.3722),
    ("santarem", "PA"): (-2.4431, -54.7083),
    ("maraba", "PA"): (-5.3686, -49.1178),
    ("anapolis", "GO"): (-16.3281, -48.9534),
    ("aparecida de goiania", "GO"): (-16.8173, -49.2437),
    ("rio verde", "GO"): (-17.7923, -50.9192),
    ("novo hamburgo", "RS"): (-29.6775, -51.1306),
    ("santa maria", "RS"): (-29.6842, -53.8069),
    ("gravatai", "RS"): (-29.9433, -50.9919),
    ("viamao", "RS"): (-30.0811, -51.0233),
    ("passo fundo", "RS"): (-28.2628, -52.4067),
    ("rio grande", "RS"): (-32.0350, -52.0986),
    ("macae", "RJ"): (-22.3708, -41.7869),
    ("cabo frio", "RJ"): (-22.8794, -42.0186),
    ("angra dos reis", "RJ"): (-23.0067, -44.3181),
    ("nova friburgo", "RJ"): (-22.2819, -42.5311),
    ("teresopolis", "RJ"): (-22.4123, -42.9664),
    ("caucaia", "CE"): (-3.7327, -38.6531),
    ("juazeiro do norte", "CE"): (-7.2131, -39.3153),
    ("sobral", "CE"): (-3.6880, -40.3497),
    ("campina grande", "PB"): (-7.2306, -35.8811),
    ("mossoro", "RN"): (-5.1875, -37.3442),
    ("imperatriz", "MA"): (-5.5264, -47.4917),
    ("palmas", "TO"): (-10.1840, -48.3336),
    ("porto velho", "RO"): (-8.7612, -63.9004),
    ("rio branco", "AC"): (-9.9750, -67.8243),
    ("macapa", "AP"): (0.0349, -51.0694),
    ("boa vista", "RR"): (2.8235, -60.6758),
    ("dourados", "MS"): (-22.2231, -54.8120),
    ("varzea grande", "MT"): (-15.6467, -56.1325),
    ("rondonopolis", "MT"): (-16.4706, -54.6356),
}


def normalizar_cidade(cidade: str) -> str:
    sem_acento = "".join(
        c
        for c in unicodedata.normalize("NFD", cidade.strip().lower())
        if unicodedata.category(c) != "Mn"
    )
    return " ".join(sem_acento.split())


def coordenadas_local(cidade: str, estado: str, chave_dispersao: str = ""):
    """Retorna (lat, lon) real para a cidade/UF, com micro-dispersao deterministica
    para evitar pins sobrepostos na mesma cidade e fallback por UF.
    """
    uf = estado.strip().upper()
    cidade_norm = normalizar_cidade(cidade)
    coord = CIDADES_BR.get((cidade_norm, uf))
    exata = coord is not None
    if coord is None:
        base_lat, base_lon = CAPITAIS_UF.get(uf, (-15.7939, -47.8828))
        # Deslocamento deterministico de ate ~1.1 grau dentro da regiao do estado
        semente = hashlib.md5(f"{cidade_norm}:{uf}".encode("utf-8")).digest()
        dlat = ((semente[0] / 255.0) - 0.5) * 2.0
        dlon = ((semente[1] / 255.0) - 0.5) * 2.0
        coord = (base_lat + dlat, base_lon + dlon)

    lat, lon = coord
    if chave_dispersao:
        # Micro-dispersao deterministica (~3-8 km) para diferenciar multiplos
        # pedidos na mesma cidade no mapa sem sair da regiao metropolitana
        h = hashlib.md5(chave_dispersao.encode("utf-8")).digest()
        lat += ((h[0] / 255.0) - 0.5) * 0.08
        lon += ((h[1] / 255.0) - 0.5) * 0.08

    return round(lat, 5), round(lon, 5), exata


def distancia_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distancia aproximada em km (formula de Haversine)."""
    r = 6371.0
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = (
        math.sin(dp / 2) ** 2
        + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    )
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 1)

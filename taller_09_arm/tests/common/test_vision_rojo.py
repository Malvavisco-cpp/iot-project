from common.vision_rojo import detectar_rojo

W, H = 160, 120


def imagen(manchas):
    """RGB565 negro con manchas rojas cuadradas: [(x, y, lado)]."""
    buf = bytearray(W * H * 2)
    for x0, y0, lado in manchas:
        for y in range(y0, y0 + lado):
            for x in range(x0, x0 + lado):
                i = (y * W + x) * 2
                buf[i], buf[i + 1] = 0xF8, 0x00         # rojo puro
    return buf


def test_una_mancha_se_centra_bien():
    d = detectar_rojo(imagen([(70, 50, 4)]), W, H)
    assert abs(d["cx"] - 71.5) < 0.6 and abs(d["cy"] - 51.5) < 0.6


def test_dos_manchas_lejanas_elige_la_mas_grande_sin_promediar():
    d = detectar_rojo(imagen([(10, 30, 3), (130, 90, 6)]), W, H)
    assert abs(d["cx"] - 132.5) < 1 and abs(d["cy"] - 92.5) < 1      # la grande, no el punto medio (~70, 60)


def test_excluir_salta_la_mancha_fija_y_encuentra_el_punto():
    buf = imagen([(2, 80, 8), (90, 60, 3)])                           # fija (grande) + punto (chico)
    d = detectar_rojo(buf, W, H)
    assert d["cx"] < 20                                              # sin excluir gana la grande
    d = detectar_rojo(buf, W, H, excluir=[(5.5, 83.5)])
    assert abs(d["cx"] - 91) < 1 and abs(d["cy"] - 61) < 1


def test_sin_rojo_devuelve_none():
    assert detectar_rojo(imagen([]), W, H) is None

"""Detección del punto rojo en una imagen RGB565. Lógica pura, sin OpenCV ni numpy:
corre en el Pico (MicroPython) y en el PC (pruebas).

La imagen es la de la cámara: 2 bytes por píxel, byte alto primero (RGB565).
"""


def detectar_rojo(buf, ancho, alto, r_min=110, dif_min=60, area_min=2, radio=12, paso=1, excluir=None, y_min=0):
    """Busca el grupo de píxeles rojos más denso.

    Es rojo el píxel con R >= r_min, R - max(G, B) >= dif_min y G y B a lo sumo la mitad de R
    (escala 0-255; así el naranja y el rosa no cuentan).
    Con uno o dos píxeles sueltos de ruido, el centro se corre; por eso se calcula el centro
    de todos los rojos y se repite solo con los que están a `radio` píxeles de él.

    Devuelve {"cx", "cy", "area", "err_x", "err_y"} o None si no hay al menos `area_min`
    píxeles. err_x en [-1, 1]: negativo = a la izquierda del centro de la imagen.
    `paso` = 2 revisa un píxel de cada dos en cada eje (4 veces más rápido, menos fino).
    `excluir` = lista de (x, y): zonas (7 píxeles de radio) que se saltan, p. ej. una mancha roja fija del
    propio robot.

    `y_min` = primera fila que se mira (las de arriba se saltan): la misión pasa la fila del horizonte,
    porque por encima no hay piso y ahí solo hay paredes y objetos del fondo.

    Si hay VARIAS manchas rojas, se queda con la más densa (la de más píxeles juntos); no las promedia.
    """
    rojos = []
    excluir = excluir or ()
    for y in range(max(0, int(y_min)), alto, paso):
        base = y * ancho * 2
        for x in range(0, ancho, paso):
            i = base + x * 2
            hi = buf[i]
            lo = buf[i + 1]
            r = (hi >> 3) << 3
            if r < r_min:
                continue
            g = (((hi & 7) << 3) | (lo >> 5)) << 2
            b = (lo & 31) << 3
            m = g if g > b else b
            if r - m >= dif_min and m * 2 <= r:     # naranja y rosa tienen G o B altos: no son rojo
                if excluir and any(abs(x - ex) <= 7 and abs(y - ey) <= 7 for ex, ey in excluir):
                    continue
                rojos.append(y * ancho + x)     # un entero por píxel (una tupla gastaría mucha RAM en el Pico)
                if len(rojos) >= 1500:
                    break
        if len(rojos) >= 1500:
            break
    if len(rojos) * paso * paso < area_min:
        return None

    xs = [i % ancho for i in rojos]
    ys = [i // ancho for i in rojos]
    # Mancha más densa: se cuentan los píxeles por celdas de 8x8 y gana la celda con más rojo
    # (ella y sus 8 vecinas). Así dos manchas lejanas no se promedian en un punto vacío en medio.
    celda = 8
    cols = (ancho + celda - 1) // celda
    cuenta = {}
    for k in range(len(xs)):
        c = (ys[k] // celda) * cols + xs[k] // celda
        cuenta[c] = cuenta.get(c, 0) + 1
    mejor, mejor_n = None, -1
    for c in cuenta:
        fy, fx = divmod(c, cols)
        n = 0
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if 0 <= fx + dx < cols:
                    n += cuenta.get((fy + dy) * cols + fx + dx, 0)
        if n > mejor_n:
            mejor, mejor_n = c, n
    fy, fx = divmod(mejor, cols)
    vecinos = [k for k in range(len(xs))
               if abs(ys[k] // celda - fy) <= 1 and abs(xs[k] // celda - fx) <= 1]
    cx = sum(xs[k] for k in vecinos) / len(vecinos)
    cy = sum(ys[k] for k in vecinos) / len(vecinos)
    r2 = radio * radio
    cerca = [k for k in range(len(xs)) if (xs[k] - cx) ** 2 + (ys[k] - cy) ** 2 <= r2]
    if len(cerca) * paso * paso < area_min:
        return None
    cx = sum(xs[k] for k in cerca) / len(cerca)
    cy = sum(ys[k] for k in cerca) / len(cerca)
    return {
        "cx": cx,
        "cy": cy,
        "area": len(cerca) * paso * paso,
        "err_x": (cx - ancho / 2) / (ancho / 2),
        "err_y": (cy - alto / 2) / (alto / 2),
    }

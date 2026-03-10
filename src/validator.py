def validate_e14_data(data: dict) -> str:
    """
    Recibe el diccionario de datos extraídos por la cámara de segmentación
    (Nivel Mesa -> Lista de Partidos) y aplica validaciones.
    """
    estado = "OK"
    
    # 1. Validar que TOTAL_VOTOS_MESA <= TOTAL_SUFRAGANTES
    total_registrado_mesa = data.get("total_votos", 0)
    total_sufragantes = data.get("total_sufragantes", 0)
    
    if total_sufragantes > 0 and total_registrado_mesa > total_sufragantes:
        estado = "EXCESO_DE_VOTOS"
        return estado
        
    # 2. Validar que la sumatoria interna de CADA partido cuadre
    for partido in data.get("partidos", []):
        votos_lista = partido.get("votos_lista", 0)
        votos_candidatos = sum(partido.get("votos_candidatos", []))
        total_impreso = partido.get("total_partido", 0)
        
        # Si la suma de las partes no es igual al total impreso de la agrupación
        if (votos_lista + votos_candidatos) != total_impreso:
            # Tolerancia: a veces el OCR lee 0 si el cajón estaba vacío
            # pero si la diferencia es real, es error.
            if total_impreso > 0 or (votos_lista + votos_candidatos) > 0:
                estado = "ERROR_ARITMETICO_PARTIDO"
                break
        
    return estado

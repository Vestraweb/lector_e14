import cv2
import pytesseract
import re
import numpy as np

# Configuración obligatoria en Windows si no está en el PATH
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def preprocess_image(image_path: str):
    """
    Carga la imagen y le aplica filtros básicos (escala de grises, binarización)
    para mejorar el rendimiento del OCR.
    """
    # Leer en escala de grises
    image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError(f"No se pudo cargar la imagen: {image_path}")
        
    # Mejorar el contraste
    # Umbral adaptativo para resaltar texto sobre fondo que podría tener sombras
    processed_img = cv2.adaptiveThreshold(
        image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
    )
    
    return image, processed_img

def extract_text(image) -> str:
    """Aplica OCR sobre una imagen procesada."""
    # asumiendo idioma español
    # config: --psm 6 asume un solo bloque de texto uniforme
    from pathlib import Path
    import os
    base_dir = Path(__file__).parent.parent
    tessdata_dir = base_dir / "tessdata"
    
    # Configurar variable de entorno para que Tesseract lo detecte nativamente
    os.environ["TESSDATA_PREFIX"] = str(tessdata_dir)
    
    custom_config = r'--oem 3 --psm 6 -l spa'
    text = pytesseract.image_to_string(image, config=custom_config)
    return text

def parse_e14_data(text: str) -> dict:
    """
    Extrae información real de un E-14 procesado con OCR basándose en el estándar.
    """
    data = {
        "departamento": "", "municipio": "",
        "mesa": "", "zona": "", "puesto": "",
        "votos_por_candidato": [],
        "votos_blanco": 0, "votos_nulos": 0, "votos_no_marcados": 0,
        "total_votos": 0,
        "total_sufragantes": 0
    }
    
    votos_candidatos_tmp = []
    lines = text.split('\n')
    
    for line in lines:
        line_clean = line.strip().upper()
        if not line_clean:
            continue
            
        # Extraer Meta Info: "DEPARTAMENTO: 31 - VALLE"
        if 'DEPARTAMENTO' in line_clean and '-' in line_clean:
            match = re.search(r'DEPARTAMENTO\s*[:\.-]?\s*\d+\s*-\s*([A-Z\s]+)', line_clean)
            if match: data["departamento"] = match.group(1).strip()
            
        elif 'MUNICIPIO' in line_clean and '-' in line_clean:
            match = re.search(r'MUNICIPIO\s*[:\.-]?\s*\d+\s*-\s*([A-Z\s]+)', line_clean)
            if match: data["municipio"] = match.group(1).strip()
            
        # Ej: "ZONA: 05 PUESTO: 01 MESA: 005"
        elif 'MESA' in line_clean or 'ZONA' in line_clean:
            match_z = re.search(r'ZONA\s*[:\.-]?\s*(\d+)', line_clean)
            match_p = re.search(r'PUESTO\s*[:\.-]?\s*(\d+)', line_clean)
            match_m = re.search(r'MESA\s*[:\.-]?\s*(\d+)', line_clean)
            
            if match_z: data["zona"] = match_z.group(1)
            if match_p: data["puesto"] = match_p.group(1)
            if match_m: data["mesa"] = match_m.group(1)

        # Sufragantes "TOTAL VOTANTES FORMULARIO E-11: 170"
        elif 'E-11' in line_clean or 'VOTANTES' in line_clean:
            nums = re.findall(r'\b\d+\b', line_clean)
            # Ignorar el '11' del texto 'E-11'
            nums = [n for n in nums if n != '11']
            if nums: data["total_sufragantes"] = int(nums[-1])
            
        # Totales
        elif 'TOTAL VOTOS' in line_clean and 'MESA' in line_clean:
            nums = re.findall(r'\b\d+\b', line_clean)
            if nums: data["total_votos"] = int(nums[-1])
            
        # Nulos, Blancos, No marcados
        elif 'BLANCO' in line_clean:
            nums = re.findall(r'\b\d+\b', line_clean)
            if nums: data["votos_blanco"] = int(nums[-1])
        elif 'NULO' in line_clean:
            nums = re.findall(r'\b\d+\b', line_clean)
            if nums: data["votos_nulos"] = int(nums[-1])
        elif 'NO MARCADAS' in line_clean or 'NO MARCADOS' in line_clean:
            nums = re.findall(r'\b\d+\b', line_clean)
            if nums: data["votos_no_marcados"] = int(nums[-1])
            
        else:
            # Capturar lista de números finales que suelen ser votos de un candidato
            # si una fila termina en número, y la linea tiene más de 5 caracteres
            match = re.search(r'([A-Z\s\.]+?)\s+(\d+)$', line_clean)
            if match and len(match.group(1).strip()) > 3:
                val = int(match.group(2))
                # Filtro basico de OCR: descartar si lee años como 2026, identificadores gigantes
                if val < 2000:
                    votos_candidatos_tmp.append(val)
                    
    data["votos_por_candidato"] = votos_candidatos_tmp
    return data

def parse_party_block(text: str) -> dict:
    """
    Parsea el contenido de un solo bloque (Agrupación Política) extraído por OpenCV.
    """
    party_data = {
        "nombre_partido": "Desconocido",
        "votos_lista": 0,
        "votos_candidatos": [],
        "total_partido": 0
    }
    
    lines = text.split('\n')
    votos_candidatos_tmp = []
    
    for line in lines:
        line_clean = line.strip().upper()
        if not line_clean: continue
        
        # Reconocer el nombre del partido (suele estar junto a PARTIDO, MOVIMIENTO, COALICION)
        if 'PARTIDO' in line_clean or 'COALICIÓN' in line_clean or 'MOVIMIENTO' in line_clean:
            party_data["nombre_partido"] = line_clean.replace("PARTIDO", "").replace("COALICIÓN", "").replace("-", "").strip()
            
        # Votos por la lista
        if 'SOLO POR LA LISTA' in line_clean:
            nums = re.findall(r'\b\d+\b', line_clean)
            if nums: party_data["votos_lista"] = int(nums[-1])
            
        # Total Agrupación
        elif 'TOTAL AGRUPACIÓN' in line_clean or 'AGRUPACION' in line_clean:
            nums = re.findall(r'\b\d+\b', line_clean)
            if nums: party_data["total_partido"] = int(nums[-1])
            
        else:
            # Buscar formato de votos a candidatos: "101    o    2" o "113     5"
            # Las líneas con números cortos separados
            nums = re.findall(r'\b\d+\b', line_clean)
            # Validar si son pares de (codigo_candidato, votos)
            if len(nums) >= 2:
                # El último número suele ser el voto si el primero es un ID candidato (100+)
                if len(nums[0]) >= 3: # ej '101'
                    val = int(nums[-1])
                    if val < 1000: # sanidad OCR
                        votos_candidatos_tmp.append(val)
                        
    party_data["votos_candidatos"] = votos_candidatos_tmp
    return party_data

def segment_and_process_image(image_path: str) -> dict:
    """
    Función principal nueva. 
    1. Extrae los metadatos de la cabecera (Mesa, Puesto).
    2. Recorta la imagen en bloques (Partidos) basándose en los contornos negros de la tabla.
    3. Pasa OCR a cada bloque.
    """
    # Leer en escala de grises
    image = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError(f"No se pudo cargar la imagen: {image_path}")
        
    # Mejorar el contraste global para OCR de la cabecera
    proc_img_global = cv2.adaptiveThreshold(
        image, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
    )
    
    # 1. Extraer cabecera general (los primeros 30% de la imagen superior)
    height, width = image.shape
    header_crop = proc_img_global[0:int(height*0.3), 0:width]
    header_text = extract_text(header_crop)
    
    mesa_data = parse_e14_data(header_text)  # Reutilizamos el antiguo parser para la cabecera
    
    # 2. Segmentación de contornos para aislar cajas de partidos
    # Invertir para encontrar contornos (cajas negras se vuelven blancas)
    _, thresh = cv2.threshold(image, 200, 255, cv2.THRESH_BINARY_INV)
    
    # Kernel horizontal para dilatar las lineas de las tablas y conectar cajas rotas
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (50, 5))
    dilated = cv2.dilate(thresh, kernel, iterations=2)
    
    contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    
    partidos_encontrados = []
    
    # Filtrar cajas que sean suficientemente grandes como para ser un partido
    # Aproximadamente un cuadro rectangulo ancho
    min_w, min_h = width * 0.4, height * 0.1
    
    # Ordenar contornos de arriba a abajo
    bounding_boxes = [cv2.boundingRect(c) for c in contours]
    bounding_boxes = sorted(bounding_boxes, key=lambda b: b[1])  # sort by y
    
    for x, y, w, h in bounding_boxes:
        if w > min_w and h > min_h:
            # Es probable que sea una caja de un partido
            # Cortar la caja original (mejorada)
            party_crop = proc_img_global[y:y+h, x:x+w]
            
            # Pasar OCR a este pedacito miniatura
            party_text = extract_text(party_crop)
            party_json = parse_party_block(party_text)
            
            if len(party_json["nombre_partido"]) > 3:
                partidos_encontrados.append(party_json)
            
    # Adjuntar a metadatos de la mesa
    mesa_data["partidos"] = partidos_encontrados
    
    # Si por alguna razon OpenCV falla en encontrar cajas o no se capturaron bien:
    if not partidos_encontrados:
        # Fallback de lectura full-text
        full_text = extract_text(proc_img_global)
        mesa_data["partidos"] = [parse_party_block(full_text)]
        
    return mesa_data

def process_e14_image(image_path: str) -> dict:
    try:
        return segment_and_process_image(image_path)
    except Exception as e:
        print(f"Error procesando OCR de {image_path}: {e}")
        return {}


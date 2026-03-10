import os
import glob
import pandas as pd
from pathlib import Path
import json

from pdf_to_image import process_pdfs
from ocr_processor import process_e14_image
from validator import validate_e14_data

def main():
    base_dir = Path(__file__).parent.parent
    pdf_dir = base_dir / "data" / "pdf"
    img_dir = base_dir / "data" / "images"
    out_dir = base_dir / "output"
    
    print("====================================")
    print("   Lector de Formularios E-14       ")
    print("====================================")
    
    # Asegurar que existan los directorios
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_dir.mkdir(parents=True, exist_ok=True)
    
    # 1. Convertir PDFs
    print(f"\n[1/4] Buscando y convirtiendo PDFs en {pdf_dir}...")
    import random
    # Optional check: If no PDFs, create a dummy image for testing end to end pipeline
    pdf_files = list(pdf_dir.glob("*.pdf"))
    images = []
    if len(pdf_files) > 0:
        images = process_pdfs(str(pdf_dir), str(img_dir), base_dir)
    else:
        print(">> ATENCIÓN: No hay PDFs en la carpeta. Buscaremos imágenes sueltas de prueba.")
        # Try to find loose images to keep pipeline alive for testing
        images = [str(p) for p in img_dir.glob("*.png")] + [str(p) for p in img_dir.glob("*.jpg")]
        
    if not images:
        print(">> ATENCIÓN: No hay imágenes a procesar. Cierra el programa y añade PDFs o imágenes.")
        # Generar imagen fake
        print(">> Generando imagen falsa temporal para propósitos de demostración...")
        import cv2
        import numpy as np
        img_dir.mkdir(parents=True, exist_ok=True)
        fake_path = str(img_dir / "fake_e14_test_page_1.png")
        fake_img = np.zeros((800, 600, 3), dtype=np.uint8)
        cv2.putText(fake_img, "Formulario E-14 Falso", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        cv2.imwrite(fake_path, fake_img)
        images.append(fake_path)
        
    # 2. Aplicar OCR
    print(f"\n[2/4] Aplicando OCR a {len(images)} imágenes...")
    resultados = []
    
    for idx, img_path in enumerate(images):
        print(f"  -> Procesando {idx+1}/{len(images)}: {Path(img_path).name}")
        data = process_e14_image(img_path)
        
        # Guardar metadatos del archivo origen
        data["archivo_imagen"] = Path(img_path).name
        # Intentar inferir origin pdf
        base_pdf = Path(img_path).stem.split('_page_')[0] + '.pdf'
        data["archivo_pdf"] = base_pdf
        
        # Validar Consistencia con el nuevo validador por bloque
        estado = validate_e14_data(data)
        data["estado_validacion"] = estado
        
        # Desenrollar la jerarquía: Una fila por partido
        partidos = data.pop("partidos", [])
        if not partidos:
             resultados.append(data.copy())
        else:
            for p in partidos:
                fila = data.copy()
                fila.update(p)
                resultados.append(fila)
        
    # 4. Generar Resultados y Reportes
    print("\n[3/4] Generando dataset estructurado...")
    df = pd.DataFrame(resultados)
    
    # Reordenar columnas para legibilidad
    column_order = [
        "archivo_pdf", "archivo_imagen", "departamento", "municipio", "zona", "puesto", "mesa",
        "nombre_partido", "votos_lista", "votos_candidatos", "total_partido",
        "votos_blanco", "votos_nulos", "votos_no_marcados",
        "total_votos", "total_sufragantes", "estado_validacion"
    ]
    
    # Llenar missing errors and schema
    for col in column_order:
        if col not in df.columns:
            df[col] = None
            
    # Expandir listas de candidatos si es necesario para el CSV
    if "votos_candidatos" in df.columns:
        df["votos_candidatos"] = df["votos_candidatos"].apply(lambda x: json.dumps(x) if isinstance(x, list) else json.dumps([]))
    
    df = df[column_order]
    
    out_csv = out_dir / "resultados_e14.csv"
    df.to_csv(out_csv, index=False, encoding='utf-8')
    
    print(f"\n[4/4] Proceso Completado. Resultados guardados en: {out_csv}")
    print(f"Total procesados: {len(resultados)}")
    errores = len(df[df['estado_validacion'] != 'OK'])
    print(f"Total con anomalías: {errores}")

if __name__ == "__main__":
    main()

import os
from pathlib import Path
from pdf2image import convert_from_path

def process_pdfs(pdf_dir: str, output_image_dir: str, base_dir: Path, dpi: int = 300) -> list[str]:
    """
    Lee todos los PDFs en la carpeta pdf_dir, los convierte a imágenes (PNG) 
    y los guarda en output_image_dir.
    
    Retorna una lista con las rutas de las imágenes generadas.
    """
    pdf_path = Path(pdf_dir)
    img_path = Path(output_image_dir)
    
    # Crear carpeta si no existe
    img_path.mkdir(parents=True, exist_ok=True)
    
    generated_images = []
    
    # Buscar todos los PDFs
    for pdf_file in pdf_path.glob("*.pdf"):
        print(f"Procesando: {pdf_file.name}")
        
        try:
            # Apuntar a la version local de poppler instalada por el asistente
            poppler_local_path = base_dir / "poppler" / "poppler-24.08.0" / "Library" / "bin"
            if poppler_local_path.exists():
                pages = convert_from_path(str(pdf_file), dpi=dpi, poppler_path=str(poppler_local_path))
            else:
                pages = convert_from_path(str(pdf_file), dpi=dpi)
            
            for i, page in enumerate(pages):
                # Generar nombre del archivo: nombre_pdf_pagina_X.png
                base_name = pdf_file.stem
                img_name = f"{base_name}_page_{i+1}.png"
                img_dest = img_path / img_name
                
                # Guardar imagen
                page.save(str(img_dest), "PNG")
                generated_images.append(str(img_dest))
                print(f"  -> Guardada: {img_name}")
                
        except Exception as e:
            print(f"Error procesando {pdf_file.name}: {e}")
            
    return generated_images

if __name__ == "__main__":
    # Prueba local simple
    base_dir = Path(__file__).parent.parent
    pdfs = base_dir / "data" / "pdf"
    imgs = base_dir / "data" / "images"
    print("Iniciando conversión...")
    images = process_pdfs(str(pdfs), str(imgs), base_dir)
    print(f"Conversión finalizada. {len(images)} imágenes generadas.")

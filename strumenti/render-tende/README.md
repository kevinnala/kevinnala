# Render di tende in 3D

Genera tende realistiche (onda passo 8/6, fettuccia) con Blender/Cycles, su sfondo trasparente e in tinta neutra: il colore del tessuto si applica dopo, moltiplicando.

    pip install bpy numpy pillow
    python stanza.py

`tenda.py` riceve un JSON con teli, sostegno e calibrazione della camera sulla foto della stanza (posizione di pavimento, soffitto e centro in frazioni dell'immagine).

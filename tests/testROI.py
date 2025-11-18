# Valores iniciales de saliencia
saliency = {'A': 0.9, 'B': 0.6, 'C': 0.3}

for t in range(3):  # 3 ciclos atencionales
    winner = max(saliency, key=saliency.get)
    print(f"Atención en: {winner}")

    # Aplicar inhibición de retorno
    saliency[winner] *= 0.1  # reduce sensibilidad

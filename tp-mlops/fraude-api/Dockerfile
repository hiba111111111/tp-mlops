# 1. Image de depart
FROM python:3.12-slim
# 2. Dossier de travail
WORKDIR /app
# 3. Les bibliotheques d'abord
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# 4. Puis le code et le modele
COPY api/ ./api/
COPY models/ ./models/
# 5. Port et commande de demarrage
EXPOSE 8000
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]

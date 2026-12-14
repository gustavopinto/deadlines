FROM nginx:alpine

# Site estático: página + dados das conferências
COPY index.html /usr/share/nginx/html/
COPY data/ /usr/share/nginx/html/data/

# Template de configuração do nginx (a porta vem do Railway via $PORT)
COPY nginx.conf.template /etc/nginx/templates/default.conf.template

# Railway injeta PORT; default 8080 para rodar local
ENV PORT=8080

# Notificações de sugestões via ntfy. Defina NTFY_TOPIC no Railway
# com um nome difícil de adivinhar (ex.: se-deadlines-8f3k2q9x).
ENV NTFY_URL=https://ntfy.sh \
    NTFY_HOST=ntfy.sh \
    NTFY_TOPIC=defina-o-topico
EXPOSE 8080

CMD ["nginx", "-g", "daemon off;"]

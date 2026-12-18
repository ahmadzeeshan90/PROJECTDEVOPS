# PHP API gateway: Angular (nginx) -> PHP gateway -> Flask model service
FROM php:8.3-apache

# Listen on 8080 so Apache can run as the unprivileged www-data user
RUN sed -i 's/^Listen 80$/Listen 8080/' /etc/apache2/ports.conf \
 && sed -i 's/<VirtualHost \*:80>/<VirtualHost *:8080>/' /etc/apache2/sites-available/000-default.conf \
 && printf '<Directory /var/www/html>\n    AllowOverride None\n    Require all granted\n    FallbackResource /index.php\n</Directory>\nServerTokens Prod\nServerSignature Off\n' \
      > /etc/apache2/conf-available/gateway.conf \
 && a2enconf gateway \
 && mv "$PHP_INI_DIR/php.ini-production" "$PHP_INI_DIR/php.ini" \
 && printf 'expose_php=Off\nopcache.enable=1\nopcache.validate_timestamps=0\n' > "$PHP_INI_DIR/conf.d/gateway.ini" \
 && docker-php-ext-install -j"$(nproc)" pdo_mysql \
 && docker-php-ext-enable opcache \
 && install -d -o www-data -g www-data /tmp/gateway-cache

COPY --chown=root:root src/ /var/www/src/
COPY --chown=root:root public/ /var/www/html/
COPY --chown=root:root db/ /var/www/db/

ENV MODEL_API_URL=http://backend:5000 \
    GATEWAY_CACHE_DIR=/tmp/gateway-cache \
    CORS_ORIGINS=http://localhost:4200,http://localhost:8081

USER www-data
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=3s --start-period=5s --retries=5 \
  CMD php -r 'exit(@file_get_contents("http://127.0.0.1:8080/api/gateway/routes") === false ? 1 : 0);'

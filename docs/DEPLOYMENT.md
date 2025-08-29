# Инструкции по развертыванию

## 🚀 Быстрое развертывание

### 1. Docker Compose (рекомендуется для разработки)

```bash
# Клонирование репозитория
git clone <repository-url>
cd test-code-application

# Запуск
docker-compose up -d

# Проверка статуса
docker-compose ps

# Просмотр логов
docker-compose logs -f

# Остановка
docker-compose down
```

### 2. Docker (для продакшена)

```bash
# Сборка образа
docker build -t test-code-application:latest .

# Запуск контейнера
docker run -d \
  --name test-code-app \
  -p 8000:8000 \
  -e MAX_WORKERS=8 \
  -e DEFAULT_TIMEOUT=30 \
  -e MAX_CPU_PERCENT=80 \
  -e MAX_MEMORY_MB=1024 \
  -e MAX_EXECUTION_TIME=60 \
  -e ENABLE_NETWORK=false \
  --security-opt no-new-privileges \
  --cap-drop ALL \
  --read-only \
  --tmpfs /tmp/code_execution:noexec,nosuid,size=200m \
  test-code-application:latest
```

## 🔧 Продакшен развертывание

### 1. Настройка переменных окружения

Создайте файл `.env`:

```bash
# Основные настройки
MAX_WORKERS=8
DEFAULT_TIMEOUT=30
DEFAULT_LANG_VERSION=3.11
DEFAULT_ENVIRONMENT=default

# Безопасность
MAX_CPU_PERCENT=80
MAX_MEMORY_MB=1024
MAX_EXECUTION_TIME=60
ENABLE_NETWORK=false

# Пути
REQUIREMENTS_DIR=/app/requirements
TEMP_DIR=/tmp/code_execution

# Логирование
LOG_LEVEL=INFO
```

### 2. Docker Compose для продакшена

Создайте `docker-compose.prod.yml`:

```yaml
version: '3.8'

services:
  test-code-api:
    build: .
    ports:
      - "8000:8000"
    env_file:
      - .env
    volumes:
      - ./requirements:/app/requirements:ro
      - ./logs:/app/logs
    security_opt:
      - no-new-privileges:true
    cap_drop:
      - ALL
    read_only: true
    tmpfs:
      - /tmp/code_execution:noexec,nosuid,size=200m
    deploy:
      resources:
        limits:
          cpus: '2.0'
          memory: 2G
        reservations:
          cpus: '1.0'
          memory: 1G
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/v1/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    depends_on:
      - test-code-api
    restart: unless-stopped
```

### 3. Nginx конфигурация

Создайте `nginx.conf`:

```nginx
events {
    worker_connections 1024;
}

http {
    upstream test_code_api {
        server test-code-api:8000;
    }

    server {
        listen 80;
        server_name your-domain.com;
        return 301 https://$server_name$request_uri;
    }

    server {
        listen 443 ssl http2;
        server_name your-domain.com;

        ssl_certificate /etc/nginx/ssl/cert.pem;
        ssl_certificate_key /etc/nginx/ssl/key.pem;

        # Безопасность SSL
        ssl_protocols TLSv1.2 TLSv1.3;
        ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512;
        ssl_prefer_server_ciphers off;

        # Заголовки безопасности
        add_header X-Frame-Options DENY;
        add_header X-Content-Type-Options nosniff;
        add_header X-XSS-Protection "1; mode=block";

        location / {
            proxy_pass http://test_code_api;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;

            # Таймауты
            proxy_connect_timeout 60s;
            proxy_send_timeout 60s;
            proxy_read_timeout 60s;
        }

        # Ограничение размера запроса
        client_max_body_size 10M;
    }
}
```

## 🐳 Kubernetes развертывание

### 1. Namespace

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: test-code-app
```

### 2. ConfigMap

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: test-code-config
  namespace: test-code-app
data:
  MAX_WORKERS: "8"
  DEFAULT_TIMEOUT: "30"
  MAX_CPU_PERCENT: "80"
  MAX_MEMORY_MB: "1024"
  MAX_EXECUTION_TIME: "60"
  ENABLE_NETWORK: "false"
  LOG_LEVEL: "INFO"
```

### 3. Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: test-code-api
  namespace: test-code-app
spec:
  replicas: 3
  selector:
    matchLabels:
      app: test-code-api
  template:
    metadata:
      labels:
        app: test-code-api
    spec:
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        fsGroup: 1000
      containers:
      - name: test-code-api
        image: test-code-application:latest
        ports:
        - containerPort: 8000
        envFrom:
        - configMapRef:
            name: test-code-config
        resources:
          requests:
            memory: "512Mi"
            cpu: "500m"
          limits:
            memory: "1Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /api/v1/health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /api/v1/health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
        volumeMounts:
        - name: requirements
          mountPath: /app/requirements
          readOnly: true
        - name: temp-dir
          mountPath: /tmp/code_execution
      volumes:
      - name: requirements
        configMap:
          name: requirements-config
      - name: temp-dir
        emptyDir:
          sizeLimit: 200Mi
```

### 4. Service

```yaml
apiVersion: v1
kind: Service
metadata:
  name: test-code-service
  namespace: test-code-app
spec:
  selector:
    app: test-code-api
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: ClusterIP
```

### 5. Ingress

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: test-code-ingress
  namespace: test-code-app
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
spec:
  tls:
  - hosts:
    - your-domain.com
    secretName: test-code-tls
  rules:
  - host: your-domain.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: test-code-service
            port:
              number: 80
```

## 🔒 Безопасность

### 1. Сетевая безопасность

```bash
# Ограничение доступа по IP
iptables -A INPUT -p tcp --dport 8000 -s 192.168.1.0/24 -j ACCEPT
iptables -A INPUT -p tcp --dport 8000 -j DROP

# Или через UFW
ufw allow from 192.168.1.0/24 to any port 8000
ufw deny 8000
```

### 2. SSL/TLS сертификаты

```bash
# Let's Encrypt
certbot certonly --standalone -d your-domain.com

# Самоподписанный сертификат
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout private.key -out certificate.crt
```

### 3. Мониторинг безопасности

```yaml
# Prometheus конфигурация
apiVersion: v1
kind: ConfigMap
metadata:
  name: prometheus-config
data:
  prometheus.yml: |
    global:
      scrape_interval: 15s
    scrape_configs:
    - job_name: 'test-code-api'
      static_configs:
      - targets: ['test-code-service:80']
      metrics_path: /metrics
```

## 📊 Мониторинг и логирование

### 1. Prometheus + Grafana

```yaml
# Prometheus Deployment
apiVersion: apps/v1
kind: Deployment
metadata:
  name: prometheus
spec:
  template:
    spec:
      containers:
      - name: prometheus
        image: prom/prometheus
        ports:
        - containerPort: 9090
        volumeMounts:
        - name: config
          mountPath: /etc/prometheus
      volumes:
      - name: config
        configMap:
          name: prometheus-config
```

### 2. ELK Stack

```yaml
# Elasticsearch
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: elasticsearch
spec:
  serviceName: elasticsearch
  replicas: 3
  template:
    spec:
      containers:
      - name: elasticsearch
        image: docker.elastic.co/elasticsearch/elasticsearch:7.17.0
        env:
        - name: discovery.type
          value: single-node
```

## 🔄 CI/CD Pipeline

### 1. GitHub Actions

```yaml
name: Deploy to Production

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v2
    
    - name: Build Docker image
      run: |
        docker build -t test-code-application:${{ github.sha }} .
        docker tag test-code-application:${{ github.sha }} test-code-application:latest
    
    - name: Deploy to Kubernetes
      run: |
        kubectl set image deployment/test-code-api test-code-api=test-code-application:${{ github.sha }} -n test-code-app
        kubectl rollout status deployment/test-code-api -n test-code-app
```

### 2. GitLab CI

```yaml
stages:
  - test
  - build
  - deploy

test:
  stage: test
  script:
    - make test
    - make lint

build:
  stage: build
  script:
    - docker build -t $CI_REGISTRY_IMAGE:$CI_COMMIT_SHA .
    - docker push $CI_REGISTRY_IMAGE:$CI_COMMIT_SHA

deploy:
  stage: deploy
  script:
    - kubectl set image deployment/test-code-api test-code-api=$CI_REGISTRY_IMAGE:$CI_COMMIT_SHA -n test-code-app
    - kubectl rollout status deployment/test-code-api -n test-code-app
```

## 🚨 Устранение неполадок

### 1. Проверка логов

```bash
# Docker
docker logs test-code-app

# Kubernetes
kubectl logs -f deployment/test-code-api -n test-code-app

# Docker Compose
docker-compose logs -f
```

### 2. Проверка статуса

```bash
# Docker
docker ps
docker stats test-code-app

# Kubernetes
kubectl get pods -n test-code-app
kubectl describe pod <pod-name> -n test-code-app
```

### 3. Перезапуск сервиса

```bash
# Docker
docker restart test-code-app

# Kubernetes
kubectl rollout restart deployment/test-code-api -n test-code-app

# Docker Compose
docker-compose restart
```

## 📈 Масштабирование

### 1. Горизонтальное масштабирование

```bash
# Kubernetes
kubectl scale deployment test-code-api --replicas=5 -n test-code-app

# Docker Compose
docker-compose up -d --scale test-code-api=3
```

### 2. Автомасштабирование

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: test-code-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: test-code-api
  minReplicas: 3
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

## 🔧 Обновление

### 1. Rolling Update

```bash
# Kubernetes
kubectl set image deployment/test-code-api test-code-api=test-code-application:v2.0.0 -n test-code-app
kubectl rollout status deployment/test-code-api -n test-code-app

# Docker
docker pull test-code-application:latest
docker stop test-code-app
docker rm test-code-app
docker run -d --name test-code-app [options] test-code-application:latest
```

### 2. Blue-Green Deployment

```yaml
# Создание нового deployment
apiVersion: apps/v1
kind: Deployment
metadata:
  name: test-code-api-v2
spec:
  replicas: 3
  # ... остальная конфигурация
```

## 📋 Чек-лист развертывания

- [ ] Создан файл `.env` с корректными настройками
- [ ] Настроены SSL сертификаты
- [ ] Настроен Nginx (если используется)
- [ ] Настроен мониторинг
- [ ] Настроено логирование
- [ ] Настроены бэкапы
- [ ] Протестированы все эндпоинты
- [ ] Настроены алерты
- [ ] Документированы процедуры обновления
- [ ] Настроено резервное копирование данных

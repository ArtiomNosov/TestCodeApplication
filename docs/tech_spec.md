# tz-main.md

ТЕХНИЧЕСКОЕ ЗАДАНИЕ

Система безопасного исполнения кода

Sandbox Code Executor



Версия: 2.0

Дата: Февраль 2026



## 1. Введение

### 1.1 Назначение системы

Система предназначена для безопасного исполнения кода, сгенерированного LLM (Large Language Models). Система обеспечивает изолированную среду выполнения с контролем ресурсов и сетевого доступа.

### 1.2 Основные функции

- Синхронное и асинхронное исполнение кода
- Поддержка 10 популярных языков программирования
- **Изоляция на уровне процесса (SandboxFusion: overlayfs + chroot + cgroups + namespaces)**
- Контроль ресурсов (CPU, память, время выполнения)
- Управляемый сетевой доступ
- Временная файловая система

### 1.3 Поддерживаемые языки

| #  | Язык       | Runtime                   |
| -- | ---------- | ------------------------- |
| 1  | Python     | Python 3.12               |
| 2  | JavaScript | Node.js 22                |
| 3  | TypeScript | Node.js 22 + TypeScript 5 |
| 4  | Java       | OpenJDK 21                |
| 5  | C++        | GCC 13                    |
| 6  | C#         | .NET 8                    |
| 7  | Go         | Go 1.22                   |
| 8  | Rust       | Rust 1.75                 |
| 9  | Ruby       | Ruby 3.3                  |
| 10 | PHP        | PHP 8.3                   |



## 2. Архитектура системы

### 2.1 Компоненты

| Компонент         | Назначение                                          | Технология                             |
| ----------------- | --------------------------------------------------- | -------------------------------------- |
| API Gateway       | REST API, валидация, управление окружениями         | Go                                     |
| Worker            | Исполнение кода, управление задачами и результатами | Go                                     |
| Redis             | Очереди задач, кэш, pub/sub                         | Redis 7                                |
| **SandboxFusion** | **Изоляция + исполнение кода**                      | **SandboxFusion (Docker, privileged)** |

### 2.2 Технологический стек изоляции

| Уровень             | Технология                                               | Назначение                                                                   |
| ------------------- | -------------------------------------------------------- | ---------------------------------------------------------------------------- |
| Оркестрация         | Docker (контейнер SandboxFusion в режиме `--privileged`) | Развёртывание SandboxFusion как сервиса и предоставление HTTP API            |
| Файловая изоляция   | OverlayFS + `chroot`                                     | Одноразовая FS (lowerdir=/, upperdir в tmpfs), уничтожается после выполнения |
| Процессная изоляция | PID namespace (`unshare --pid --fork --mount-proc`)      | Процессы sandbox не видят процессы хоста                                     |
| Сетевая изоляция    | Network namespace (`ip netns`)                           | Отдельный netns на запуск; режимы: NAT или полная изоляция (`--no-bridge`)   |
| Ресурсные лимиты    | cgroups v1 (memory, cpu)                                 | Ограничение RAM и CPU на выполнение                                          |

> Примечание: в отличие от VM-подхода (Kata/Firecracker), SandboxFusion **не** предоставляет отдельное ядро на выполнение и аппаратную изоляцию; все sandbox-исполнения разделяют ядро хоста.

### 2.3 Взаимодействие компонентов

1. Клиент отправляет запрос на исполнение кода в API Gateway
2. API Gateway валидирует запрос и создаёт задачу в Redis
3. Worker забирает задачу из очереди Redis
4. Worker отправляет HTTP-запрос к SandboxFusion `POST /run_code`
5. Код исполняется в изолированном окружении (overlayfs + chroot + PID/network namespace + cgroups)
6. Worker собирает результат (stdout/stderr) и сохраняет в Redis
7. Клиент получает результат через API Gateway



## 3. Функциональные требования

### 3.1 Параметры нагрузки

| Параметр             | Значение                  |
| -------------------- | ------------------------- |
| Запросов в минуту    | 100-300                   |
| Параллельных сессий  | 20-50                     |
| Время исполнения     | от миллисекунд до 5 минут |
| Хранение результатов | 4 часа                    |

### 3.2 Ресурсные лимиты на задачу

| Ресурс                  | Лимит      |
| ----------------------- | ---------- |
| Память                  | 256 MB     |
| CPU                     | 1 ядро     |
| Таймаут (sync)          | 30 секунд  |
| Таймаут (async)         | 300 секунд |
| Stdout/Stderr           | 2 MB       |
| Количество файлов       | 20         |
| Размер файла            | 1 MB       |
| Суммарный размер файлов | 5 MB       |

### 3.3 Режимы исполнения

| Режим               | Endpoint         | Описание                                   |
| ------------------- | ---------------- | ------------------------------------------ |
| Синхронный          | POST /execute    | Ожидание результата в ответе, макс. 30 сек |
| Асинхронный (code)  | POST /jobs/code  | Inline код, до 5 минут                     |
| Асинхронный (files) | POST /jobs/files | Множество файлов + команда запуска         |



## 4. API Endpoints

### 4.1 Сводка endpoints

| Method | Endpoint           | Описание              |
| ------ | ------------------ | --------------------- |
| GET    | /environments      | Список окружений      |
| POST   | /environments      | Создать окружение     |
| PUT    | /environments/{id} | Обновить окружение    |
| DELETE | /environments/{id} | Удалить окружение     |
| POST   | /execute           | Sync исполнение       |
| POST   | /jobs/code         | Async задача (inline) |
| GET    | /jobs/code         | Список задач          |
| GET    | /jobs/code/{id}    | Статус задачи         |
| DELETE | /jobs/code/{id}    | Отмена задачи         |
| POST   | /jobs/files        | Async задача (файлы)  |
| GET    | /jobs/files        | Список задач          |
| GET    | /jobs/files/{id}   | Статус задачи         |
| DELETE | /jobs/files/{id}   | Отмена задачи         |
| GET    | /health            | Health check          |
| GET    | /stats             | Статистика системы    |



## 5. Безопасность

### 5.1 Уровни защиты

| Уровень             | Мера                            | Описание                                                                                         |
| ------------------- | ------------------------------- | ------------------------------------------------------------------------------------------------ |
| Файловая изоляция   | OverlayFS + `chroot`            | Одноразовая FS: lowerdir=/ (read-only), upperdir в tmpfs; уничтожается после выполнения          |
| Процессная изоляция | PID namespace (`unshare --pid`) | Процессы внутри sandbox изолированы от процессов хоста                                           |
| Сетевая изоляция    | Network namespace (`ip netns`)  | Отдельный netns на запуск; режим NAT (контролируемый доступ) или `--no-bridge` (полная изоляция) |
| Ресурсы             | cgroups (memory/cpu)            | `memory.limit_in_bytes`, `cpu.cfs_quota_us`/`cpu.cfs_period_us`                                  |
| Процессы            | pids-limit через cgroups        | Ограничение числа процессов (защита от fork bomb)                                                |
| Пользователь        | non-root внутри `chroot`        | Запуск кода от непривилегированного пользователя в изолированном rootfs                          |

> Ограничения подхода: SandboxFusion (lite) не даёт отдельного ядра на выполнение и аппаратной изоляции VT-x/AMD-V, а также не предоставляет встроенную seccomp-фильтрацию системных вызовов.

### 5.2 Параметры запуска исполнения

Вместо непосредственного `docker run` для каждого job Worker взаимодействует с SandboxFusion по HTTP.

Пример вызова:

- `POST http://sandbox-fusion:8080/run_code`
- Тело (пример):

```json
{ "code": "print('Hello')", "language": "python", "run_timeout": 30 }
```

Ответ SandboxFusion (примерная форма):

```json
{
  "status": "ok",
  "compile_result": { "stdout": "", "stderr": "", "return_code": 0 },
  "run_result": {
    "stdout": "Hello\n",
    "stderr": "",
    "return_code": 0,
    "execution_time_ms": 12
  }
}
```

> Примечание: конкретные поля ответа/ошибок уточняются по API SandboxFusion, но Worker обязан нормализовать результат в формат, используемый системой (stdout/stderr/exit\_code/таймаут).



## 6. Развёртывание

### 6.1 Требования к хосту

| Требование | Значение                                                                                                         |
| ---------- | ---------------------------------------------------------------------------------------------------------------- |
| OS         | Linux (Ubuntu 20.04+ рекомендуется; допустимы другие дистрибутивы при наличии OverlayFS, namespaces, cgroups v1) |
| Kernel     | Linux 5.4+                                                                                                       |
| Docker     | 24.0+                                                                                                            |
| Привилегии | Возможность запуска контейнеров с `--privileged` (для mount/chroot/cgroups/ip netns внутри SandboxFusion)        |

> Требования VT-x/AMD-V и nested virtualization отсутствуют.

### 6.2 Компоненты развёртывания

Система развёртывается через Docker Compose:

- Redis — хранение очередей и данных
- API Gateway — единственный внешний порт (8080)
- Workers — масштабируются через `docker compose --scale`
- **SandboxFusion — отдельный сервис** (HTTP API для исполнения кода; запускается в `--privileged`)

### 6.3 Конфигурация

| Параметр           | Default   | Описание                   |
| ------------------ | --------- | -------------------------- |
| API\_PORT          | 8080      | Порт API Gateway           |
| WORKER\_POOL\_SIZE | 10        | Goroutines на worker       |
| DEFAULT\_TIMEOUT   | 30        | Таймаут по умолчанию (сек) |
| MAX\_TIMEOUT       | 300       | Максимальный таймаут (сек) |
| QUEUE\_TIMEOUT     | 300       | Таймаут очереди (сек)      |
| MEMORY\_LIMIT      | 268435456 | Лимит памяти (байты)       |
| STDOUT\_MAX\_SIZE  | 2097152   | Лимит вывода (байты)       |



## 7. Мониторинг

### 7.1 Health Checks

GET /health — проверка работоспособности сервиса.

Проверяется: подключение к Redis, API Gateway (для workers), доступность SandboxFusion (для workers).

### 7.2 Статистика

GET /stats — агрегированная статистика системы.

Включает: количество задач по статусам, число workers, текущие задачи.

### 7.3 Логирование

Формат: JSON.

Уровни: INFO, WARN, ERROR.

Просмотр: `docker compose logs`.



## 8. Приложения

Детальные спецификации компонентов представлены в отдельных документах:

- ТЗ API Gateway — детальное описание API и логики
- ТЗ Worker — детальное описание исполнения задач

---

# tz-worker.md

ТЕХНИЧЕСКОЕ ЗАДАНИЕ



Worker

Компонент системы безопасного исполнения кода



Версия: 2.0

Дата: Февраль 2026



## 1. Назначение

Worker — компонент, отвечающий за исполнение кода в изолированной среде.



Основные функции:

- Получение задач из очередей Redis
- Подготовка workspace (файлы, stdin)
- **Запуск исполнения кода через SandboxFusion (HTTP API /run\_code)**
- Контроль таймаутов
- Сбор результатов (stdout, stderr, exit\_code)
- Обновление статусов в Redis
- Graceful shutdown с возвратом задач в очередь



## 2. Архитектура

### 2.1 Компоненты Worker

| Компонент                | Назначение                                                                |
| ------------------------ | ------------------------------------------------------------------------- |
| Config Loader            | Загрузка конфигурации                                                     |
| Redis Client             | Подключение к Redis                                                       |
| **SandboxFusion Client** | **Вызов SandboxFusion HTTP API (/run\_code), обработка ответов и ошибок** |
| Job Fetcher              | Получение задач из очередей                                               |
| Executor Pool            | Пул goroutines для исполнения                                             |
| Result Handler           | Сохранение результатов                                                    |

### 2.2 Concurrency модель

- Worker запускает `pool_size` goroutines
- Каждая goroutine обрабатывает одну задачу
- По умолчанию `pool_size = 10`
- Параметр конфигурируемый

### 2.3 Deployment модель

- Worker работает в Docker контейнере
- Масштабирование через `docker compose --scale`
- Несколько Worker-контейнеров + goroutine pool внутри каждого



## 3. Job Lifecycle

### 3.1 Получение задачи

Worker использует BRPOP для получения задач из очередей:

```
BRPOP queue:jobs:code queue:jobs:files
```



Очереди обрабатываются раздельно:

- `queue:jobs:code` — inline код
- `queue:jobs:files` — множество файлов



### 3.2 Проверка queue timeout

При получении задачи проверяется:

`created_at + queue_timeout < now?`



Если timeout истёк — задача удаляется без исполнения.



### 3.3 Обновление статуса

При начале исполнения:

- `status → running`
- `started_at → текущее время`
- `worker_id → ID текущего worker`



### 3.4 Подготовка workspace

Для каждой задачи создаётся временная директория:

`/tmp/workspaces/{job_id}/`



Для `/jobs/code`:

- Создаётся файл с кодом (`main.py`, `main.js`, etc.)



Для `/jobs/files`:

- Все файлы из массива записываются в workspace
- Поддерживаются вложенные директории
- Base64 файлы декодируются



### 3.5 Запуск исполнения (SandboxFusion)

Worker **не** запускает отдельный docker-контейнер на каждый job. Вместо этого Worker вызывает SandboxFusion по HTTP и передаёт код/язык/таймаут и (опционально) сетевой режим.



#### 3.5.1 HTTP вызов

**Endpoint:**

- `POST {sandbox_url}/run_code`

**Request (минимальный):**

| Поле         | Тип    | Обязательное | Описание                  |
| ------------ | ------ | ------------ | ------------------------- |
| code         | string | Да           | Код для исполнения        |
| language     | string | Да           | Язык (например: `python`) |
| run\_timeout | int    | Да           | Таймаут исполнения (сек)  |

**Request (рекомендуемые расширения):**

| Поле                 | Тип       | Обязательное | Описание                       |
| -------------------- | --------- | ------------ | ------------------------------ |
| stdin                | string    | Нет          | Входные данные                 |
| network              | bool      | Нет          | Разрешить сеть (см. раздел 9)  |
| cpu\_limit           | int/float | Нет          | CPU лимит (по умолчанию 1)     |
| memory\_limit\_bytes | int       | Нет          | RAM лимит (по умолчанию 256MB) |
| stdout\_max\_size    | int       | Нет          | Лимит stdout (2MB)             |

> Если SandboxFusion не поддерживает часть полей напрямую, Worker обязан применять их на своей стороне (например, обрезка stdout/stderr до лимита) либо через конфигурацию SandboxFusion.



#### 3.5.2 Ответ SandboxFusion

Worker ожидает ответ в форме, содержащей результаты компиляции (если применимо) и исполнения:

| Поле            | Описание                                                              |
| --------------- | --------------------------------------------------------------------- |
| status          | Статус вызова SandboxFusion (`ok`/`error`)                            |
| compile\_result | Результат компиляции (stdout/stderr/return\_code)                     |
| run\_result     | Результат исполнения (stdout/stderr/return\_code/execution\_time\_ms) |

Пример:

```json
{
  "status": "ok",
  "compile_result": { "stdout": "", "stderr": "", "return_code": 0 },
  "run_result": {
    "stdout": "Hello\n",
    "stderr": "",
    "return_code": 0,
    "execution_time_ms": 45
  }
}
```



#### 3.5.3 Нормализация результата

Worker преобразует ответ SandboxFusion в поля системы:

| Поле                | Источник                              |
| ------------------- | ------------------------------------- |
| stdout              | `run_result.stdout` (с учётом лимита) |
| stderr              | `run_result.stderr` (с учётом лимита) |
| exit\_code          | `run_result.return_code`              |
| execution\_time\_ms | `run_result.execution_time_ms`        |

Если SandboxFusion возвращает ошибку транспорта/HTTP или `status=error`, Worker выставляет задаче `failed` и сохраняет диагностическое сообщение в `stderr`.



### 3.6 Контроль timeout

Псевдокод:

```
select {
  case <-done:
    // SandboxFusion вернул результат
  case <-timeout:
    // пометить job как timeout
  case <-ctx.cancel:
    // graceful shutdown
}
```

> Таймаут на стороне Worker должен быть не меньше `run_timeout` + небольшой буфер на сетевой вызов.



### 3.7 Сбор результата

| Поле                | Источник                       |
| ------------------- | ------------------------------ |
| stdout              | Результат исполнения           |
| stderr              | Результат исполнения           |
| exit\_code          | Код возврата процесса          |
| execution\_time\_ms | Время от запуска до завершения |

Лимит stdout/stderr: 2 MB (конфигурируемый).



### 3.8 Определение статуса

| Условие           | Статус            |
| ----------------- | ----------------- |
| `exit_code = 0`   | completed         |
| `exit_code ≠ 0`   | failed            |
| Таймаут           | timeout           |
| Graceful shutdown | возврат в очередь |



### 3.9 Cleanup

- Удаление workspace директории
- Очистка временных данных на стороне SandboxFusion выполняется самим SandboxFusion (overlayfs/tmpfs уничтожаются после выполнения)



## 4. Синхронизация Environments

### 4.1 При старте Worker

- Запрос `GET /environments` к API Gateway
- Кэширование списка локально
- Подписка на канал `env:updated` (Redis Pub/Sub)



### 4.2 Retry при недоступности API Gateway

| Параметр      | Значение      |
| ------------- | ------------- |
| Initial delay | 1 секунда     |
| Multiplier    | 2x            |
| Max delay     | 60 секунд     |
| Max attempts  | ∞ (до успеха) |



### 4.3 Обработка env\:updated

При получении события:

- Запрос `GET /environments` к API Gateway
- Обновление локального кэша



## 5. Graceful Shutdown

### 5.1 Сигналы

Worker обрабатывает: SIGTERM, SIGINT



### 5.2 Процедура остановки

- Прекратить получение новых задач
- Отправить cancel в контексты всех выполняющихся задач
- Дождаться завершения или timeout (`shutdown_grace_period`)
- Незавершённые задачи вернуть в очередь (LPUSH)
- `status → queued`, `worker_id → null`



### 5.3 Параметры

| Параметр                | Default | Описание                        |
| ----------------------- | ------- | ------------------------------- |
| shutdown\_grace\_period | 60 сек  | Время ожидания завершения задач |



## 6. Health Check

### 6.1 GET /health

```json
{
  "status": "ok",
  "redis": "connected",
  "api_gateway": "connected",
  "sandbox_fusion": "connected",
  "pool": {
    "size": 10,
    "busy": 3,
    "free": 7
  }
}
```



### 6.2 Проверки

| Компонент     | Проверка                                                                     |
| ------------- | ---------------------------------------------------------------------------- |
| Redis         | PING команда                                                                 |
| API Gateway   | GET /health                                                                  |
| SandboxFusion | GET /health (или быстрый POST /run\_code с тестом, если /health отсутствует) |
| Pool          | Количество свободных goroutines > 0                                          |



### 6.3 HTTP коды

| Код | Условие                  |
| --- | ------------------------ |
| 200 | Все проверки пройдены    |
| 503 | Любая проверка провалена |



## 7. Логирование

### 7.1 Формат

JSON формат:

```json
{"time":"2024-01-15T10:30:00Z",
 "level":"INFO",
 "msg":"job started",
 "job_id":"abc123",
 "environment":"python-3.12"}
```



### 7.2 События

| Событие               | Уровень | Поля                              |
| --------------------- | ------- | --------------------------------- |
| job started           | INFO    | job\_id, environment, type        |
| job completed         | INFO    | job\_id, duration\_ms, exit\_code |
| job failed            | WARN    | job\_id, exit\_code               |
| job timeout           | WARN    | job\_id, timeout                  |
| job cancelled         | INFO    | job\_id                           |
| sandbox\_fusion error | ERROR   | error                             |
| redis error           | ERROR   | error                             |
| redis reconnected     | INFO    | -                                 |
| worker started        | INFO    | worker\_id, pool\_size            |
| worker shutdown       | INFO    | worker\_id, returned\_jobs        |



## 8. Конфигурация

```yaml
worker:
  id: "worker-${HOSTNAME}"
  pool_size: 10

redis:
  address: "redis:6379"
  password: ""
  db: 0

api_gateway:
  address: "http://api-gateway:8080"
  retry:
    initial_delay: 1s
    max_delay: 60s
    multiplier: 2

queues:
  code: "queue:jobs:code"
  files: "queue:jobs:files"
  poll_interval: 100ms

execution:
  sandbox_url: "http://sandbox-fusion:8080"
  isolation_mode: "lite"
  workspace_base: "/tmp/workspaces"
  default_timeout: 30
  max_timeout: 300
  sandbox_timeout: 30
  network_mode_default: "no-bridge"   # или "nat"

limits:
  max_files: 20
  max_file_size: 1048576
  max_total_size: 5242880
  memory: 268435456
  stdout_max_size: 2097152

timeouts:
  queue_timeout: 300
  shutdown_grace_period: 60

healthcheck:
  enabled: true
  port: 8080
  endpoint: "/health"
```



## 9. Сетевая конфигурация

### 9.1 network: false (по умолчанию)

Исполнение полностью изолировано по сети на стороне SandboxFusion:

- режим `--no-bridge` (netns без моста) — **полная сетевая изоляция**



### 9.2 network: true

SandboxFusion запускает выполнение в отдельном `network namespace` с контролируемым доступом:

- режим с **NAT** через veth pair (внешний доступ разрешён), при этом должны быть применены правила фильтрации на хосте



Правила iptables на хосте (требование к окружению):

- ALLOW: HTTP (80), HTTPS (443), DNS (53)
- DENY: внутренние сети (10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16)
- DENY: localhost хоста
- DENY: всё остальное

> Реализация конкретных сетевых режимов зависит от конфигурации SandboxFusion; Worker передаёт флаг `network` и/или выбранный режим, а SandboxFusion применяет netns-политику.



## 10. Безопасность контейнеров

### 10.1 Изоляция

| Уровень           | Технология                                               |
| ----------------- | -------------------------------------------------------- |
| Runtime           | SandboxFusion (lite isolation)                           |
| Файловая изоляция | OverlayFS + `chroot`                                     |
| Процессы          | PID namespace (unshare)                                  |
| Сеть              | Network namespace (ip netns), режимы `--no-bridge` / NAT |
| Каждый job        | Отдельный overlay + отдельные PID/network namespaces     |



### 10.2 Ограничения ресурсов

| Параметр | Значение | Реализация                                                               |
| -------- | -------- | ------------------------------------------------------------------------ |
| Память   | 256 MB   | cgroups: `memory.limit_in_bytes`                                         |
| CPU      | 1 ядро   | cgroups: `cpu.cfs_quota_us` / `cpu.cfs_period_us`                        |
| Процессы | 100      | cgroups: pids-limit                                                      |
| Файлы    | 64       | ulimit на уровне процесса SandboxFusion (или настройка среды исполнения) |



### 10.3 Файловая система

FS изолируется на стороне SandboxFusion через OverlayFS:

- `lowerdir=/` — базовый rootfs (read-only)
- `upperdir` — tmpfs-backed слой записи
- `merged` — точка `chroot`

Все записи/изменения уничтожаются после завершения job.



### 10.4 Пользователь

Код выполняется от непривилегированного пользователя **внутри ****chroot** (non-root).

---

# tz-api-gateway.md

ТЕХНИЧЕСКОЕ ЗАДАНИЕ



API Gateway

Компонент системы безопасного исполнения кода



Версия: 2.0

Дата: Февраль 2026



## 1. Назначение

API Gateway — центральный компонент системы, обеспечивающий:

- REST API для клиентов
- Валидацию входных данных
- Управление окружениями (environments)
- Постановку задач в очередь
- Получение результатов
- Агрегацию статистики со всех workers



## 2. API: Environments

### 2.1 GET /environments

Получение списка доступных окружений.



Query параметры:

| Параметр | Тип    | Default | Описание        |
| -------- | ------ | ------- | --------------- |
| language | string | -       | Фильтр по языку |



Response:

```json
{ "environments": [
    { "id": "python-3.12",
      "language": "python",
      "packages": ["numpy", "pandas", "requests"] }
  ] }
```



### 2.2 POST /environments

Создание нового окружения.



Request:

| Поле     | Тип      | Обязательное | Описание                                                    |
| -------- | -------- | ------------ | ----------------------------------------------------------- |
| id       | string   | Да           | Уникальный идентификатор                                    |
| language | string   | Да           | Язык программирования (ключевой параметр для SandboxFusion) |
| packages | string[] | Нет          | Список пакетов                                              |



Валидация:

- `language` должен входить в список поддерживаемых языков системы
- `id` не должен существовать (иначе 409 Conflict)

> Валидации через `docker image inspect` нет, т.к. исполнение выполняется через SandboxFusion, а не через пользовательские Docker-образы.



HTTP коды:

| Код | Описание            |
| --- | ------------------- |
| 201 | Создано             |
| 400 | Некорректный запрос |
| 409 | ID уже существует   |



### 2.3 PUT /environments/{id}

Обновление окружения (partial update).

HTTP коды: 200 (успех), 404 (не найден)



### 2.4 DELETE /environments/{id}

Удаление окружения.



Логика:

- Найти все jobs с этим environment в статусах `queued`, `running`
- Отменить все найденные jobs
- Удалить environment из Redis
- PUBLISH `env:updated` для уведомления workers
- Обновить `environments.yaml`



HTTP коды:

| Код | Описание  |
| --- | --------- |
| 200 | Успех     |
| 404 | Не найден |



## 3. API: Синхронное исполнение

### 3.1 POST /execute

Синхронное исполнение inline кода. Клиент ожидает результат в ответе.



Request:

| Поле        | Тип    | Обязательное | Default | Описание               |
| ----------- | ------ | ------------ | ------- | ---------------------- |
| environment | string | Да           | -       | ID окружения           |
| code        | string | Да           | -       | Код для исполнения     |
| stdin       | string | Нет          | ""      | Входные данные         |
| timeout     | int    | Нет          | 30      | Таймаут (сек), макс 30 |
| network     | bool   | Нет          | false   | Разрешить сеть         |



Response:

```json
{ "status": "completed",
  "exit_code": 0,
  "stdout": "Hello, World!\n",
  "stderr": "",
  "execution_time_ms": 45 }
```



Статусы:

| Статус    | Условие          |
| --------- | ---------------- |
| completed | exit\_code = 0   |
| failed    | exit\_code ≠ 0   |
| timeout   | Превышен таймаут |



HTTP коды:

| Код | Описание                    |
| --- | --------------------------- |
| 200 | Код выполнен (любой status) |
| 400 | Некорректный запрос         |
| 404 | Неизвестный environment     |
| 503 | Нет свободных workers       |



## 4. API: Асинхронное исполнение (code)

### 4.1 POST /jobs/code

Создание асинхронной задачи с inline кодом.



Request:

| Поле        | Тип    | Обязательное | Default | Описание                |
| ----------- | ------ | ------------ | ------- | ----------------------- |
| environment | string | Да           | -       | ID окружения            |
| code        | string | Да           | -       | Код для исполнения      |
| stdin       | string | Нет          | ""      | Входные данные          |
| timeout     | int    | Нет          | 30      | Таймаут (сек), макс 300 |
| network     | bool   | Нет          | false   | Разрешить сеть          |



Response (202 Accepted):

```json
{ "job_id": "V1StGXR8_Z5jdHi6B-myT",
  "status": "queued",
  "created_at": "2024-01-15T10:30:00Z" }
```

`job_id` генерируется как nanoid.



### 4.2 GET /jobs/code/{id}

Получение статуса и результата задачи.



Response:

```json
{ "job_id": "V1StGXR8_Z5jdHi6B-myT",
  "environment": "python-3.12",
  "status": "completed",
  "created_at": "2024-01-15T10:30:00Z",
  "started_at": "2024-01-15T10:30:01Z",
  "finished_at": "2024-01-15T10:30:05Z",
  "result": {
    "exit_code": 0,
    "stdout": "Done\n",
    "stderr": "",
    "execution_time_ms": 4012 } }
```



Статусы:

| Статус    | Описание                            |
| --------- | ----------------------------------- |
| queued    | В очереди, ожидает worker           |
| running   | Выполняется                         |
| completed | Завершён успешно (exit\_code = 0)   |
| failed    | Завершён с ошибкой (exit\_code ≠ 0) |
| timeout   | Превышен таймаут                    |
| cancelled | Отменён пользователем               |



HTTP коды: 200 (найден), 404 (не найден или истёк)



### 4.3 GET /jobs/code

Список задач.



Query параметры:

| Параметр    | Тип    | Default | Описание            |
| ----------- | ------ | ------- | ------------------- |
| status      | string | -       | Фильтр по статусу   |
| environment | string | -       | Фильтр по окружению |
| limit       | int    | 100     | Количество записей  |
| offset      | int    | 0       | Смещение            |



Сортировка: по `created_at` ASC (старые первыми).



Response:

```json
{ "jobs": [
    { "job_id": "...", "environment": "python-3.12",
      "status": "completed", "created_at": "..." }
  ],
  "total": 42,
  "limit": 100,
  "offset": 0 }
```



### 4.4 DELETE /jobs/code/{id}

Отмена задачи.



Логика:

| Текущий статус | Результат          |
| -------------- | ------------------ |
| queued         | → cancelled, 200   |
| running        | → cancelled, 200   |
| cancelled      | 200 (идемпотентно) |
| completed      | 409 Conflict       |
| failed         | 409 Conflict       |
| timeout        | 409 Conflict       |



Response (409):

```json
{ "error": "Cannot cancel job",
  "current_status": "completed" }
```



## 5. API: Асинхронное исполнение (files)

### 5.1 POST /jobs/files

Создание задачи с множеством файлов.



Request:

| Поле        | Тип    | Обязательное | Default | Описание                |
| ----------- | ------ | ------------ | ------- | ----------------------- |
| environment | string | Да           | -       | ID окружения            |
| files       | array  | Да           | -       | Массив файлов           |
| command     | string | Да           | -       | Команда запуска         |
| stdin       | string | Нет          | ""      | Входные данные          |
| timeout     | int    | Нет          | 30      | Таймаут (сек), макс 300 |
| network     | bool   | Нет          | false   | Разрешить сеть          |



Структура file:

| Поле     | Тип    | Обязательное | Default | Описание           |
| -------- | ------ | ------------ | ------- | ------------------ |
| name     | string | Да           | -       | Относительный путь |
| content  | string | Да           | -       | Содержимое         |
| encoding | string | Нет          | text    | text или base64    |



Пример request:

```json
{ "environment": "python-3.12",
  "files": [
    { "name": "main.py",
      "content": "from utils import greet\nprint(greet())" },
    { "name": "utils.py",
      "content": "def greet(): return \"Hello\"" }
  ],
  "command": "python main.py" }
```



Валидация путей:

- Только относительные пути
- Запрещено: абсолютные пути (/etc/passwd)
- Запрещено: выход из директории (../)



Лимиты:

| Лимит                  | Значение |
| ---------------------- | -------- |
| Макс. файлов           | 20       |
| Макс. размер файла     | 1 MB     |
| Макс. суммарный размер | 5 MB     |



### 5.2 GET /jobs/files/{id}

Аналогично GET /jobs/code/{id}

### 5.3 GET /jobs/files

Аналогично GET /jobs/code

### 5.4 DELETE /jobs/files/{id}

Аналогично DELETE /jobs/code/{id}



## 6. Мониторинг

### 6.1 GET /health

```json
{ "status": "ok",
  "redis": "connected",
  "uptime_seconds": 3600 }
```



### 6.2 GET /stats

```json
{ "uptime_seconds": 3600,
  "jobs": {
    "code": { "queued": 5, "running": 12,
             "completed_total": 1542,
             "failed_total": 23,
             "timeout_total": 8 },
    "files": { "queued": 2, "running": 4, ... }
  },
  "environments": { "total": 10 },
  "workers": { "connected": 3 },
  "current_jobs": [
    { "job_id": "...", "type": "code",
      "environment": "python-3.12",
      "status": "running",
      "running_seconds": 12 }
  ] }
```



## 7. Хранение данных

### 7.1 Redis Schema

Очереди:

```
queue:jobs:code     # LIST: job_ids
queue:jobs:files    # LIST: job_ids
```



Environments:

```
env:{id}            # HASH: id, language, packages
```



Jobs:

```
job:{job_id}        # HASH: type, environment, status,
                    # code/files, command, stdin, timeout,
                    # network, created_at, started_at,
                    # finished_at, worker_id, result
EXPIRE job:{id} 14400  # 4 часа
```



Pub/Sub:

```
env:updated         # {"action": "create|update|delete", "id": "..."}
```



### 7.2 Файл конфигурации

`environments.yaml` — source of truth при старте.

Обновляется синхронно при CRUD операциях.

Атомарная запись: tmp файл → fsync → rename.



## 8. Конфигурация

```yaml
server:
  port: 8080

redis:
  address: "redis:6379"
  password: ""
  db: 0

environments:
  config_path: "/data/environments.yaml"

execution:
  default_timeout: 30
  max_timeout: 300
  sync_max_timeout: 30

limits:
  max_files: 20
  max_file_size: 1048576
  max_total_size: 5242880
  stdout_max_size: 2097152

storage:
  job_ttl: 14400  # 4 часа
  queue_timeout: 300
```


# Развёртывание SandboxFusion

Инструкция по сборке и запуску [SandboxFusion](https://bytedance.github.io/SandboxFusion/) — песочницы для безопасного исполнения кода, генерируемого LLM.

SandboxFusion используется как ядро системы исполнения кода (см. [docs/tech_spec.md](tech_spec.md), раздел «Архитектура системы»).

## Оглавление

- [Предварительные требования](#предварительные-требования)
- [Быстрый старт](#быстрый-старт)
- [Проверка работоспособности](#проверка-работоспособности)
- [API-эндпоинты](#api-эндпоинты)
- [Поддерживаемые языки](#поддерживаемые-языки)
- [Тестовые запросы](#тестовые-запросы)
- [Отличия от upstream](#отличия-от-upstream)
- [Замечания и известные проблемы](#замечания-и-известные-проблемы)
- [Конфигурация](#конфигурация)
- [Синхронизация с upstream](#синхронизация-с-upstream)

---

## Предварительные требования

| Требование | Значение |
|------------|----------|
| OS | Linux (Ubuntu 20.04+ рекомендуется) |
| Kernel | 5.4+ |
| Docker | 24.0+ |
| Docker Compose | 2.x (опционально) |
| Привилегии | Возможность запуска контейнеров с `--privileged` |
| Диск | ~25 ГБ свободного места (базовый образ ~10 ГБ + серверный образ) |

---

## Быстрый старт

### 1. Клонировать репозиторий с субмодулями

```bash
git clone --recurse-submodules https://gitlab.com/ArtiomNosov/test-code-application.git
cd test-code-application
```

Если репозиторий уже склонирован:

```bash
git submodule update --init --recursive
```

### 2. Собрать Docker-образ

```bash
cd SandboxFusion
docker build -f scripts/Dockerfile.server.us -t sandbox-fusion:server .
```

> `.server.us` — версия с официальными зеркалами пакетов. `.server` использует китайские зеркала.

Время сборки: **20-60 минут** (Lean 4 Mathlib ~15 мин, Python-рантайм ~100 пакетов, Go, Node.js, docs).

### 3. Запустить контейнер

```bash
docker run -d --privileged --name sandbox-fusion -p 8080:8080 sandbox-fusion:server
```

`--privileged` **обязателен** (OverlayFS, chroot, cgroups, network namespaces). Если порт 8080 занят: `-p <ДРУГОЙ_ПОРТ>:8080`.

### 4. Проверить запуск

```bash
curl http://localhost:8080/v1/ping
# Ожидаемый ответ: "pong"
```

---

## Проверка работоспособности

Минимальный тест — запуск Python-кода:

```bash
curl -X POST http://localhost:8080/run_code \
  -H 'Content-Type: application/json' \
  -d '{"code": "print(\"Hello from SandboxFusion!\")", "language": "python", "run_timeout": 10}'
```

Ожидаемый ответ:

```json
{
  "status": "Success",
  "message": "",
  "compile_result": null,
  "run_result": {
    "status": "Finished",
    "stdout": "Hello from SandboxFusion!\n",
    "stderr": "",
    "return_code": 0
  }
}
```

---

## API-эндпоинты

Полная документация доступна в Swagger UI: `http://localhost:8080/docs`

| Метод | Путь | Описание |
|-------|------|----------|
| `GET` | `/v1/ping` | Health check (возвращает `"pong"`) |
| `POST` | `/run_code` | Исполнение кода |
| `POST` | `/run_jupyter` | Исполнение Jupyter-ячеек |
| `GET` | `/list_datasets` | Список доступных датасетов |
| `POST` | `/submit` | Отправка решения на проверку |
| `POST` | `/get_prompts` | Получение промптов датасета |
| `POST` | `/get_prompt_by_id` | Получение промпта по ID |

Полное описание API: https://bytedance.github.io/SandboxFusion/

---

## Поддерживаемые языки

При вызове `/run_code` поле `language` принимает следующие значения:

| Значение `language` | Язык / среда |
|---------------------|--------------|
| `python` | Python 3 |
| `cpp` | C++ (GCC) |
| `nodejs` | JavaScript (Node.js) |
| `typescript` | TypeScript (tsx) |
| `go` | Go |
| `java` | Java (javac) |
| `csharp` | C# (.NET) |
| `rust` | Rust |
| `php` | PHP |
| `bash` | Bash |
| `ruby` | Ruby |
| `lua` | Lua |
| `R` | R |
| `perl` | Perl |
| `scala` | Scala |
| `julia` | Julia |
| `kotlin_script` | Kotlin |
| `swift` | Swift |
| `lean` | Lean 4 |
| `racket` | Racket |
| `verilog` | Verilog (Icarus) |
| `D_ut` | D |
| `pytest` | Python (pytest) |
| `go_test` | Go (go test) |
| `junit` | Java (JUnit) |
| `jest` | JavaScript (Jest) |

> **Важно:** Для JavaScript используйте `nodejs`, не `javascript`. Для TypeScript — `typescript`, не `ts`.

---

## Тестовые запросы

```bash
# Python
curl -s -X POST http://localhost:8080/run_code \
  -H 'Content-Type: application/json' \
  -d '{"code": "print(\"Hello from Python\")", "language": "python", "run_timeout": 10}'

# Node.js
curl -s -X POST http://localhost:8080/run_code \
  -H 'Content-Type: application/json' \
  -d '{"code": "console.log(\"Hello from Node.js\")", "language": "nodejs", "run_timeout": 10}'

# Go
curl -s -X POST http://localhost:8080/run_code \
  -H 'Content-Type: application/json' \
  -d '{"code": "package main\nimport \"fmt\"\nfunc main() { fmt.Println(\"Hello from Go\") }", "language": "go", "run_timeout": 10}'

# C++
curl -s -X POST http://localhost:8080/run_code \
  -H 'Content-Type: application/json' \
  -d '{"code": "#include <iostream>\nint main() { std::cout << \"Hello from C++\" << std::endl; return 0; }", "language": "cpp", "run_timeout": 10}'

# Java
curl -s -X POST http://localhost:8080/run_code \
  -H 'Content-Type: application/json' \
  -d '{"code": "public class Main { public static void main(String[] args) { System.out.println(\"Hello from Java\"); } }", "language": "java", "run_timeout": 15}'

# Rust
curl -s -X POST http://localhost:8080/run_code \
  -H 'Content-Type: application/json' \
  -d '{"code": "fn main() { println!(\"Hello from Rust\"); }", "language": "rust", "run_timeout": 15}'

# Список датасетов
curl -s http://localhost:8080/list_datasets
```

---

## Отличия от upstream

Субмодуль `SandboxFusion/` указывает на форк [ArtiomNosov/SandboxFusion](https://github.com/ArtiomNosov/SandboxFusion), ветка `test-code-app`. Относительно оригинального [bytedance/SandboxFusion](https://github.com/bytedance/SandboxFusion) внесены 2 исправления:

### 1. `runtime/python/install-python-runtime.sh`

Добавлена строка перед установкой зависимостей:

```bash
pip install --upgrade pip setuptools wheel
```

**Причина:** Без обновления pip/setuptools некоторые пакеты не могут собраться при сборке Docker-образа.

### 2. `runtime/python/requirements.txt`

Добавлен явный пин зависимости:

```
contourpy==1.2.0
```

**Причина:** `contourpy` — зависимость `matplotlib==3.8.2`. Без явного пина pip устанавливает последнюю версию `contourpy==1.3.3`, которая требует Python >= 3.11, тогда как sandbox-runtime использует Python 3.10. Сборка образа падает с ошибкой `metadata-generation-failed`.

---

## Замечания и известные проблемы

> **Note:** Эндпоинт `/playground` не работает в текущей версии SandboxFusion. В файле `sandbox/server/server.py` объект `app = FastAPI()` создаётся дважды, при этом вторая инициализация затирает первую, в которой смонтирован playground. Для интерактивного тестирования API используйте Swagger UI: `http://localhost:8080/docs`.

> **Note:** Базовый образ `volcengine/sandbox-fusion:base-20250609` занимает ~10+ ГБ (содержит рантаймы 20+ языков). Убедитесь, что на диске достаточно места. Общий размер с серверным образом — ~20–25 ГБ.

> **Note:** Сборка Lean 4 Mathlib (~4500 модулей) занимает ~15 минут и является самым долгим этапом `docker build`. Если поддержка Lean не требуется, этот шаг можно убрать из Dockerfile (закомментировать строки с `COPY ./runtime/lean` и `RUN ... lake build`).

> **Note:** Конфигурация по умолчанию (`sandbox/configs/local.yaml`) использует `isolation: lite` (OverlayFS + chroot + namespaces + cgroups). В upstream SandboxFusion значение по умолчанию — `none`; мы изменили его на `lite` для продуктового использования.

> **Note:** Контейнер **обязательно** запускается с флагом `--privileged`. Без него OverlayFS, chroot и network namespaces не будут работать, даже если установлена `isolation: lite`.

---

## Конфигурация

Основная конфигурация: `SandboxFusion/sandbox/configs/local.yaml`

Ключевые параметры:

| Параметр | Значение по умолчанию | Описание |
|----------|----------------------|----------|
| `sandbox.isolation` | `lite` | Режим изоляции (`none` / `lite`) |
| `sandbox.max_concurrency` | `34` | Макс. параллельных исполнений |
| `dataset.max_runner_concurrency` | `3` | Макс. параллельных запусков для датасетов |
| `common.logging_color` | `true` | Цветной вывод логов |

Переменная окружения `SANDBOX_CONFIG` позволяет выбрать конфигурацию:
- `SANDBOX_CONFIG=local` — по умолчанию, `isolation: lite`
- `SANDBOX_CONFIG=ci` — `isolation: lite`, для CI/CD

Полное описание конфигурации: https://bytedance.github.io/SandboxFusion/

---

## Синхронизация с upstream

Для обновления субмодуля до последней версии upstream:

```bash
cd SandboxFusion

# Добавить upstream (один раз)
git remote add upstream https://github.com/bytedance/SandboxFusion.git

# Получить обновления
git fetch upstream

# Влить изменения из upstream/main
git merge upstream/main

# Проверить, что наши исправления не потерялись
git log --oneline -5

# Запушить обновлённую ветку
git push origin test-code-app
```

После этого в основном репозитории:

```bash
cd ..
git add SandboxFusion
git commit -m "chore: update SandboxFusion submodule"
```

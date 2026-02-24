
>## 🏢 Department Hierarchy API

#### Масштабируемое REST API для управления организационной структурой предприятия (департаменты и сотрудники). Проект реализован с использованием современных стандартов асинхронного Python (Clean Architecture, DDD).

>## 🛠 Технологический стек

- Framework: FastAPI

- Database: PostgreSQL (production) / SQLite In-Memory (testing)

- ORM: SQLAlchemy 2.0 (Asyncpg + Aiosqlite)

- Migrations: Alembic

- Validation: Pydantic V2

- Testing: Pytest, pytest-asyncio, HTTPX

- Infrastructure: Docker, Docker Compose (Multi-stage builds, Healthchecks)

>## 🏗 Архитектурные решения (System Design)

#### Проект строго следует принципам Separation of Concerns (Разделение ответственности):

- Routers (routes/): HTTP-слой, Dependency Injection (Depends), Swagger-документация.

- Services (services.py): Бизнес-логика. Сборка деревьев, защита от образования циклов в иерархии.

- Repositories (repositories.py): Data Access Layer. Инкапсуляция сложных SQL-запросов и ORM-оптимизаций.

- Models (models.py): Описание схемы БД (Паттерн Adjacency List для деревьев) с гибридным каскадным удалением (DB level + ORM level).

>## 💡 Инженерные особенности (Highlights):

1. Tree Optimization (In-Memory Assembly): Обход проблемы N+1 при построении дерева департаментов. Выполняется 1 запрос к БД, а структура дерева за O(N) собирается в оперативной памяти Python.

2. Cycle Detection (Recursive CTE): Защита от циклических зависимостей при перемещении отделов реализована на стороне базы данных через WITH RECURSIVE, что обеспечивает мгновенную проверку даже для деревьев глубиной 1000+ узлов.

3. Eager Loading: Использование selectinload для жадной загрузки связей "один-ко-многим" и предотвращения ошибок MissingGreenlet при асинхронной сериализации в Pydantic.

4. 12-Factor App: Конфигурация вынесена в переменные окружения (pydantic-settings).

>## 🚀 Как запустить проект
Требования

- Docker

- Docker Compose (v2)

Запуск (Production-like environment)

Склонируйте репозиторий:

- git clone 
- cd test_department_api

Запустите проект через Docker Compose:

- docker compose up -d --build

ℹ️ При первом запуске скрипт entrypoint.sh автоматически дождется полной готовности PostgreSQL (healthcheck) и накатит все миграции Alembic.

Откройте интерактивную документацию Swagger UI:
👉 http://localhost:8000/docs

>## 🧪 Запуск тестов (Integration Testing)

Тесты изолированы. Они не трогают основную базу PostgreSQL. Вместо этого они динамически создают асинхронную SQLite in-memory базу данных для максимальной скорости и чистоты среды.

Для запуска тестов в специальном эфемерном контейнере выполните одну команду:

docker compose run --rm --entrypoint "pytest" app -v

(Эта команда переопределяет стандартный entrypoint, запускает pytest и автоматически удаляет контейнер после завершения тестов).

>## 📖 Основные методы API (Endpoints)

- POST	/departments/	Создать новое подразделение (опционально указав parent_id).
- POST	/departments/{id}/employees/	Нанять сотрудника в указанное подразделение.
- GET	/departments/{id}	Получить дерево подразделения с настраиваемой глубиной рекурсии (depth=1..5).
- PATCH	/departments/{id}	Переместить подразделение (Встроена защита от циклов).
- DELETE	/departments/{id}	Удалить отдел. Поддерживает 2 режима: cascade (удалить всё поддерево) и reassign (перевести сотрудников в другой отдел).

>## 🧪 Ручное тестирование

## 🕹 Ручное тестирование (Smoke Test через Swagger UI)

Интерактивная документация (OpenAPI) доступна по адресу: 👉 **[http://localhost:8000/docs](https://www.google.com/url?sa=E&q=http%3A%2F%2Flocalhost%3A8000%2Fdocs)**

Этот сценарий ("Happy Path") проверяет основной бизнес-флоу: создание дерева, добавление сотрудников и рекурсивное получение данных.

**Шаг 1: Создайте корневой отдел**

- Откройте POST /departments/ ➔ "Try it out".
    
- Вставьте JSON:

    
    ```
    {
      "name": "Head Office",
      "parent_id": null
    }
    ```
    
- Нажмите "Execute". Ожидаемый статус: 201 Created. (Допустим, получен id: 1).
    

**Шаг 2: Создайте дочерний отдел**

- Откройте POST /departments/.
    
- Вставьте JSON (используйте id из шага 1):

    
    ```
    {
      "name": "IT Department",
      "parent_id": 1
    }
    ```
    
- Нажмите "Execute". Ожидаемый статус: 201 Created. (Допустим, получен id: 2).
    

**Шаг 3: Создайте внучатый отдел**

- Откройте POST /departments/.
    
- Вставьте JSON:

    
    ```
    {
      "name": "Backend Team",
      "parent_id": 2
    }
    ```
    
- Нажмите "Execute". Ожидаемый статус: 201 Created. (Допустим, получен id: 3).
    

**Шаг 4: Добавьте сотрудника**

- Откройте POST /departments/{dept_id}/employees/.
    
- Укажите dept_id: 3.
    
- Вставьте JSON:

    
    ```
    {
      "full_name": "Ivan Ivanov",
      "position": "Lead Python Architect"
    }
    ```
    
- Нажмите "Execute". Ожидаемый статус: 201 Created.
    

**Шаг 5: Проверьте рекурсивное получение (In-Memory Assembly)**

- Откройте GET /departments/{dept_id}.
    
- Укажите dept_id: 1 (ID корневого отдела).
    
- Укажите depth: 2.
    
- Нажмите "Execute".
    
    - **Ожидаемый результат:** Вы получите вложенный JSON, где Head Office содержит в children отдел IT Department, а тот содержит Backend Team. Сотрудник будет находиться внутри массива employees отдела Backend Team.
        
- Эксперимент: Измените depth на 1. Теперь IT Department будет возвращен, но его массив children будет пустым (ограничение глубины).
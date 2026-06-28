# MedIntel — Frontend

> React + Vite frontend для платформы сравнения цен на медицинские услуги Казахстана.

---

## Требования

- Node.js 18+
- npm 9+

---

## Быстрый старт

### 1. Установить зависимости

```bash
cd frontend
npm install
```

### 2. Запустить dev-сервер

```bash
npm run dev
```

Приложение откроется на **http://localhost:5173**

> Убедись, что backend запущен на http://localhost:8000 — иначе запросы к API не пройдут.  
> Инструкция по запуску backend — в корневом `README.md`.

---

## Другие команды

| Команда | Описание |
|---------|----------|
| `npm run dev` | Dev-сервер с hot reload |
| `npm run build` | Сборка для продакшена → папка `dist/` |
| `npm run preview` | Предпросмотр продакшен-сборки локально |
| `npm run lint` | Проверка кода через ESLint |

---

## Структура проекта
frontend/

├── public/

├── src/

│   ├── components/      # Общие компоненты (Navbar, Footer и др.)

│   ├── pages/           # Страницы (Search, Results, Compare, Stats, Admin, Clinics)

│   ├── api/             # Все запросы к backend API

│   ├── main.jsx         # Точка входа

│   └── styles/          # Глобальные стили

├── index.html

├── vite.config.js

└── package.json         # Зависимости и скрипты

---

## Стек

- **React 18** + **React Router v6**
- **Vite** (сборщик + dev-сервер)
- **ESLint** (линтер)
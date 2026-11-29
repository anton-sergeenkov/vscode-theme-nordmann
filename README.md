# Темы nordmann

Цветовые темы для Kodik, VSCode и других редакторов на базе VSCode. Каждая тема живёт в своей ветке, `main` — заготовка для новой темы.

| Ветка | Тема | Open VSX |
| --- | --- | --- |
| `niflheim-theme` | Niflheim — тёмная тема в духе скандинавской мифологии | [nordmann.niflheim-theme](https://open-vsx.org/extension/nordmann/niflheim-theme) |

## Новая тема

1. Создать ветку от `main`: `git switch -c <имя>-theme`.
2. В `package.json` заменить заглушки: `name` (идентификатор, латиницей через дефис), `displayName`, `description`, `keywords`, `label` в `contributes.themes`. Для светлой темы — `"uiTheme": "vs"`.
3. Задать цвета в `themes/color-theme.json`: `colors` — интерфейс, `tokenColors` — подсветка синтаксиса, `semanticTokenColors` — расширенная подсветка TypeScript. Пустой файл даёт стандартную тёмную тему.
4. Добавить иконку `icon.png` (от 128×128) и поле `"icon": "icon.png"` в `package.json`.
5. Переписать этот README под тему: он станет страницей расширения в Open VSX.

## Проверка

- **F5** — окно Kodik с темой из исходников, правки цветов применяются после сохранения.
- `npm run release` — собрать `dist/theme.vsix` и поставить в Kodik, затем `Developer: Reload Window`.

## Публикация в Open VSX

Издатель — `nordmann` (пространство имён уже создано), идентификатор — `nordmann.<name>`.

```bash
npm version patch                       # поднять версию: коммит и тег
read -s OVSX_PAT && export OVSX_PAT     # токен: open-vsx.org → Settings → Access Tokens
npm run publish:ovsx                    # собрать и опубликовать
git push --follow-tags
```

Опубликованную версию нельзя перезаписать: каждая публикация — новая версия.

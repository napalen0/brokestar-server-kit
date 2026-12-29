# Подсказки TypeScript для серверных ресурсов

Скопируйте `brokestar.d.ts` рядом с `main.ts`. Объявления описывают глобальные функции QuickJS, в том числе `inventory`, `sql` и события. Они нужны редактору и компилятору. У внешних процессов Node.js другой API.

~~~ts
commands.add("bag", player => {
    const owner = players.get(player.id)?.identifier;
    if (!owner) return players.tell(player.id, "Нет постоянного идентификатора");
    const {slots, max_slots} = inventory.status(owner);
    players.tell(player.id, "Занято мест: " + slots + "/" + max_slots);
});
~~~

Соберите файл с установленным TypeScript:

~~~sh
tsc --strict --target ES2020 --lib ES2020 --module none --noEmitOnError brokestar.d.ts main.ts
~~~

В `resource.toml` укажите `server = ["main.js"]`. Регистрируйте обработчики при загрузке скрипта. В событии гарантированы `id`, `name` и `lang`; для полного состояния запрашивайте `players.get(id)` и учитывайте возможный `null`.

Для проверки уже написанного JavaScript без пересборки:

~~~sh
tsc --strict --target ES2020 --lib ES2020 --allowJs --checkJs --noEmit brokestar.d.ts main.js
~~~

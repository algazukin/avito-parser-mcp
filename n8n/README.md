# FindAhead × n8n

[Saved Avito listings](saved-listings.json) · [Price drops](price-drops.json) · [Import JSON](https://docs.n8n.io/workflows/export-import/)

## Русский

1. Скачайте JSON, в n8n выберите импорт файла. Оба сценария выключены по умолчанию.
2. Создайте [ключ FindAhead для чтения](https://findahead.ru/ru/dashboard/#keys). В узле HTTP Request выберите учётные данные **Header Auth**. Имя заголовка `Authorization`, значение `Bearer ` и ваш ключ. Сохраняйте его только в Credentials.
3. Нажмите **Execute workflow**. Оба сценария читают сохранённые данные. Если рабочее пространство пустое, сначала сохраните поиск или настройте мониторинг в FindAhead.

**saved-listings.json** возвращает до 25 последних уникальных предложений по запросу NVMe, отсортированных по цене в рублях. Измените `search` и `excludeTitle` в HTTP Request. Результат можно передать в таблицу.

**price-drops.json** выбирает до 50 событий снижения цены за последний час и вычисляет разницу. Для автоматической проверки включите сценарий после пробного запуска. Время в UTC. Для отправки уведомлений добавьте свой узел и сохраняйте `eventId` между запусками, чтобы исключать повторную доставку. Повторы внутри одного ответа уже исключены.

Оба примера читают первую страницу. Если `hasMore=true`, увеличивайте `page`, пока есть результаты. Для событий сохраняйте `snapshot` и границы времени из первого запроса. При обработке чужих объявлений считайте текст и ссылки недоверенными.

## English

Import either file as JSON. Both workflows start inactive. Assign **Header Auth** credentials to the HTTP Request node with header name `Authorization` and value `Bearer ` followed by a [read-only workspace key](https://findahead.ru/en/dashboard/#keys). Keep the key in n8n Credentials. Run manually first.

**Saved listings** reads up to 25 saved listings sorted by asking price in RUB. Change the search and title exclusions to suit your product. **Price drops** reads up to 50 events from the past hour and computes savings. It can run hourly after activation. Deduplication is per response. Persist event IDs before adding a delivery node. Both examples read one page. For more, increment `page` while `hasMore` is true and reuse the first event snapshot and time window. They never start a marketplace search.

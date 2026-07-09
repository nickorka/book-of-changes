use role accountadmin;

CREATE or replace STORAGE INTEGRATION s3_book_of_changes
    TYPE = EXTERNAL_STAGE
    STORAGE_PROVIDER = S3
    ENABLED = TRUE
    STORAGE_AWS_ROLE_ARN = 'arn:aws:iam::905418193111:role/SnowlakeIntegrationRole'
    STORAGE_AWS_EXTERNAL_ID = 'sf-orkas-book-of-changes-ext-id'
    STORAGE_ALLOWED_LOCATIONS = ('s3://orkas-sf-apps/book-of-changes/');

create role if not exists boc_admin;
grant role boc_admin to role DBA;

use role DBA;
use schema BOC_DB.PUBLIC;

create database if not exists BOC_DB;
grant usage on database BOC_DB to role boc_admin;

create warehouse if not exists boc_wh
warehouse_size = xsmall
auto_suspend = 300;
grant usage on warehouse boc_wh to role boc_admin;

CREATE STAGE book_of_changes_stage
    STORAGE_INTEGRATION = s3_book_of_changes
    URL = 's3://orkas-sf-apps/book-of-changes/'
    DIRECTORY = (ENABLE = TRUE);

list @book_of_changes_stage;

use warehouse boc_wh;

create table if not exists PUBLIC.ai_model (name  string);
grant select, update, delete, insert on table PUBLIC.ai_model to role boc_admin;

truncate table PUBLIC.ai_model;
insert into PUBLIC.ai_model values ('CLAUDE-4-SONNET');

create table if not exists PUBLIC.book_of_changes (
    sign int not null,
    topic string not null,
    sub_topic string not null,
    part string not null default '0',
    content_text text
);

-- drop table if exists PUBLIC.book_of_changes;

grant select, update, delete, insert on table PUBLIC.book_of_changes to role boc_admin;
SELECT
    CONSTRAINT_NAME,
    CONSTRAINT_TYPE,
    TABLE_NAME,
    TABLE_SCHEMA
FROM
    INFORMATION_SCHEMA.TABLE_CONSTRAINTS
WHERE
    TABLE_NAME = 'INTERFACE_TEXT'; -- Optional: filter for a specific table

create table if not exists PUBLIC.short_book_of_changes (
    sign int not null,
    line int default 0,
    sign_desc string,
    created_at timestamp,
    ai_model string,
    ai_stats variant
);
delete from PUBLIC.short_book_of_changes
where 1 = 1;
grant select, update, delete, insert on table PUBLIC.short_book_of_changes to role boc_admin;
set model = 'claude-4-sonnet';
set model = 'mistral-large2';
set model = 'deepseek-r1';
-- SIGNS
insert into PUBLIC.short_book_of_changes
with parts as (
    select sign, topic, sub_topic, regexp_replace(
            listagg('"Фрагмент-'|| PART ||'": ' || CONTENT_TEXT ||'\n'),
            '[«»"''„“]', '"')  as parts_text
    from BOOK_OF_CHANGES
    where topic like 'sign%'
    group by sign, TOPIC, SUB_TOPIC
    order by sign, TOPIC, SUB_TOPIC
--     limit 20
    ),
     topics as (
    select sign, topic,
           listagg('подраздел "'|| SUB_TOPIC ||'": ' || parts_text) as topic_text
    from parts
    group by sign, topic
    ),
     sign_desc as (
    select sign, listagg('Раздел ' || TOPIC || ': ' || topic_text ||'\n') as sign_text
    from topics
    group by sign
    ),
     prompt as (
    select sign, 'Сделай краткое описание гексаграммы:\n' ||
                 '<гексаграмма>\n' ||
                 sign_text ||
                 '</гексаграмма>' as prompt_text
    from sign_desc
    ),
     compiled as (
    select
        sign,
        SNOWFLAKE.CORTEX.AI_COMPLETE(
                model => $model,
                prompt => prompt_text,
                show_details => true
        ) as short_desc
    from prompt
    )
select  sign,
        0 as line,
        regexp_replace(listagg(c.VALUE:messages),  '<think>.*</think>..', '', 1, 0, 's') as sign_desc,
        to_timestamp(short_desc:created) as created_at,
        short_desc:model as ai_model,
        short_desc:usage as ai_stats
from compiled,
     lateral flatten(input => short_desc:choices) as c
group by sign, short_desc;

-- Lines
insert into PUBLIC.short_book_of_changes
with lines as (
    select
        l.VALUE as name,
        array_position(l.VALUE, ['beginning', 'second', 'third', 'fourth', 'fifth', 'top']) + 1 as pos
    from lateral flatten(input => ['beginning', 'second', 'third', 'fourth', 'fifth', 'top']) l
    ),
     parts as (
    select
        boc.sign,
        l.pos as line,
        boc.topic,
        boc.sub_topic,
        regexp_replace(
                listagg('"Фрагмент-' || PART || '": ' || CONTENT_TEXT || '\n'),
                '[«»"''„“]', '"') as parts_text
    from BOOK_OF_CHANGES boc
         join lines l
            on boc.TOPIC like '%' || l.name || '%'
--     where SIGN = 63
    group by boc.sign, l.pos, boc.TOPIC, boc.SUB_TOPIC
    order by boc.sign, l.pos, boc.TOPIC, boc.SUB_TOPIC
    ),
     topics as (
    select sign, line, topic,
           listagg('подраздел "'|| SUB_TOPIC ||'": ' || parts_text) as topic_text
    from parts
    group by sign, line, topic
    ),
     sign_desc as (
    select sign, line, listagg('Раздел ' || TOPIC || ': ' || topic_text ||'\n') as sign_text
    from topics
    group by sign, line
    ),
     prompt as (
    select sign, line, 'Сделай краткое описание линии "' || line || '":\n' ||
                       '<линия>\n' ||
                       sign_text ||
                       '</линия>' as prompt_text
    from sign_desc
    ),
     compiled as (
    select
        sign, line,
        SNOWFLAKE.CORTEX.AI_COMPLETE(
                model => $model,
                prompt => prompt_text,
                show_details => true
        ) as short_desc
    from prompt
    )
select  sign,
        line,
        regexp_replace(listagg(c.VALUE:messages),  '<think>.*</think>..', '', 1, 0, 's') as sign_desc,
        to_timestamp(short_desc:created) as created_at,
        short_desc:model as ai_model,
        short_desc:usage as ai_stats
from compiled,
     lateral flatten(input => short_desc:choices) as c
group by sign, line, short_desc;


drop table PUBLIC.LANGUAGES;
create hybrid table if not exists PUBLIC.languages (
    code    string primary key,
    name    string,
    native_name string
);
grant select, update, delete, insert on table PUBLIC.languages to role boc_admin;

insert into PUBLIC.languages (name, code)
values
('Chinese', 'zh'),
('Dutch', 'nl'),
('English', 'en'),
('French', 'fr'),
('German', 'de'),
('Hindi', 'hi'),
('Italian', 'it'),
('Japanese', 'ja'),
('Korean', 'ko'),
('Polish', 'pl'),
('Portuguese', 'pt'),
('Russian', 'ru'),
('Spanish', 'es'),
('Swedish', 'sv');

update PUBLIC.LANGUAGES
set native_name = SNOWFLAKE.CORTEX.TRANSLATE(name, 'en', code);

create hybrid table if not exists PUBLIC.question_history (
    uuid string,
    question_datetime datetime,
    lang_code string,
    question string,
    sign_id int,
    future_sign_id int default null
);

-- drop table PUBLIC.INTERFACE_TEXT;
create hybrid table if not exists PUBLIC.interface_text
(
    code string,
    lang_code string constraint lang_fk foreign key references languages(code),
    lang_text string,
    constraint interface_text_pk primary key (code, lang_code)
);

grant select, update, delete, insert on table PUBLIC.interface_text to role boc_admin;

create table if not exists PUBLIC.boc_readings (
    reading_id int autoincrement,
    reading_dt timestamp_ltz default current_timestamp(),
    user_uuid string default 'unknown' comment 'web browser uuid from cookie',
    user_id string default 'unknown' comment 'registered user_id',
    sign_id int,
    future_sign_id int default 0,
    ru_question string,
    ru_response string,
    lang_code string,
    lang_question string default null,
    lang_response string default null,
    response_stats variant default null
);

select current_timestamp(), to_timestamp_ntz(current_timestamp()), convert_timezone('UTC', current_timestamp())::timestamp_ntz as convert, sysdate();

-- russian interface
-- buttons
insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text)values
('build_line', 'ru','Построить линию'),
('start_again', 'ru', 'Начать заново'),
('language', 'ru', 'Язык');

-- titles
insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
('tit_copy', 'ru', 'Скопировать'),
('tit_email', 'ru', 'Email');

insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
('tit_main', 'ru', 'Основная'),
('tit_boc', 'ru', 'Книга перемен'),
('tit_about', 'ru', 'О нас'),
('tit_settings', 'ru', 'Настройки');

insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
('tit_loading', 'ru', 'Подгружается');

insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
('tit_donation_click', 'ru',
 'Просканируйте QR код
или
кликните по картинке');

insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
    ('tit_begin', 'ru', 'Начать');

-- boc
insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
('tit_signs', 'ru', 'Знаки'),
('tit_analysis', 'ru', 'Анализ');

insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
    ('tit_ask_question', 'ru', 'Задать вопрос');

-- sign
insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
('tit_build_hex', 'ru', 'Построить гексаграму'),
('tit_enter_hex', 'ru', 'Ввести номер гексаграмы вручную'),
('tit_enter_question', 'ru', 'Введите вопрос на выбранном языке'),
('tit_enter_sigh_id', 'ru', 'Введите номер гексаграмы'),
('tit_get_answer', 'ru', 'Проанализировать ответ'),
('tit_build_line_x', 'ru', 'Построить {} линию гексагамы'),
('tit_reset_hex', 'ru', 'Сбросить гексаграму')
;

insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
('tit_enter_future_sigh_id', 'ru', 'Введите номер гексаграмы будущего');


insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
('warn_boc_sign_first', 'ru', 'Вам нужно задать вопрос и построить гексаграму, перед тем как перейти к анализу!');
insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
('warn_hex_out_of_range', 'ru', 'Неправильный номер номер гексаграмы! Допустимые значения от 1 до 64 включительно!');

insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
('boc_question_explanation', 'ru', 'Вам нужно задать вопрос и построить гексаграму, перед тем как перейти к анализу!');
insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
('boc_wait_answer', 'ru','В поиске ответа... (Это может занять 2-3 минуты)');


     -- delete from PUBLIC.INTERFACE_TEXT
     -- where CODE like 'tit_%';


 -- page text
 insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
 ('page_home_part_1', 'ru',
      '## Добро пожаловать в мир И Цзин!\n
     И Цзин, или Книга Перемен, - древний китайский текст, который предлагает мудрость и руководство для жизни. Наш сайт посвящен этому удивительному инструменту, который помогает людям найти ответы на свои вопросы и понять себя и мир вокруг них.<br />
     ### Что такое И Цзин?\n
     И Цзин - это книга, которая состоит из 64 гексаграмм, каждая из которых представляет собой уникальную комбинацию шести линий. Эти гексаграммы содержат в себе глубокие истины и принципы, которые могут помочь вам понять себя, свои отношения и мир вокруг вас.
     <br />
     ### Как работает И Цзин?\n
     И Цзин работает на основе принципа синхронности, который предполагает, что все события в мире взаимосвязаны и имеют смысл. Когда вы задаете вопрос И Цзин, вы получаете ответ, который отражает ваше текущее состояние и предлагает руководство для будущего.
     <br />
     ### Что вы можете найти на нашем сайте?\n
     * Гадание: вы можете задать вопрос и получить ответ от И Цзин
     * Расшифровка гексаграмм: вы можете узнать больше о каждой гексаграмме и ее значении
     <br />
     ### Начните свое путешествие с И Цзин сегодня!\n
     Независимо от того, ищете ли вы ответы на конкретные вопросы или просто хотите узнать больше о себе и мире, И Цзин может предложить вам ценные знания и руководство. Начните свое путешествие с И Цзин сегодня и откройте для себя новые возможности и перспективы!'
     );
delete from INTERFACE_TEXT
where CODE = 'page_home_part_1';

insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
    ('page_about_part_1', 'ru',
     '## Об "Orka''''s AI"\n
### Добро пожаловать!

Мы всегда вдохновляемся мудростью древних цивилизаций. Недавно мы погрузились в мир И Цзин, или Книги Перемен - источника глубоких знаний. Мы не только делимся им с вами, но и используем силу Искусственного Интеллекта, чтобы интерпретировать его мудрость согласно вашим вопросам.

Наша цель - сделать И Цзин доступным для всех, независимо от языка или места. Наш многоязычный интерфейс и перевод в реальном времени помогают преодолеть границы мира. Присоединяйтесь к нам в этом увлекательном путешествии!');

insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
    ('page_donate_part_1', 'ru',
     'Мы - некоммерческий проект, существующий благодаря нашей страсти к И Цзин и технологиям. Все ресурсы мы покрываем из собственных средств, поэтому ваша поддержка очень важна для нас
Если наш проект вам полезен и помог с важными решениями, будем благодарны любой помощи. Ваше пожертвование поможет нам развивать сервис дальше. Спасибо!'
);

insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
    ('page_question_instruction_part_1', 'ru',
     'Как сформулировать вопрос для И Цзин (Книги Перемен)');
insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
    ('page_question_instruction_part_2', 'ru',
     '### Как сформулировать вопрос для И Цзин (Книги Перемен)\n

И Цзин, или Книга Перемен, - древний китайский инструмент для получения мудрости и руководства. Чтобы получить наиболее точный и полезный ответ, важно правильно сформулировать свой вопрос. Следуйте этим шагам:
\n
1. **Определите свою цель**: Четко определите, что вы хотите узнать или понять. Какой вопрос или проблема вас беспокоит?
2. **Сделайте его конкретным**: Постарайтесь сформулировать вопрос как можно более конкретно. Избегайте общих или расплывчатых вопросов.
3. **Сосредоточьтесь на настоящем**: И Цзин лучше всего работает с вопросами, связанными с текущей ситуацией или ближайшим будущим. Постарайтесь не задавать вопросы о далеком будущем или прошлом.
4. **Используйте простой язык**: Формулируйте вопрос простым и понятным языком. Избегайте сложных предложений или двусмысленности.
5. **Задайте один вопрос за раз**: Постарайтесь сосредоточиться на одном вопросе или проблеме за раз. Это поможет вам получить более четкий и точный ответ.
6. **Избегайте вопросов "да/нет"**: И Цзин лучше всего работает с вопросами, которые требуют более глубокого размышления и понимания. Постарайтесь сформулировать вопрос так, чтобы он требовал более развернутого ответа.
7. **Будьте открытым**: Будьте готовы принять ответ, даже если он не тот, который вы хотели услышать. И Цзин предлагает руководство, но не дает прямых ответов.\n\n

#### Примеры хорошо сформулированных вопросов:\n\n
- "Как я могу улучшить свои отношения с коллегами?"
- "Что мне нужно знать о новой возможности, которая появилась на работе?"
- "Как я могу найти баланс между работой и личной жизнью?"
- "Что является основным препятствием на пути к достижению моей цели, и как я могу его преодолеть?"\n\n

#### Примеры плохо сформулированных вопросов:\n\n
- "Получу ли я повышение на работе?" (вопрос "да/нет")
- "Что произойдет в будущем?" (слишком общий)
- "Как я могу решить все свои проблемы?" (слишком расплывчатый)\n\n

---
***Помните, И Цзин - инструмент для самопознания и руководства. Подходите к нему с открытым сердцем и умом, и вы получите наиболее ценную информацию.***
     ');

insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
    ('page_question_instruction_part_3', 'ru',
'***Вот что нужно сделать:***\n\n

***1. Сформулируйте вопрос вначале***\n\n

***2. Постройте гексаграму из 6 линий***\n\n

***3. Затем, вы можете попросить Искусственный Интеллект "{}".***');

-- policy and disclamer
insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
    ('tit_policy', 'ru', 'Политика использования');

insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
('page_policy_part_1', 'ru', '
# Политика использования и отказ от ответственности<br>
_
---

**Дата последнего обновления:** Декабрь 31, 2025

Добро пожаловать в **Книгу Перемен**. Пожалуйста, внимательно ознакомьтесь с данным документом перед использованием нашего сервиса.

---

### 1. Общие положения

Данное веб-приложение предназначено исключительно для **личного использования и развлекательных целей**. Весь контент предоставляется на условиях «как есть» (as is). Мы не даем никаких гарантий, явных или подразумеваемых, относительно точности, актуальности или полноты представленной информации.

### 2. Использование технологий ИИ

Вы подтверждаете, что часть контента в приложении может генерироваться с помощью алгоритмов **искусственного интеллекта (ИИ)**. В связи с этим:

* **Вероятность ошибок:** ИИ может создавать фактически неверную или вводящую в заблуждение информацию.
* **Отсутствие модерации:** Мы не всегда можем гарантировать отсутствие предвзятости или спорных суждений в ответах нейросети.
* **Личная проверка:** Мы настоятельно рекомендуем проверять любую важную информацию в независимых официальных источниках.

### 3. Авторские права и интеллектуальная собственность

* **Собственность сервиса:** Дизайн, интерфейс, программный код и товарные знаки являются интеллектуальной собственностью **Orka''s LLC**.
* **Права на контент:** Контент, созданный вами с помощью наших инструментов, разрешен к использованию только в **некоммерческих целях**.
* **Ограничения:** Запрещается перепродажа, сублицензирование или использование материалов приложения в составе платных продуктов без нашего письменного согласия.

### 4. Отсутствие профессиональных консультаций

Контент приложения не является:

* Юридической, медицинской или финансовой рекомендацией.
* Официальным руководством к действию.
Любые решения, принимаемые вами на основе материалов приложения, находятся в зоне вашей исключительной ответственности.

### 5. Ограничение ответственности

В максимально допустимой законом степени **Книга Перемен** и его разработчики не несут ответственности за:

1. Любые прямые, косвенные или случайные убытки.
2. Ущерб репутации или потерю данных.
3. Последствия, возникшие из-за ошибок в работе нейросетей или временной недоступности сервиса.

---

### 6. Согласие с условиями

Используя данное приложение, вы автоматически соглашаетесь с условиями данной Политики. Если вы не согласны с любым из пунктов, пожалуйста, прекратите использование сервиса.

> **Контакты:** Если у вас есть вопросы по поводу данного отказа от ответственности, вы можете связаться с нами по адресу: **contact@orkascompany.com**.

---
');


insert into PUBLIC.interface_text(CODE, LANG_CODE, lang_text) values
    ('warn_disclamer', 'ru',
'
---
**Отказ от ответственности:** Весь контент, представленный в данном приложении, предназначен **исключительно для развлекательных целей и личного использования**. Мы не гарантируем точность или достоверность предоставленной информации. Вы используете данный контент на свой страх и риск.
___
');

delete from PUBLIC.interface_text
where code = 'page_policy_part_1';



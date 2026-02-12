use role DBA;
use schema BOC_DB.PUBLIC;

create or replace procedure get_interface(lang string)
returns string
language python
runtime_version = '3.11'
PACKAGES = ('snowflake-snowpark-python')
handler = 'get_interface'
as $$
import snowflake.snowpark as snowpark
import snowflake.snowpark.functions as F
import json
def get_interface(session: snowpark.Session, lang: str) -> str:
    sql = f"""
    select ru_int.CODE,
       lang_int.LANG_CODE,
       case
           when lang_int.LANG_CODE is null then SNOWFLAKE.CORTEX.TRANSLATE(ru_int.LANG_TEXT, 'ru', '{lang}')
           else lang_int.LANG_TEXT
        end as LANG_TEXT
    from INTERFACE_TEXT ru_int
    left join INTERFACE_TEXT as lang_int
      on ru_int.CODE = lang_int.CODE
    and lang_int.LANG_CODE = '{lang}'
    where ru_int.LANG_CODE = 'ru';
    """

    df = session.sql(sql)
    try:
        df = df.cache_result()
        new_lang_rec_df = (
            df
            .filter(df['LANG_CODE'].isNull())
            .withColumn('LANG_CODE', F.lit(lang))
        )
        if new_lang_rec_df.count() > 0:
            new_lang_rec_df.select('CODE', 'LANG_CODE', 'LANG_TEXT').write.insert_into('INTERFACE_TEXT')

        pd_df = df.select('CODE', 'LANG_TEXT').to_pandas()
    except:
        return None
    finally:
        if df.is_cached:
            df.drop_table()


    json_str = json.dumps(dict(zip(pd_df['CODE'], pd_df['LANG_TEXT'])))

    return json_str
$$

call get_interface('ru');

create or replace procedure get_trigram_info(lang string)
    returns string
    language python
    runtime_version = '3.11'
    PACKAGES = ('snowflake-snowpark-python')
    handler = 'get_interface'
as $$
import snowflake.snowpark as snowpark
import snowflake.snowpark.functions as F
import json
def get_interface(session: snowpark.Session, lang: str) -> str:
    sql = f"""
    select ru_tri.BINARY_SIGN,
       lang_tri.LANG_CODE,
       case
           when lang_tri.LANG_CODE is null then SNOWFLAKE.CORTEX.TRANSLATE(ru_tri.SIGN_NAME, 'ru', '{lang}')
           else lang_tri.SIGN_NAME
           end as LANG_TEXT
    from TRIGRAM_INFO ru_tri
         left join TRIGRAM_INFO as lang_tri
                   on ru_tri.BINARY_SIGN = lang_tri.BINARY_SIGN
                       and lang_tri.LANG_CODE = '{lang}'
    where ru_tri.LANG_CODE = 'ru'
    """

    df = session.sql(sql)
    try:
        df = df.cache_result()
        new_lang_rec_df = (
            df
            .filter(df['LANG_CODE'].isNull())
            .withColumn('LANG_CODE', F.lit(lang))
        )
        if new_lang_rec_df.count() > 0:
            new_lang_rec_df.select('BINARY_SIGN', 'LANG_CODE', 'LANG_TEXT').write.insert_into('TRIGRAM_INFO')

        pd_df = df.select('BINARY_SIGN', 'LANG_TEXT').to_pandas()
    except:
        return None
    finally:
        if df.is_cached:
            df.drop_table()


    json_str = json.dumps(dict(zip(pd_df['BINARY_SIGN'], pd_df['LANG_TEXT'])))

    return json_str
$$

create or replace procedure get_sign_info(lang string, sign array)
    returns string
    language python
    runtime_version = '3.11'
    PACKAGES = ('snowflake-snowpark-python')
    handler = 'main'
as $$
import snowflake.snowpark as snowpark
import snowflake.snowpark.functions as F
import json
def main(session: snowpark.Session, lang: str, signs: list) -> str:
    signs_str = ','.join([str(s) for s in signs])
    sql = f"""
    select ru_sign.SIGN,
       ru_sign.BINARY_SIGN,
       lang_sign.LANG_CODE,
       case
           when lang_sign.LANG_CODE is null then SNOWFLAKE.CORTEX.TRANSLATE(ru_sign.SIGN_NAME, 'ru', '{lang}')
           else lang_sign.SIGN_NAME
           end as LANG_SIGN_NAME,
       case
           when lang_sign.LANG_CODE is null then SNOWFLAKE.CORTEX.TRANSLATE(ru_sign.SIGN_INFO, 'ru', '{lang}')
           else lang_sign.SIGN_INFO
           end as LANG_SIGN_INFO
    from SIGNS_INFO ru_sign
         left join SIGNS_INFO as lang_sign
                   on ru_sign.SIGN = lang_sign.SIGN
                       and lang_sign.LANG_CODE = '{lang}'
    where ru_sign.LANG_CODE = 'ru'
      and ru_sign.SIGN in ({signs_str})
    """

    df = session.sql(sql)
    try:
        df = df.cache_result()
        new_lang_rec_df = (
            df
            .filter(df['LANG_CODE'].isNull())
            .withColumn('LANG_CODE', F.lit(lang))
        )
        if new_lang_rec_df.count() > 0:
            new_lang_rec_df.select('SIGN', 'BINARY_SIGN', 'LANG_CODE', 'LANG_SIGN_NAME', 'LANG_SIGN_INFO').write.insert_into('SIGNS_INFO')

        pd_df = df.select('SIGN', 'BINARY_SIGN', 'LANG_SIGN_NAME', 'LANG_SIGN_INFO').to_pandas()
    except Exception as e:
        return e
    finally:
        if df.is_cached:
            df.drop_table()


    json_str = json.dumps(pd_df.to_dict('records'))

    return json_str
$$

create or replace procedure get_sign_info_bin(lang string, binary_code array)
    returns string
    language python
    runtime_version = '3.11'
    PACKAGES = ('snowflake-snowpark-python')
    handler = 'main'
as $$
import snowflake.snowpark as snowpark
import snowflake.snowpark.functions as F
import json
def main(session: snowpark.Session, lang: str, binary_code: list) -> str:
    binary_code_str = "'" + "','".join([str(s) for s in binary_code]) + "'"
    sql = f"""
    select ru_sign.SIGN,
       ru_sign.BINARY_SIGN,
       lang_sign.LANG_CODE,
       case
           when lang_sign.LANG_CODE is null then SNOWFLAKE.CORTEX.TRANSLATE(ru_sign.SIGN_NAME, 'ru', '{lang}')
           else lang_sign.SIGN_NAME
           end as LANG_SIGN_NAME,
       case
           when lang_sign.LANG_CODE is null then SNOWFLAKE.CORTEX.TRANSLATE(ru_sign.SIGN_INFO, 'ru', '{lang}')
           else lang_sign.SIGN_INFO
           end as LANG_SIGN_INFO
    from SIGNS_INFO ru_sign
         left join SIGNS_INFO as lang_sign
                   on ru_sign.SIGN = lang_sign.SIGN
                       and lang_sign.LANG_CODE = '{lang}'
    where ru_sign.LANG_CODE = 'ru'
      and ru_sign.BINARY_SIGN in ({binary_code_str})
    """

    df = session.sql(sql)
    try:
        df = df.cache_result()
        new_lang_rec_df = (
            df
            .filter(df['LANG_CODE'].isNull())
            .withColumn('LANG_CODE', F.lit(lang))
        )
        if new_lang_rec_df.count() > 0:
            new_lang_rec_df.select('SIGN', 'BINARY_SIGN', 'LANG_CODE', 'LANG_SIGN_NAME', 'LANG_SIGN_INFO').write.insert_into('SIGNS_INFO')

        pd_df = df.select('SIGN', 'BINARY_SIGN', 'LANG_SIGN_NAME', 'LANG_SIGN_INFO').to_pandas()
    except Exception as e:
        return e
    finally:
        if df.is_cached:
            df.drop_table()


    json_str = json.dumps(pd_df.to_dict('records'))

    return json_str
$$


call get_sign_info('ru', [1, 64]);

drop procedure get_boc_answer(string, string, int, int, string);
create or replace procedure get_boc_answer_old(
    lang string, question string,
    sign_id int, future_sign_id int default 0,
    model string default 'mistral-large2',
    user_uuid string  default 'unknown',
    user_id string default 'unknown'
)
    returns string
    language python
    runtime_version = '3.11'
    PACKAGES = ('snowflake-snowpark-python', 'snowflake-ml-python')
    handler = 'get_boc_answer'
as $$
import snowflake.snowpark as snowpark
from snowflake.cortex import complete
import json
import copy
import traceback
def get_boc_answer(
        session: snowpark.Session,
        lang: str,
        question: str,
        sign_id: int,
        future_sign_id: int = 0,
        model: str = 'mistral-large2',
        user_uuid: str = 'unknown',
        user_id: str = 'unknown'
    ) -> str:
    line_to_name_map = ['beginning', 'second', 'third', 'fourth', 'fifth', 'top']
    ru_line_to_name_map = ['начальная', 'вторая', 'третья', 'четвертая', 'пятая', 'верхняя']
    sign_ids = str(sign_id)
    lines = []
    if future_sign_id > 0:
        sign_ids += f',{future_sign_id}'

    signs = session.sql(f"""
        select SIGN, BINARY_SIGN
        from SIGNS_INFO
        where SIGN in ({sign_ids})
          and LANG_CODE = 'ru'
    """).to_pandas().to_dict('records')

    if future_sign_id == 0:
        bin_id = signs[0]['BINARY_SIGN']
        f_bin_id = None
    elif signs[0]['SIGN'] == sign_id:
        bin_id = signs[0]['BINARY_SIGN']
        f_bin_id = signs[1]['BINARY_SIGN']
    else:
        bin_id = signs[1]['BINARY_SIGN']
        f_bin_id = signs[0]['BINARY_SIGN']

    if f_bin_id is not None:
        l_bin_id = list(bin_id)
        l_f_bin_id = list(f_bin_id)
        for i, d in enumerate(l_bin_id):
            if d != l_f_bin_id[i]:
                d_suffix = '6' if d == '0' else '9'
                lines.append(f'{line_to_name_map[i]}_{d_suffix}')

    ru_question = question
    if lang != 'ru':
        ru_question = session.sql(f"select AI_TRANSLATE('{question}', '{lang}', 'ru') as Q").collect()[0]['Q']

    # prompt = f"""Подготовь лаконичный ответ на вопрос.
    #         <вопрос>
    #         {ru_question}
    #         </вопрос>
    #         Ответ должен содержать краткое описание основного знака с учетом вопроса.
    #         <основной знак>
    #         "
    # """
    prompt = f"""Подготовь ответ на вопрос в контексте основного знака.
            <вопрос>
            {ru_question}
            </вопрос>
            <основной знак>
            "
    """
    df = (
        session
        .sql(f"select sign, topic, sub_topic, part, content_text from public.book_of_changes where sign in ({sign_ids})")
        .cache_result()
    )

    sign_df = df.filter(f"(topic like 'sign%') and (sign = {sign_id})")
    result = sign_df.collect()
    for row in result:
        prompt += f"""Раздел {row['TOPIC']}, подраздел  {row['SUB_TOPIC']}, содержимое: {row['CONTENT_TEXT']}\n"""

    prompt += """
    "
    </основной знак>
    """

    future_prompt = ''
    if future_sign_id > 0:
        line_filters = f"(sign = {sign_id}) and ("
        for i, l in enumerate(lines):
            line_filters += ' or ' if i > 0 else ''
            line_filters += f"(topic like '%{l}%')"
        line_filters += ")"
        case_df = df.filter(line_filters)
        result = case_df.collect()
        cases = ''
        for row in result:
            line_name = str(row['TOPIC'])
            line_name_idx = 0
            if line_name.startswith('line_'):
                line_name_idx = 1
            line_name =  ru_line_to_name_map[line_to_name_map.index(line_name.split('_')[line_name_idx])]
            line_name = line_name.capitalize()
            # cases += f"""Дополнительные обстоятельства для "{line_name} линия", подраздел  {row['SUB_TOPIC']}, содержимое: {row['CONTENT_TEXT']}\n"""
            cases += f"""Дополнительные обстоятельства для "{line_name} линия", подраздел  "{row['SUB_TOPIC']}", содержимое:: {row['CONTENT_TEXT']}\n"""

        future_sign_df = df.filter(f"(topic like 'sign%') and (sign = {future_sign_id})")
        result = future_sign_df.collect()
        future_sign = ''
        for row in result:
            future_sign += f"""Раздел {row['TOPIC']}, подраздел  {row['SUB_TOPIC']}, содержимое: {row['CONTENT_TEXT']}\n"""

        # future_prompt = f"""
        #             Ответ должен содержать краткое описание дополнительных обстоятельств с учетом вопроса.
        #             <дополнительные обстоятелства>
        #             "
        #             {cases}
        #             "
        #             </дополнительные обстоятелства>
        #             Ответ должен содержать краткое описание знака будущего с учетом вопроса.
        #             <знак будущего>
        #             "
        #             {future_sign}
        #             "
        #             </знак будущего>
        #
        #             Заключительный ответ должен учитывать основной знак и знак будущего с учетом дополнительных обстоятельств.
        #             """
        future_prompt = f"""
                    <дополнительные обстоятелства>

                    {cases}

                    </дополнительные обстоятелства>
                    <знак будущего>

                    {future_sign}

                    </знак будущего>

                    Ответ должен учитывать знак будущего с учетом дополнительных обстоятельств основного знака.
                    """

    prompt += future_prompt + """ Подготовь ответ на поставленный вопрос в фомате markdown.

    Ответ:

    """

    prompt = prompt.replace('„', '"').replace('“', '"').replace('«', '"').replace('»', '"')

    # return prompt

    # ru_responce = complete(model='mistral-large2', prompt=prompt, session=session).replace("$", "\$")
    ru_answer = ''
    answer = ''
    there_is_error = False
    try:
        responce_dict = json.loads(session.sql(f"""select AI_COMPLETE(model => '{model}', prompt => '{prompt}', show_details => true) as R""").collect()[0]['R'])
        ru_answer = responce_dict['choices'][0]['messages']
    except Exception as e:
        there_is_error = True
        answer = f'ERROR: Something went wrong AI_COMPILE with prompt:\n{prompt}\n Please contact us for the error.\n{e}\n{"".join(traceback.format_exception(e))}'

    if not there_is_error:
        try:
            if lang == 'ru':
                answer = ru_answer
            else:
                lang_msg = session.sql(f"select ai_translate('{ru_answer}', 'ru', '{lang}') as A").collect()[0]['A']
                answer = lang_msg.replace('\n', '\n\n')
        except Exception as e:
            answer = f'ERROR: Something went wrong with AI_TRANSLAKE for answer:\n{ru_answer}\nPlease contact us for the error.\n{e}\n{"".join(traceback.format_exception(e))}'

    df.drop_table()

    # del responce_dict['choices']
    # stats_str = json.dumps(responce_dict)
    # sql = f"""insert into BOC_READINGS (READING_DT, USER_UUID, USER_ID, SIGN_ID, FUTURE_SIGN_ID, RU_QUESTION, RU_RESPONSE,
    #                       LANG_CODE, LANG_QUESTION, LANG_RESPONSE, RESPONSE_STATS)
    # select current_timestamp(), '{user_uuid}', '{user_id}', {sign_id}, {future_sign_id},
    # '{ru_question.replace("'", "''")}',
    # '{ru_answer.replace("'", "''")}',
    # '{lang}',
    # '{question.replace("'", "''")}',
    # '{answer.replace("'", "''")}',
    # parse_json('{stats_str}')
    # """
    #
    # session.sql(sql).collect()

    return answer
    # return sql
$$

call GET_BOC_ANSWER('en', 'Should I postpone the test?', 11, 0);

select parse_json('{"created": 1767134419, "model": "mistral-large2", "usage": {"completion_tokens": 447, "prompt_tokens": 28451, "total_tokens": 28898}}');


select *
from PUBLIC.BOOK_OF_CHANGES
where SIGN = '11'
and TOPIC = 'sign_big_picture'
and SUB_TOPIC = 'Сводные толкования';

update PUBLIC.BOOK_OF_CHANGES
set CONTENT_TEXT = 'Сводные толковаfя Изречения по родам Чжу Си «Кроить» означает разрезать на части. Слово «помощь» указывает на то, что Небо и Земля опираются друг на друга и связаны друг с другом в своей работе. Мудрецу не нужно что-то выдумывать и изобретать, он просто должен правильно раскроить ту ткань, которая у него уже есть. Точно так же Сила дыхания преобразуется в течение 1 года, и мудрый человек создает время весны, лета, осени и зимы вместе с ней. говорит: «Сила дыхания преобразуется и течет в потоке, инь и ян связаны друг с другом и продолжают друг друга. Мудрый человек делает свой крой из великой Силы дыхания времени, разделяя ее на части: на весну, лето, осень и зиму. Облик и очертания Земли разделяются по частям и наделам, по долготе и широте, мудрый человек, таким образом, также кроит Силу дыхания пространства на части, создавая восток, запад, юг и север. Именно так следует понимать слова "кроит и создает Путь Неба и Земли"! Весна порождает, осень несет погибель, и таковы природные свойства круга времен. Высоко растет просо, низко – рис. Таковы соответствия по Земным очертаниям. Мудрый человек помогает этому мироустройству. Весной он побуждает пахать, а осенью собирать урожай. На высоте сажать просо, а внизу сажать рис. Так он помогает проявляться должному между Небом и Землей». Ван Шэньцзы говорит: «Небо и Земля соединяются, инь и ян входят в согласие. 10 000 сущностей, следовательно, создают СОГЛАСОВАННОСТЬ. Государь людей уподобляется этому образу и кроит этот Путь, способствуя тому, что нужно. И между Небом и Землей не останется ни одной сущности, которая бы не была в состоянии СОГЛАСОВАННОСТИ».'
where SIGN = '11'
and TOPIC = 'sign_big_picture'
and SUB_TOPIC = 'Сводные толкования';

create or replace procedure get_boc_answer_long(
    lang string, question string,
    sign_id int, future_sign_id int default 0,
    model string default 'mistral-large2',
    user_uuid string  default 'unknown',
    user_id string default 'unknown'
)
    returns string
    language python
    runtime_version = '3.11'
    PACKAGES = ('snowflake-snowpark-python', 'snowflake-ml-python')
    handler = 'get_boc_answer'
as $$
import snowflake.snowpark as snowpark
from snowflake.cortex import complete
import json
import copy
import traceback
def clean_text(text:str) -> str:
    res = text.replace('«', '"').replace('»', '"')
    res = res.replace('"', '"').replace("'", '"')
    res = res.replace('„', '"').replace('“', '"')
    return res
def get_boc_answer(
        session: snowpark.Session,
        lang: str,
        question: str,
        sign_id: int,
        future_sign_id: int = 0,
        model: str = 'mistral-large2',
        user_uuid: str = 'unknown',
        user_id: str = 'unknown'
) -> str:
    line_to_name_map = ['beginning', 'second', 'third', 'fourth', 'fifth', 'top']
    ru_line_to_name_map = ['начальная', 'вторая', 'третья', 'четвертая', 'пятая', 'верхняя']
    sign_ids = str(sign_id)
    response_format= {
        'type': 'json',
        'schema': {
            'type': 'object',
            'properties': {
                'question': {'type': 'string'},
                'main_sign_summarization': {'type': 'string'}
            },
            'required': [
                'question',
                'main_sign_summarization'
            ]
        }
    }
    lines = []
    if future_sign_id > 0:
        sign_ids += f',{future_sign_id}'

    signs = session.sql(f"""
        select SIGN, BINARY_SIGN
        from SIGNS_INFO
        where SIGN in ({sign_ids})
          and LANG_CODE = 'ru'
    """).to_pandas().to_dict('records')

    if future_sign_id == 0:
        bin_id = signs[0]['BINARY_SIGN']
        f_bin_id = None
    elif signs[0]['SIGN'] == sign_id:
        bin_id = signs[0]['BINARY_SIGN']
        f_bin_id = signs[1]['BINARY_SIGN']
    else:
        bin_id = signs[1]['BINARY_SIGN']
        f_bin_id = signs[0]['BINARY_SIGN']

    if f_bin_id is not None:
        l_bin_id = list(bin_id)
        l_f_bin_id = list(f_bin_id)
        for i, d in enumerate(l_bin_id):
            if d != l_f_bin_id[i]:
                d_suffix = '6' if d == '0' else '9'
                lines.append(f'{line_to_name_map[i]}_{d_suffix}')

    ru_question = question
    if lang != 'ru':
        ru_question = session.sql(f"select AI_TRANSLATE('{question}', '{lang}', 'ru') as Q").collect()[0]['Q']

    # prompt = f"""Подготовь лаконичный ответ на вопрос.
    #         <вопрос>
    #         {ru_question}
    #         </вопрос>
    #         Ответ должен содержать краткое описание основного знака с учетом вопроса.
    #         <основной знак>
    #         "
    # """
    prompt = f"""Подготовь ответ на вопрос в контексте основного знака.
            <вопрос>
            {ru_question}
            </вопрос>
    """
    main_sign = "<основной_знак>"
    df = (
        session
        .sql(f"select sign, topic, sub_topic, part, content_text from public.book_of_changes where sign in ({sign_ids})")
        .cache_result()
    )

    sign_df = df.filter(f"(topic like 'sign%') and (sign = {sign_id})")
    result = sign_df.collect()
    for row in result:
        main_sign += f"""Основной знак {row['TOPIC']}, подраздел  **{row['SUB_TOPIC']}**, содержимое: {row['CONTENT_TEXT']}\n"""

    main_sign += """
    </основной_знак>
    """
    main_sign_prompt = f"""Сделай краткое описание основного знака:
    {clean_text(main_sign)}
    """
    main_sign = ''
    try:
        responce_dict = json.loads(session.sql(
            f"""select AI_COMPLETE(
                    model => '{model}',
                    prompt => '{main_sign_prompt}',
                    show_details => true
                ) as R"""
        ).collect()[0]['R'])
        for msg_dict in responce_dict['choices']:
            main_sign += msg_dict['messages'] + '\n\n'
    except Exception as e:
        answer = f'ERROR: Something went wrong with main sign:\n\n{main_sign_prompt}\n\nPlease contact us for the error.\n{e}\n{"".join(traceback.format_exception(e))}'
        return answer

    if len(main_sign) > 0:
        prompt += f"""
        <основной_знак>
            {main_sign}
        </основной_знак>
        """
        future_prompt = ''
        if future_sign_id > 0:
            line_filters = f"(sign = {sign_id}) and ("
            for i, l in enumerate(lines):
                line_filters += ' or ' if i > 0 else ''
                line_filters += f"(topic like '%{l}%')"
            line_filters += ")"
            case_df = df.filter(line_filters)
            result = case_df.collect()
            cases = ''
            for row in result:
                # cases += f"""Дополнительное обстоятельство {row['TOPIC']}, подраздел  **{row['SUB_TOPIC']}**, содержимое: {row['CONTENT_TEXT']}\n"""
                line_name = str(row['TOPIC'])
                line_name_idx = 0
                if line_name.startswith('line_'):
                    line_name_idx = 1
                line_name =  ru_line_to_name_map[line_to_name_map.index(line_name.split('_')[line_name_idx])]
                line_name = line_name.capitalize()
                cases += f"""Дополнительные обстоятельства "{line_name} линия" гексаграммы: {row['CONTENT_TEXT']}\n"""

            future_sign_df = df.filter(f"(topic like 'sign%') and (sign = {future_sign_id})")
            result = future_sign_df.collect()
            future_sign = ''
            for row in result:
                future_sign += f"""Знак будущего {row['TOPIC']}, подраздел  **{row['SUB_TOPIC']}**, содержимое: {row['CONTENT_TEXT']}\n"""

            cases_prompt = f"""Сделай краткое описание дополнительных обстоятельств:
                        <дополнительные_обстоятелства>

                        {clean_text(cases)}

                        </дополнительные_обстоятелства>
                        """
            cases = ''
            try:
                responce_dict = json.loads(session.sql(
                    f"""select AI_COMPLETE(
                            model => '{model}',
                            prompt => '{cases_prompt}',
                            show_details => true
                        ) as R"""
                ).collect()[0]['R'])
                for msg_dict in responce_dict['choices']:
                    cases += msg_dict['messages'] + '\n\n'

                prompt += f"""При ответе учти влияние дополнительных обстоятелств:
                    <дополнительные_обстоятельства>
                        {cases}
                    </дополнительные_обстоятельства>
                """
            except Exception as e:
                answer = f'ERROR: Something went wrong with cases:\n\n{cases_prompt}\n\nPlease contact us for the error.\n{e}\n{"".join(traceback.format_exception(e))}'
                return answer

            future_prompt = f"""Сделай краткое описание для знака будущего:
                        <знак_будущего>

                        {clean_text(future_sign)}

                        </знак_будущего>
                        """
            future_sign = ''
            try:
                responce_dict = json.loads(session.sql(
                    f"""select AI_COMPLETE(
                            model => '{model}',
                            prompt => '{future_prompt}',
                            show_details => true
                        ) as R"""
                ).collect()[0]['R'])
                for msg_dict in responce_dict['choices']:
                    future_sign += msg_dict['messages'] + '\n\n'
            except Exception as e:
                answer = f'ERROR: Something went wrong with future prompt:\n\n{future_prompt}\n\nPlease contact us for the error.\n{e}\n{"".join(traceback.format_exception(e))}'
                return answer
            if len(future_sign) > 0:
                prompt += f"""

                    Дополнительных обстоятелства могут привести к описанию знака будущего:

                    <знак_будущего>
                    {future_sign}
                    </знак_будущего>
                """
            response_format['schema']['properties']['additional_circumstances_summarization'] = {'type': 'string'}
            #     'type': 'array',
            #     'items': {
            #         'type': 'object',
            #         'properties': {
            #             'additional_circumstance': { 'type': 'string' }
            #         }
            #     }
            # }
            response_format['schema']['properties']['future_sign_summarization'] = {'type': 'string'}
            response_format['schema']['required'] += ['future_sign_summarization', 'additional_circumstances_summarization']

        response_format['schema']['properties']['recommendations'] = {'type': 'string'}
        response_format['schema']['properties']['summarization'] = {'type': 'string'}

        response_format['schema']['required'] += ['summarization']

        prompt += """ Подготовь ответ на поставленный вопрос в фомате markdown.

        Ответ:

        """

        prompt = clean_text(prompt)

        # return [prompt]

        # ru_responce = complete(model='mistral-large2', prompt=prompt, session=session).replace("$", "\$")
        ru_answer = ''
        answer = ''

        try:
            responce_dict = json.loads(session.sql(
                f"""select AI_COMPLETE(
                        model => '{model}',
                        prompt => '{prompt}',
                        show_details => true
                    ) as R"""
            ).collect()[0]['R'])
            # ru_answer = responce_dict['choices'][0]['messages']
            # if lang == 'ru':
            #     answer = ru_answer
            # else:
            #     lang_msg = session.sql(f"select ai_translate('{ru_answer}', 'ru', '{lang}') as A").collect()[0]['A']
            #     answer = lang_msg.replace('\n', '\n\n')
            ru_answer = ''
            for msg_dict in responce_dict['choices']:
                ru_answer += msg_dict['messages'] + '\n\n'
        except Exception as e:
            answer = f'ERROR: Something went wrong with final stage:\n\n{prompt}\n\n Please contact us for the error.\n{e}\n{"".join(traceback.format_exception(e))}'

    else:
        ru_answer = f'Не могу найти описание гексаграмы {sign_id}'

    try:
        if lang == 'ru':
            answer = ru_answer
        else:
            lang_msg = session.sql(f"select ai_translate('{ru_answer}', 'ru', '{lang}') as A").collect()[0]['A']
            answer = lang_msg.replace('\n', '\n\n')
    except Exception as e:
        answer = f'ERROR: Something went wrong with AI_TRANSLAKE for answer:\n{ru_answer}\nPlease contact us for the error.\n{e}\n{"".join(traceback.format_exception(e))}'

    df.drop_table()

    del responce_dict['choices']
    stats_str = json.dumps(responce_dict)
    sql = f"""insert into BOC_READINGS (READING_DT, USER_UUID, USER_ID, SIGN_ID, FUTURE_SIGN_ID, RU_QUESTION, RU_RESPONSE,
                          LANG_CODE, LANG_QUESTION, LANG_RESPONSE, RESPONSE_STATS)
    select current_timestamp(), '{user_uuid}', '{user_id}', {sign_id}, {future_sign_id},
    '{ru_question.replace("'", "''")}',
    '{ru_answer.replace("'", "''")}',
    '{lang}',
    '{question.replace("'", "''")}',
    '{answer.replace("'", "''")}',
    parse_json('{stats_str}')
    """

    session.sql(sql).collect()

    return answer
$$

drop procedure get_boc_answer_short(string, string, int, int, string, string, string);
create or replace procedure get_boc_answer(
    lang string, question string,
    sign_id int, future_sign_id int default 0,
    model string default 'deepseek-r1',
    user_uuid string  default 'unknown',
    user_id string default 'unknown'
)
    returns string
    language python
    runtime_version = '3.11'
    PACKAGES = ('snowflake-snowpark-python', 'snowflake-ml-python')
    handler = 'get_boc_answer'
as $$
import snowflake.snowpark as snowpark
from snowflake.cortex import complete
import json
import copy
import traceback
import re
def clean_text(text:str) -> str:
    res = text.replace('«', '"').replace('»', '"')
    res = res.replace('"', '"').replace("'", '"')
    res = res.replace('„', '"').replace('“', '"')
    return res
def get_boc_answer(
        session: snowpark.Session,
        lang: str,
        question: str,
        sign_id: int,
        future_sign_id: int = 0,
        model: str = 'deepseek-r1',
        user_uuid: str = 'unknown',
        user_id: str = 'unknown'
) -> str:
    line_to_name_map = ['beginning', 'second', 'third', 'fourth', 'fifth', 'top']
    ru_line_to_name_map = ['начальная', 'вторая', 'третья', 'четвертая', 'пятая', 'верхняя']
    sign_ids = str(sign_id)
    response_format= {
        'type': 'json',
        'schema': {
            'type': 'object',
            'properties': {
                'question': {'type': 'string'},
                'main_sign_summarization': {'type': 'string'}
            },
            'required': [
                'question',
                'main_sign_summarization'
            ]
        }
    }
    lines = []
    lines_pos = []
    if future_sign_id > 0:
        sign_ids += f',{future_sign_id}'

    signs = session.sql(f"""
        select SIGN, BINARY_SIGN
        from SIGNS_INFO
        where SIGN in ({sign_ids})
          and LANG_CODE = 'ru'
    """).to_pandas().to_dict('records')

    if future_sign_id == 0:
        bin_id = signs[0]['BINARY_SIGN']
        f_bin_id = None
    elif signs[0]['SIGN'] == sign_id:
        bin_id = signs[0]['BINARY_SIGN']
        f_bin_id = signs[1]['BINARY_SIGN']
    else:
        bin_id = signs[1]['BINARY_SIGN']
        f_bin_id = signs[0]['BINARY_SIGN']

    if f_bin_id is not None:
        l_bin_id = list(bin_id)
        l_f_bin_id = list(f_bin_id)
        for i, d in enumerate(l_bin_id):
            if d != l_f_bin_id[i]:
                lines_pos.append(i + 1)
                d_suffix = '6' if d == '0' else '9'
                lines.append(f'{line_to_name_map[i]}_{d_suffix}')

    ru_question = question
    if lang != 'ru':
        ru_question = session.sql(f"select AI_TRANSLATE('{question}', '{lang}', 'ru') as Q").collect()[0]['Q']

    # prompt = f"""Подготовь лаконичный ответ на вопрос.
    #         <вопрос>
    #         {ru_question}
    #         </вопрос>
    #         Ответ должен содержать краткое описание основного знака с учетом вопроса.
    #         <основной знак>
    #         "
    # """
    prompt = f"""Подготовь ответ на вопрос в контексте основного знака.
            <вопрос>
            {ru_question}
            </вопрос>
    """
    df = (
        session
        .sql(f"select sign, line, sign_desc from public.short_book_of_changes where sign in ({sign_ids})")
        .cache_result()
    )
    main_sign = ''
    sign_df = df.filter(f"(line = 0) and (sign = {sign_id})")
    result = sign_df.collect()
    for row in result:
        main_sign += f"""{row['SIGN_DESC']}\n"""

    if len(main_sign) > 0:
        prompt += f"""
        <основной_знак>
            {main_sign}
        </основной_знак>
        """
        future_prompt = ''
        if future_sign_id > 0:
            lines_pos_str = ', '.join([str(p) for p in lines_pos])
            line_filters = f"(sign = {sign_id}) and line in ({lines_pos_str})"
            case_df = df.filter(line_filters)
            result = case_df.collect()
            cases = ''
            for row in result:
                line_name =  ru_line_to_name_map[row['LINE'] - 1]
                line_name = line_name.capitalize()
                cases += f""""{line_name} линия" гексаграммы: {row['SIGN_DESC']}\n"""

            prompt += f"""При ответе учти влияние дополнительных обстоятелств:
                    <дополнительные_обстоятельства>
                        {cases}
                    </дополнительные_обстоятельства>
                """

            future_sign_df = df.filter(f"(line = 0) and (sign = {future_sign_id})")
            result = future_sign_df.collect()
            future_sign = ''
            for row in result:
                future_sign += f"""{row['SIGN_DESC']}\n"""

            if len(future_sign) > 0:
                prompt += f"""

                    Дополнительных обстоятелства могут привести к описанию знака будущего:

                    <знак_будущего>
                    {future_sign}
                    </знак_будущего>
                """
            response_format['schema']['properties']['additional_circumstances_summarization'] = {'type': 'string'}
            #     'type': 'array',
            #     'items': {
            #         'type': 'object',
            #         'properties': {
            #             'additional_circumstance': { 'type': 'string' }
            #         }
            #     }
            # }
            response_format['schema']['properties']['future_sign_summarization'] = {'type': 'string'}
            response_format['schema']['required'] += ['future_sign_summarization', 'additional_circumstances_summarization']

        response_format['schema']['properties']['recommendations'] = {'type': 'string'}
        response_format['schema']['properties']['summarization'] = {'type': 'string'}

        response_format['schema']['required'] += ['summarization']

        prompt += """ Подготовь ответ на поставленный вопрос в фомате markdown.

        Ответ:

        """

        # prompt = clean_text(prompt)
        #
        # return [prompt]

        # ru_responce = complete(model='mistral-large2', prompt=prompt, session=session).replace("$", "\$")
        ru_answer = ''
        answer = ''

        try:
            responce_dict = json.loads(session.sql(
                f"""select AI_COMPLETE(
                        model => '{model}',
                        prompt => '{prompt}',
                        show_details => true
                    ) as R"""
            ).collect()[0]['R'])
            # ru_answer = responce_dict['choices'][0]['messages']
            # if lang == 'ru':
            #     answer = ru_answer
            # else:
            #     lang_msg = session.sql(f"select ai_translate('{ru_answer}', 'ru', '{lang}') as A").collect()[0]['A']
            #     answer = lang_msg.replace('\n', '\n\n')
            ru_answer = ''
            for msg_dict in responce_dict['choices']:
                ru_answer += msg_dict['messages'] + '\n\n'
            if model.startswith('deepseek'):
                ru_answer = re.sub('<think>.*</think>..', '', ru_answer, flags=re.DOTALL)
        except Exception as e:
            answer = f'ERROR: Something went wrong with final stage:\n\n{prompt}\n\n Please contact us for the error.\n{e}\n{"".join(traceback.format_exception(e))}'

    else:
        ru_answer = f'Не могу найти описание гексаграмы {sign_id}'

    try:
        if lang == 'ru':
            answer = ru_answer
        else:
            lang_msg = session.sql(f"select ai_translate('{ru_answer}', 'ru', '{lang}') as A").collect()[0]['A']
            answer = lang_msg.replace('\n', '\n\n')
    except Exception as e:
        answer = f'ERROR: Something went wrong with AI_TRANSLAKE for answer:\n{ru_answer}\nPlease contact us for the error.\n{e}\n{"".join(traceback.format_exception(e))}'

    df.drop_table()

    del responce_dict['choices']
    stats_str = json.dumps(responce_dict)
    sql = f"""insert into BOC_READINGS (READING_DT, USER_UUID, USER_ID, SIGN_ID, FUTURE_SIGN_ID, RU_QUESTION, RU_RESPONSE,
                          LANG_CODE, LANG_QUESTION, LANG_RESPONSE, RESPONSE_STATS)
    select current_timestamp(), '{user_uuid}', '{user_id}', {sign_id}, {future_sign_id},
    '{ru_question.replace("'", "''")}',
    '{ru_answer.replace("'", "''")}',
    '{lang}',
    '{question.replace("'", "''")}',
    '{answer.replace("'", "''")}',
    parse_json('{stats_str}')
    """

    session.sql(sql).collect()

    return answer
$$

call get_boc_answer_opt('ru', 'Есть ли у меня потенциал в джиу джитсу?', 20, 30);
call get_boc_answer_opt('ru', 'Есть ли у меня потенциал к тому чем я увлекаюсь?', 20, 0);

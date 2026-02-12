from snowflake.snowpark import Session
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
        line_to_name_map = ['beginning', 'second', 'third', 'fourth', 'fifth', 'top']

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
        line_filters = ''
        for i, l in enumerate(lines):
            line_filters += ' or ' if i > 0 else ''
            line_filters += f"(topic like '%{l}%')"
        case_df = df.filter(line_filters)
        result = case_df.collect()
        cases = ''
        for row in result:
            cases += f"""Раздел {row['TOPIC']}, подраздел  {row['SUB_TOPIC']}, содержимое: {row['CONTENT_TEXT']}\n"""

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

    # return [prompt]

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

    del responce_dict['choices']
    stats_str = json.dumps(responce_dict)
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

if __name__ == '__main__':
    with open('sf_connection.json', 'r') as f:
        sf_conf = json.load(f)
    sf_connection = sf_conf['snowflake_connection']
    session = Session.builder.configs(sf_connection).create()

    answer = get_boc_answer(
        session,
        lang='en',
        question='How do I clean up this mess?',
        sign_id=60,
        future_sign_id=15
    )
    print(answer)
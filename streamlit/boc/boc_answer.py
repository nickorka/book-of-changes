import json
import re


def get_boc_answer(
        session,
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
    if future_sign_id > 0:
        sign_ids += f',{future_sign_id}'

    # Get binary signs
    signs = session.sql(f"""
        SELECT SIGN, BINARY_SIGN
        FROM SIGNS_INFO
        WHERE SIGN IN ({sign_ids})
          AND LANG_CODE = 'ru'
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

    lines = []
    lines_pos = []
    if f_bin_id is not None:
        l_bin_id = list(bin_id)
        l_f_bin_id = list(f_bin_id)
        for i, d in enumerate(l_bin_id):
            if d != l_f_bin_id[i]:
                lines_pos.append(i + 1)
                d_suffix = '6' if d == '0' else '9'
                lines.append(f'{line_to_name_map[i]}_{d_suffix}')

    # Translate question to Russian if needed
    ru_question = question
    if lang != 'ru':
        res = session.sql(f"SELECT AI_TRANSLATE('{_escape(question)}', '{lang}', 'ru') AS Q").collect()
        ru_question = res[0]['Q']

    # Build prompt
    prompt = f"""Подготовь ответ на вопрос в контексте основного знака.
            <вопрос>
            {ru_question}
            </вопрос>
    """

    # Get sign descriptions
    sign_desc_df = session.sql(f"""
        SELECT SIGN, LINE, SIGN_DESC
        FROM SHORT_BOOK_OF_CHANGES
        WHERE SIGN IN ({sign_ids})
    """).to_pandas()

    main_sign_df = sign_desc_df[(sign_desc_df['LINE'] == 0) & (sign_desc_df['SIGN'] == sign_id)]
    main_sign = ''
    for _, row in main_sign_df.iterrows():
        main_sign += f"{row['SIGN_DESC']}\n"

    if len(main_sign) > 0:
        prompt += f"""
        <основной_знак>
            {main_sign}
        </основной_знак>
        """

        if future_sign_id > 0:
            line_filters_df = sign_desc_df[
                (sign_desc_df['SIGN'] == sign_id) & (sign_desc_df['LINE'].isin(lines_pos))
            ]
            cases = ''
            for _, row in line_filters_df.iterrows():
                line_name = ru_line_to_name_map[row['LINE'] - 1].capitalize()
                cases += f'"{line_name} линия" гексаграммы: {row["SIGN_DESC"]}\n'

            prompt += f"""При ответе учти влияние дополнительных обстоятелств:
                    <дополнительные_обстоятельства>
                        {cases}
                    </дополнительные_обстоятельства>
                """

            future_sign_df = sign_desc_df[
                (sign_desc_df['LINE'] == 0) & (sign_desc_df['SIGN'] == future_sign_id)
            ]
            future_sign = ''
            for _, row in future_sign_df.iterrows():
                future_sign += f"{row['SIGN_DESC']}\n"

            if len(future_sign) > 0:
                prompt += f"""

                    Дополнительных обстоятелства могут привести к описанию знака будущего:

                    <знак_будущего>
                    {future_sign}
                    </знак_будущего>
                """

        prompt += """ Подготовь ответ на поставленный вопрос в фомате markdown.

        Ответ:

        """

        # Call AI_COMPLETE
        ru_answer = ''
        answer = ''
        response_dict = {}

        try:
            res = session.sql(f"""
                SELECT AI_COMPLETE(
                    model => '{model}',
                    prompt => '{_escape(prompt)}',
                    show_details => true
                ) AS R
            """).collect()
            response_dict = json.loads(res[0]['R'])

            ru_answer = ''
            for msg_dict in response_dict['choices']:
                ru_answer += msg_dict['messages'] + '\n\n'
            if model.startswith('deepseek'):
                ru_answer = re.sub('<think>.*</think>..', '', ru_answer, flags=re.DOTALL)
        except Exception as e:
            answer = f'ERROR: Something went wrong with final stage:\n\n Please contact us for the error.\n{e}'
            ru_answer = ''

    else:
        ru_answer = f'Не могу найти описание гексаграмы {sign_id}'
        response_dict = {}

    # Translate answer to target language
    try:
        if lang == 'ru':
            answer = ru_answer
        else:
            res = session.sql(f"SELECT AI_TRANSLATE('{_escape(ru_answer)}', 'ru', '{lang}') AS A").collect()
            answer = res[0]['A'].replace('\\n', '\n\n')
    except Exception as e:
        answer = f'ERROR: Something went wrong with AI_TRANSLATE for answer:\n{ru_answer}\nPlease contact us for the error.\n{e}'

    # Save reading stats
    try:
        stats_dict = {k: v for k, v in response_dict.items() if k != 'choices'} if response_dict else {}
        stats_str = json.dumps(stats_dict)
        session.sql(f"""
            INSERT INTO BOC_READINGS (READING_DT, USER_UUID, USER_ID, SIGN_ID, FUTURE_SIGN_ID,
                                      RU_QUESTION, RU_RESPONSE, LANG_CODE, LANG_QUESTION, LANG_RESPONSE, RESPONSE_STATS)
            SELECT CURRENT_TIMESTAMP(), '{_escape(user_uuid)}', '{_escape(user_id)}', {sign_id}, {future_sign_id},
                   '{_escape(ru_question)}',
                   '{_escape(ru_answer)}',
                   '{lang}',
                   '{_escape(question)}',
                   '{_escape(answer)}',
                   PARSE_JSON('{_escape(stats_str)}')
        """).collect()
    except Exception:
        pass  # Don't fail the answer if stats insert fails

    return answer


def _escape(text: str) -> str:
    """Escape single quotes for SQL string literals."""
    if text is None:
        return ''
    return text.replace("'", "''")
